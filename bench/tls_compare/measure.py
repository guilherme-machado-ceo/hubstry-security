"""Fresh, mutually authenticated connections. Run from the repository root."""
import argparse
import hashlib
import json
import os
import socket
import statistics
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from importlib.metadata import version
from pathlib import Path

import oqs
from hsl import hsl_auth_v3 as auth
from hsl.hsl_channel_v1 import HSLChannelV1, MAX_CONTENT
from lab.hsl_v2_dlt import envelope

ROOT = Path(os.environ.get("BUILD_ROOT", ".tls-build")).resolve()
OPENSSL = ROOT / "ssl/bin/openssl"
SIZES = (64, 1024, 16355, 16384)
MODES = ("chain", "leaf", "rpk", "hsl")
DIRS = ("I>R", "R>I")
BLOCKS = ("handshake", "data", "close")
HRR = bytes.fromhex("cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c")


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def openssl(folder, *args):
    return subprocess.check_output([OPENSSL, *args], cwd=folder,
                                   env=dict(os.environ, OPENSSL_CONF="/dev/null"))


def credentials(folder):
    """Fixed serial lengths, ASCII identities, no persisted key or certificate."""
    hashes = {}
    for serial, name in enumerate(("root", "issuer", "client", "server"), 1):
        ca = serial <= 2
        parent = "root" if name == "issuer" else "issuer"
        openssl(folder, "genpkey", "-algorithm", "ML-DSA-65", "-out", name+".key")
        args = ["req", "-new", "-x509", "-key", name+".key", "-out", name+".pem",
                "-subj", "/CN="+name+".test", "-days", "2", "-set_serial", str(serial),
                "-addext", "basicConstraints=critical,CA:"+("TRUE" if ca else "FALSE"),
                "-addext", "keyUsage=critical,"+("keyCertSign,cRLSign" if ca else "digitalSignature")]
        if serial > 1:
            args += ["-CA", parent+".pem", "-CAkey", parent+".key"]
        if not ca:
            args += ["-addext", "extendedKeyUsage="+name+"Auth",
                     "-addext", "subjectAltName=DNS:"+name+".test"]
        openssl(folder, *args)
        der = openssl(folder, "x509", "-in", name+".pem", "-outform", "DER")
        hashes[name] = hashlib.sha256(der).hexdigest()
        if not ca:
            spki = openssl(folder, "pkey", "-in", name+".key", "-pubout", "-outform", "DER")
            hashes[name+".spki"] = hashlib.sha256(spki).hexdigest()
            (folder/(name+".chain")).write_bytes((folder/(name+".pem")).read_bytes()
                                                 + (folder/"issuer.pem").read_bytes())
    return hashes


@contextmanager
def namespace(name):
    if not name:
        yield
        return
    with open("/proc/self/ns/net", "rb") as old, open("/run/netns/"+name, "rb") as target:
        os.setns(target.fileno(), os.CLONE_NEWNET)
        try:
            yield
        finally:
            os.setns(old.fileno(), os.CLONE_NEWNET)


def tcp(stack, spaces=None):
    # Linux sockets retain their creation namespace after setns returns.
    left, right = spaces or (None, None)
    with namespace(right), socket.socket() as listener:
        listener.settimeout(20)
        listener.bind(("192.0.2.2" if spaces else "127.0.0.1", 0))
        listener.listen(1)
        with namespace(left):
            a = stack.enter_context(socket.create_connection(listener.getsockname(), timeout=20))
        b = stack.enter_context(listener.accept()[0])
    for sock in (a, b):
        sock.settimeout(20)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return a, b


def forward(src, dst, direction, chunks):
    while True:
        data = src.recv(65536)
        if not data:
            dst.shutdown(socket.SHUT_WR)
            return
        chunks.append((direction, data))
        dst.sendall(data)


