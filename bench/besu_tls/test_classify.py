"""Offline tests for classify.py.

The fixtures are lines kept from real openssl 3.5.10 s_client runs against
openssl s_server instances (one with TLS 1.2 and 1.3 and X25519 only, one
with TLS 1.3 only and X25519MLKEM768:X25519). They test the parser, not Besu.

Run: python3 -m unittest bench.besu_tls.test_classify
"""
import pathlib
import tempfile
import unittest

from bench.besu_tls import classify as c

FIX = pathlib.Path(__file__).with_name("fixtures")


def text(name):
    return (FIX / f"{name}.txt").read_text(encoding="utf-8")


class Classify(unittest.TestCase):
    def test_states(self):
        cases = [
            ("proxy-tls13-default", 0, "TLSv1.3", None, ("NEGOTIATED", "TLSv1.3", "X25519MLKEM768")),
            ("besu-tls13-x25519-only", 0, "TLSv1.3", "X25519", ("NEGOTIATED", "TLSv1.3", "X25519")),
            ("besu-tls12", 0, "TLSv1.2", None, ("NEGOTIATED", "TLSv1.2", "X25519")),
            ("besu-tls13-mlkem-only", 1, "TLSv1.3", "X25519MLKEM768", ("REJECTED", "", "")),
            ("proxy-tls12", 1, "TLSv1.2", None, ("REJECTED", "", "")),
        ]
        for name, rc, version, forced, want in cases:
            with self.subTest(name):
                self.assertEqual(c.classify(text(name), rc, True, version, forced)[:3], want)

    def test_inconclusive(self):
        ok = text("proxy-tls13-default")
        self.assertEqual(c.classify(ok, 0, False, "TLSv1.3", None)[0], "INCONCLUSIVE")  # service down
        self.assertEqual(c.classify(ok, 124, True, "TLSv1.3", None)[0], "INCONCLUSIVE")  # timeout
        self.assertEqual(c.classify(ok, 0, True, "TLSv1.2", None)[0], "INCONCLUSIVE")  # wrong version
        self.assertEqual(c.classify(ok, 0, True, "TLSv1.3", "X25519")[0], "INCONCLUSIVE")  # wrong group
        self.assertEqual(c.classify("", 1, True, "TLSv1.3", None)[0], "INCONCLUSIVE")  # no evidence
        refused = "connect:errno=111\nNew, (NONE), Cipher is (NONE)\n"
        self.assertEqual(c.classify(refused, 1, True, "TLSv1.3", None)[0], "INCONCLUSIVE")

    def test_all_down_fails(self):
        # The false success found in review: services down must fail the run.
        with tempfile.TemporaryDirectory() as d:
            for name in c.PROBES:
                pathlib.Path(d, f"probe-{name}.txt").write_text("", encoding="utf-8")
                pathlib.Path(d, f"probe-{name}.rc").write_text("1", encoding="utf-8")
            self.assertEqual(c.main(["x", d, "no", "no"]), 1)

    def test_proxy_control(self):
        # A proxy that accepts TLS 1.2 is a broken control, not a finding.
        with tempfile.TemporaryDirectory() as d:
            src = {
                "besu-tls13-default": ("besu-tls13-x25519-only", 0),
                "besu-tls13-mlkem-only": ("besu-tls13-mlkem-only", 1),
                "besu-tls13-x25519-only": ("besu-tls13-x25519-only", 0),
                "besu-tls12": ("besu-tls12", 0),
                "proxy-tls13-default": ("proxy-tls13-default", 0),
                "proxy-tls13-mlkem-only": ("proxy-tls13-default", 0),
                "proxy-tls13-x25519-only": ("besu-tls13-x25519-only", 0),
                "proxy-tls12": ("proxy-tls12", 1),
            }
            def write(overrides=None):
                for name, (fx, rc) in {**src, **(overrides or {})}.items():
                    pathlib.Path(d, f"probe-{name}.txt").write_text(text(fx), encoding="utf-8")
                    pathlib.Path(d, f"probe-{name}.rc").write_text(str(rc), encoding="utf-8")
            write()
            self.assertEqual(c.main(["x", d, "yes", "yes"]), 0)
            write({"proxy-tls12": ("besu-tls12", 0)})
            self.assertEqual(c.main(["x", d, "yes", "yes"]), 1)


class Sanitize(unittest.TestCase):
    def test_removes_session_secrets_keeps_result(self):
        from bench.besu_tls import sanitize as z
        raw = text("besu-tls12") + (
            "SSL-Session:\n    Protocol  : TLSv1.2\n"
            "    Session-ID: F080218AC27FDF89\n    Session-ID-ctx: \n"
            "    Master-Key: 01C03FF8F91DDB98D704D525B3282678\n"
            "    PSK identity: None\n"
            "    TLS session ticket lifetime hint: 86400 (seconds)\n"
            "    TLS session ticket:\n"
            "    0000 - 6e 2b 1a 9c 44 10 77 0e-12 34 56 78 9a bc de f0   n+..D.w..4Vx....\n"
            "    0010 - 01 02 03 04 05 06 07 08-09 0a 0b 0c 0d 0e 0f 10   ................\n"
            "\n    Start Time: 1767178093\n")
        clean, n = z.sanitize(raw)
        for secret in ("F080218AC27FDF89", "01C03FF8F91DDB98", "6e 2b 1a 9c"):
            self.assertNotIn(secret, clean)
        self.assertIn("Start Time", clean)
        self.assertEqual(n, 5)
        self.assertEqual(c.classify(raw, 0, True, "TLSv1.2", None)[:3],
                         c.classify(clean, 0, True, "TLSv1.2", None)[:3])


if __name__ == "__main__":
    unittest.main()
