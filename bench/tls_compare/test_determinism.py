from bench.tls_compare.measure import primary


def test_two_fresh_runs():
    first = primary()
    second = primary()
    # Fresh identities each time: no credential hash repeats across runs.
    assert set(first["credentials"].values()).isdisjoint(second["credentials"].values())
    for a, b in zip(first["rows"], second["rows"], strict=True):
        # Compare only TCP byte counts and flights, not actual key material,
        # TCP read boundaries, packets, timing, or segment estimates.
        assert a["blocks"] == b["blocks"]
        assert a["totals"] == b["totals"]
        assert a["flights"] == b["flights"]
        assert a["handshake_flights"] == b["handshake_flights"]
        assert a["records"] == b["records"]
        assert a["hrr"] == b["hrr"] and a["hrr"] in (0, None)
        print(a["mode"], a["size"], a["totals"], len(a["flights"]), "identical")
