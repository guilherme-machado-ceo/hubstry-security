"""Isolated analyzer control. Honest campaigns do not import this module.

The record below is a laboratory double. It does not call, copy, or replace the
production engine, and it does not open a socket.
"""

from hashlib import sha256

CONTROL_ID = "GA-05"


def enabled(scenario_id):
    return scenario_id == CONTROL_ID


def unchecked_accept(processed):
    """Acceptance record that deliberately did not call engine verification."""
    return {
        "kind": "accept", "role": "responder", "node_id": "B", "unchecked": True,
        "step": "complete", "msg_sha256": sha256(processed).hexdigest(),
    }
