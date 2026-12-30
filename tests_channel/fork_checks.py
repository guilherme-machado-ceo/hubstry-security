"""Bounded real fork checks, run in individual interpreters by pytest."""

import os
import signal
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

from hsl.hsl_channel_v1 import _registry
from tests_channel.test_channel import endpoint, material, pair


def check_child(keys, inherited=None):
    pid = os.fork()
    if pid == 0:
        signal.alarm(5)
        try:
            if inherited is not None:
                # Real EBADF in the child only. Never shut down the parent.
                os.close(inherited._stream.fileno())
                inherited.abort()
                if not inherited.closed:
                    os._exit(3)
            with pair() as (_, peer):
                try:
                    endpoint(peer, keys)
                except ValueError as exc:
                    if "sending key already claimed" in str(exc):
                        os._exit(0)
            os._exit(1)
        except BaseException:
            os._exit(2)
    assert os.waitpid(pid, 0)[1] == 0
    # The parent's original registry must also be usable.
    with pair() as (fresh, _):
        fresh.abort()


def during_claim(keys):
    entered = threading.Event()
    forking = threading.Event()

    def observe(frame, event, func):
        # Stop the actual claim just before set.add, with the mutex held.
        if (event == "c_call" and getattr(func, "__self__", None) is _registry.used
                and func.__name__ == "add"):
            assert _registry.lock.locked()
            entered.set()
            assert forking.wait(5)

    def worker():
        sys.setprofile(observe)
        try:
            with pair(keys) as (channel, _):
                channel.abort()
        finally:
            sys.setprofile(None)

    # Before hooks run newest first. Release the worker only once fork starts.
    os.register_at_fork(before=forking.set)
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(worker)
        assert entered.wait(5)
        check_child(keys)
        future.result(timeout=5)


if __name__ == "__main__":
    case = sys.argv[1]
    keys = material()
    if case == "during_claim":
        during_claim(keys)
    else:
        with pair(keys) as (sender, wire):
            check_child(keys, sender if case == "child_close_error" else None)
            sender.send(b"parent still connected")
            assert wire.recv(1)
            sender.abort()