def tls(ends, mode, size, folder, hashes, timed):
    procs = []
    try:
        for s, who in zip(ends, ("client", "server")):
            s.setblocking(True)
            proc = subprocess.Popen([ROOT/"endpoint", str(s.fileno()), who, mode, str(size)],
                                    cwd=folder, pass_fds=(s.fileno(),), stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            procs.append(proc)
            s.close()
            require(proc.stdout.readline().strip() == "ready", "TLS setup: "+who)
        start = time.monotonic_ns() if timed else None
        for p in reversed(procs):
            p.stdin.write("G")
            p.stdin.flush()
        # Only the endpoint's final flush releases the trace. Do not time
        # process teardown or subprocess.wait() polling in the secondary run.
        outputs = []
        for p in procs:
            lines = []
            for line in p.stdout:
                lines.append(line.rstrip())
                if lines[-1] == "complete":
                    break
            require(lines and lines[-1] == "complete", "TLS exchange failed")
            outputs.append(lines)
        elapsed = (time.monotonic_ns()-start)/1e6 if timed else None
        traces = []
        for p, lines, who in zip(procs, outputs, ("client", "server")):
            require(p.wait(timeout=5) == 0, "TLS exchange failed")
            require(lines[-1] == "complete" and lines.count("close_notify") == 1, lines)
            names = [who+".spki"] if mode == "rpk" else [who]+(["issuer"] if mode == "chain" else [])
            actual = [l.split()[2] for l in lines if l.startswith("credential ")]
            require(actual == [hashes[k] for k in names], ("unexpected transmitted chain", lines))
            traces.append(lines)
        return traces, elapsed
    except Exception as exc:
        for p in procs:
            if p.poll() is None:
                p.kill()
            p.wait()
        raise RuntimeError(str(exc)+" "+" ".join(p.stderr.read() for p in procs)) from exc
    finally:
        for p in procs:
            for pipe in (p.stdin, p.stdout, p.stderr):
                pipe.close()


def hsl(ends, size, timed):
    a, b = ends
    pa, pb = auth.PQCProvider(), auth.PQCProvider()
    ka, kb = pa.generate_sig_keypair(), pb.generate_sig_keypair()
    i = auth.HSLAuthV3Engine("client.test", ka, {"server.test": kb.public_key}, pa)
    r = auth.HSLAuthV3Engine("server.test", kb, {"client.test": ka.public_key}, pb)
    data = b"A"*size

    def respond():
        msg = auth.Challenge.from_bytes(envelope.receive(b, 20))
        envelope.send(b, r.respond(msg).to_bytes())
        session = r.complete(auth.Verify.from_bytes(envelope.receive(b, 20)))
        reader = HSLChannelV1.from_session(b, session)
        got = bytearray()
        while len(got) < size:
            chunk = reader.receive()
            require(chunk, "premature close")
            got.extend(chunk)
        require(got == data, "application mismatch")
        reader.close()

    with ThreadPoolExecutor(1) as pool:
        peer = pool.submit(respond)
        start = time.monotonic_ns() if timed else None
        envelope.send(a, i.initiate("server.test").to_bytes())
        verify, session = i.finish(auth.Response.from_bytes(envelope.receive(a, 20)))
        envelope.send(a, verify.to_bytes())
        sender = HSLChannelV1.from_session(a, session)
        for pos in range(0, size, MAX_CONTENT):
            sender.send(data[pos:pos+MAX_CONTENT])
        require(sender.receive() is None, "expected CLOSE")
        peer.result()
        elapsed = (time.monotonic_ns()-start)/1e6 if timed else None
    return None, elapsed


def run(mode, size, folder, hashes, spaces=None):
    chunks = []
    with ThreadPoolExecutor(2) as pool, ExitStack() as stack:
        if spaces:
            ends = tcp(stack, spaces)
        else:
            a, left = tcp(stack)
            right, b = tcp(stack)
            ends = a, b
            pumps = [pool.submit(forward, left, right, 0, chunks),
                     pool.submit(forward, right, left, 1, chunks)]
        if mode == "hsl":
            traces, elapsed = hsl(ends, size, bool(spaces))
        else:
            traces, elapsed = tls(ends, mode, size, folder, hashes, bool(spaces))
        if spaces:
            return elapsed
        for pump in pumps:
            pump.result()
    return analyze(mode, size, chunks, traces)


def first_share(hello):
    # ClientHello body: legacy version, random, session id, suites, compression.
    pos = 4+2+32
    for width in (1, 2, 1):
        pos += width+int.from_bytes(hello[pos:pos+width])
    end = pos+2+int.from_bytes(hello[pos:pos+2])
    pos += 2
    require(end == len(hello), "incomplete ClientHello")
    while pos < end:
        typ = int.from_bytes(hello[pos:pos+2])
        length = int.from_bytes(hello[pos+2:pos+4])
        pos += 4
        if typ == 51:
            ext = hello[pos:pos+length]
            require(int.from_bytes(ext[:2]) == length-2 and
                    int.from_bytes(ext[4:6]) == length-6, "expected one key share")
            return [ext[2:4].hex(), len(ext)-6]
        pos += length
    raise ValueError("no key_share")


def analyze(mode, size, chunks, traces):
    raw = [b"".join(buf for d, buf in chunks if d == k) for k in range(2)]
    flights = []
    for d, buf in chunks:
        if not flights or flights[-1][0] != d:
            flights.append([d, 0])
        flights[-1][1] += len(buf)
    blocks = {k: [0, 0] for k in BLOCKS}
    records = [[], []]
    hrr = 0
    share = None
    for d, stream in enumerate(raw):
        meta = [x.split() for x in traces[d] if x.startswith("record ")] if traces else []
        pos = 0
        while pos < len(stream):
            idx = len(records[d])
            if traces:
                length = 5+int.from_bytes(stream[pos+3:pos+5])
                _, phase, typ, n = meta[idx]
                require(int(typ) == stream[pos] and int(n) == length, "callback/relay mismatch")
                if stream[pos] == 22:
                    msg = stream[pos+5:pos+length]
                    if d == 0 and idx == 0:
                        share = first_share(msg)
                    if d == 1 and msg[0] == 2 and msg[6:38] == HRR:
                        hrr += 1
            else:
                length = 4+int.from_bytes(stream[pos:pos+4])
                if idx < (1 if d else 2):
                    phase = "handshake"
                    require(stream[pos+4:pos+6] == bytes([3, 2 if d else 1+2*idx]), "v3 header")
                else:
                    phase = {1: "data", 2: "close"}[stream[pos+6]]
            require(pos+length <= len(stream), "truncated record")
            records[d].append([phase, length])
            blocks[phase][d] += length
            pos += length
        require(not traces or len(meta) == len(records[d]), "missing record")
    if traces:
        require(share == ["11ec", 1216], ("first share", share))
    require([d for d, _ in flights] == [0, 1]*(2+hrr)+([0] if traces else []), flights)
    require([sum(n for phase, n in row if phase == "data") for row in records] ==
            [blocks["data"][0], 0], "wrong direction")
    require(sum(k == "data" for k, _ in records[0]) ==
            (2 if not traces and size > MAX_CONTENT else 1), "fragmentation")
    require([sum(k == "close" for k, _ in row) for row in records] ==
            [int(bool(traces)), 1], "missing close")
    hs = [v[:] for v in flights[:3+2*hrr]]
    hs[-1][1] -= blocks["data"][0]
    require(all(sum(n for way, n in hs if way == d) == blocks["handshake"][d]
                for d in range(2)), "handshake flight accounting")
    return dict(mode=mode, size=size, blocks=blocks, totals=list(map(len, raw)),
                handshake_flights=hs,
                flights=flights, records=records, hrr=hrr if traces else None,
                first_share=share, openssl=traces)


def primary():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        hashes = credentials(folder)
        rows = [run(m, s, folder, hashes) for m in MODES for s in SIZES]
        return dict(openssl=openssl(folder, "version").decode().strip(),
                    liboqs=oqs.oqs_version(), binding=version("liboqs-python"),
                    cryptography=version("cryptography"), credentials=hashes, rows=rows)


def derived(row):
    """Ideal IPv4 packing per flight, NOT captured TCP segments."""
    count = len(row["handshake_flights"])
    seg = [(n+1459)//1460 for _, n in row["flights"]]
    return dict(segments=seg, fits_iw10=[n <= 10 for n in seg], total=sum(seg),
                payload_total=sum(row["totals"]),
                block_totals={k: sum(v) for k, v in row["blocks"].items()},
                handshake_segments=[(n+1459)//1460 for _, n in row["handshake_flights"]],
                initiator_rtt=(count-1)/2, responder_rtt=count/2,
                excess=sum(row["blocks"]["data"])-row["size"])


def secondary(spaces, loss, repeats, output):
    require(repeats >= 3, "at least 3 trials for dispersion")
    result = dict(experiment="secondary", loss_percent_each_way=loss,
                  delay_ms_each_way=25, attempts=repeats, rows=[], summaries=[])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        hashes = credentials(folder)
        for size in SIZES:
            for rep in range(repeats):
                for mode in MODES[rep % len(MODES):]+MODES[:rep % len(MODES)]:
                    sample = dict(mode=mode, size=size, trial=rep+1)
                    try:
                        sample["wall_ms"] = run(mode, size, folder, hashes, spaces)
                    except Exception as exc:
                        sample["error"] = str(exc)
                    result["rows"].append(sample)
                    output.write_text(json.dumps(result, indent=2)+"\n")
            for mode in MODES:
                xs = [r["wall_ms"] for r in result["rows"]
                      if r["mode"] == mode and r["size"] == size and "wall_ms" in r]
                item = dict(mode=mode, size=size, successes=len(xs), failures=repeats-len(xs))
                if xs:
                    median = statistics.median(xs)
                    item.update(median_ms=median, mad_ms=statistics.median(abs(x-median) for x in xs))
                result["summaries"].append(item)
                print("SECONDARY", loss, item, flush=True)
    output.write_text(json.dumps(result, indent=2)+"\n")
    require(all(i["successes"] for i in result["summaries"]), "empty secondary cell")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--netns", nargs=2)
    parser.add_argument("--loss", type=int, choices=(0, 1, 5))
    parser.add_argument("--repeats", type=int, default=10)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.netns:
        require(args.loss is not None, "specify loss")
        secondary(args.netns, args.loss, args.repeats, args.output)
    else:
        result = primary()
        for row in result["rows"]:
            row["derived"] = derived(row)
        args.output.write_text(json.dumps(result, indent=2)+"\n")
        print(json.dumps(result))
