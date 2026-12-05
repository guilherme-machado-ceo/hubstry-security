"""Verify the laboratory configuration with the unmodified engine classes."""

import json

import pytest

from test_hsl_auth_v2 import pytestmark

from hsl import hsl_auth_v2
from lab.hsl_v2_dlt.node import protocol_config
from lab.hsl_v2_dlt.provenance import ROOT


def test_protocol_config_uses_declared_nondefault_values():
    protocol = json.loads((ROOT / "lab/hsl_v2_dlt/criteria.json").read_bytes())["protocol"]
    protocol.update(f0=432.0, base=19, timestamp_window=45)
    protocol["capacity"]["pending_responder_per_peer"] = 7
    config = protocol_config(hsl_auth_v2, protocol)
    assert (config.f0, config.base, config.timestamp_window) == (432.0, 19, 45)
    assert config.capacity.pending_responder_per_peer == 7
    del protocol["capacity"]["pending_responder_per_peer"]
    with pytest.raises(ValueError, match="incomplete declared protocol"):
        protocol_config(hsl_auth_v2, protocol)
