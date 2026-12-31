"""Classify the openssl s_client outputs written by probe.sh.

Usage: python3 -I classify.py RESULTS_DIR BESU_READY PROXY_READY

Writes RESULTS_DIR/results.tsv and prints one line per probe. Exit status 1
when any probe is INCONCLUSIVE or a proxy control misses its expectation.

States:
  NEGOTIATED    handshake completed with the requested version and, when one
                group was forced, that group
  REJECTED      the service was up and the client got a TLS alert
  INCONCLUSIVE  anything else (service down, timeout, wrong version or group,
                no evidence either way)

Scope: a proxy probe observes only the client-to-nginx connection. The
nginx-to-Besu connection is a separate TLS session that is not observed here.
"""
import os
import re
import sys

# name: (target, version, forced group or None)
PROBES = {
    "besu-tls13-default": ("besu", "TLSv1.3", None),
    "besu-tls13-mlkem-only": ("besu", "TLSv1.3", "X25519MLKEM768"),
    "besu-tls13-x25519-only": ("besu", "TLSv1.3", "X25519"),
    "besu-tls12": ("besu", "TLSv1.2", None),
    "proxy-tls13-default": ("proxy", "TLSv1.3", None),
    "proxy-tls13-mlkem-only": ("proxy", "TLSv1.3", "X25519MLKEM768"),
    "proxy-tls13-x25519-only": ("proxy", "TLSv1.3", "X25519"),
    "proxy-tls12": ("proxy", "TLSv1.2", None),
}

# The proxy is configured by this script, so its results are controls:
# a miss means the setup, not the observation, is wrong.
PROXY_EXPECTED = {
    "proxy-tls13-default": ("NEGOTIATED", "X25519MLKEM768"),
    "proxy-tls13-mlkem-only": ("NEGOTIATED", "X25519MLKEM768"),
    "proxy-tls13-x25519-only": ("NEGOTIATED", "X25519"),
    "proxy-tls12": ("REJECTED", None),  # nginx allows TLS 1.3 only
}

NEW = re.compile(r"^\s*New, (\S+), Cipher is (\S+)", re.M)
GROUP13 = re.compile(r"^\s*Negotiated TLS1\.3 group:\s*(\S+)", re.M)
TEMPKEY = re.compile(r"^\s*(?:Server|Peer) Temp Key:\s*([^,\s]+)", re.M)
ALERT = re.compile(r"alert|handshake failure|no protocols available|unsupported protocol", re.I)


def classify(text, rc, ready, version, forced):
    """Return (state, protocol, group, reason)."""
    if not ready:
        return "INCONCLUSIVE", "", "", "service not ready"
    if rc == 124:
        return "INCONCLUSIVE", "", "", "timeout"
    m = NEW.search(text)
    done = bool(m) and m.group(1) != "(NONE)" and m.group(2) != "(NONE)"
    if done:
        proto = m.group(1).rstrip(",")
        # OpenSSL 3.5 prints "Negotiated TLS1.3 group" for KEM groups such as
        # X25519MLKEM768 and only "Peer Temp Key" for classic ECDHE groups.
        g = (GROUP13.search(text) if proto == "TLSv1.3" else None) or TEMPKEY.search(text)
        group = g.group(1) if g else ""
        if proto != version:
            return "INCONCLUSIVE", proto, group, f"asked {version}"
        if not group:
            return "INCONCLUSIVE", proto, group, "group not reported"
        if forced and group != forced:
            return "INCONCLUSIVE", proto, group, f"asked {forced}"
        return "NEGOTIATED", proto, group, ""
    if rc != 0 and ALERT.search(text):
        return "REJECTED", "", "", "TLS alert"
    return "INCONCLUSIVE", "", "", f"no handshake and no alert (rc={rc})"


def main(argv):
    out, besu_ready, proxy_ready = argv[1], argv[2] == "yes", argv[3] == "yes"
    ready = {"besu": besu_ready, "proxy": proxy_ready}
    bad = []
    rows = ["probe\ttarget\trequested\tforced_group\tstate\tprotocol\tgroup\treason"]
    for name, (target, version, forced) in PROBES.items():
        try:
            with open(os.path.join(out, f"probe-{name}.txt"), encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            with open(os.path.join(out, f"probe-{name}.rc"), encoding="utf-8") as fh:
                rc = int(fh.read().strip())
        except (OSError, ValueError):
            text, rc = "", -1
        state, proto, group, reason = classify(text, rc, ready[target], version, forced)
        if state == "INCONCLUSIVE":
            bad.append(f"{name}: {reason}")
        exp = PROXY_EXPECTED.get(name)
        if exp and state != "INCONCLUSIVE" and (state, group or None) != exp:
            bad.append(f"{name}: control expected {exp[0]} {exp[1] or ''}".rstrip())
        rows.append("\t".join([name, target, version, forced or "", state, proto, group, reason]))
        print(f"{name} {state} {proto} {group} {reason}".rstrip())
    with open(os.path.join(out, "results.tsv"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")
    if bad:
        print("FAILED: " + "; ".join(bad))
        return 1
    print("OK: every probe conclusive and every proxy control as expected")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
