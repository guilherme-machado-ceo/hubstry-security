"""Integration test against actual captured evidence, no synthetic fixtures."""
import hashlib
import json
import statistics
import sys
import unittest
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Evidence(unittest.TestCase):
    folder = None

    def test_run(self):
        folder = self.folder
        if folder is None:
            path = Path(__file__).resolve().parents[2] / "docs/research/evidence/besu-pq-cloud.json"
            bundled = json.loads(path.read_bytes())

        def read(name):
            if folder is None:
                return bundled[name]
            return json.loads((folder / name).read_bytes())

        sizes = {"ECDSA-secp256k1": 65, "ML-DSA-44": 3732,
                 "ML-DSA-65": 5261, "SLH-DSA-SHA2-128s": 7888}
        manifest = read("blocks.json")
        chain = ((folder / "blocks/chain.json").read_bytes() if folder is not None
                 else bundled["chain_raw"].encode())
        self.assertEqual(json.loads(chain)["result"], "0x1")
        self.assertEqual(digest(chain), manifest["chain_sha256"])
        previous, total = None, 0
        for n, row in zip(range(21000000, 21000100), manifest["rows"], strict=True):
            self.assertEqual(row["file"], f"blocks/{n}.json")
            self.assertEqual(row["height"], n)
            self.assertRegex(row["sha256"], r"^[0-9a-f]{64}$")
            count = row["transactions"]
            if folder is not None:
                raw = (folder / row["file"]).read_bytes()
                self.assertEqual(digest(raw), row["sha256"])
                block = json.loads(raw)["result"]
                self.assertEqual(int(block["number"], 16), n)
                self.assertEqual(row["hash"], block["hash"])
                self.assertEqual(row["parent"], block["parentHash"])
                self.assertEqual(count, len(block["transactions"]))
            if previous:
                self.assertEqual(previous, row["parent"])
            previous = row["hash"]
            total += count
            self.assertEqual(row["calculated_bytes"], {k: count*v for k, v in sizes.items()})
        self.assertEqual(total, manifest["transactions"])
        self.assertEqual(manifest["calculated_bytes"], {k: total*v for k, v in sizes.items()})
        for n, seals in (("4", 3), ("7", 5), ("21", 13)):
            self.assertEqual(manifest["calculated_qbft_signatures_only"][n],
                             dict(zip(sizes, [seals*v for v in (65, 2420, 3309, 7856)])))
        runner = read("runner.json")
        cpu = ((folder / "cpuinfo.txt").read_bytes() if folder is not None
               else bundled["cpuinfo"].encode())
        self.assertEqual(digest(cpu), runner["cpuinfo_sha256"])
        for name in sizes:
            data = read(f"{name}.json")
            for op in ("sign", "verify"):
                row = data[op]
                xs = sorted(row["samples_ns"])
                self.assertEqual(len(xs), 1000)
                self.assertEqual(row["n"], len(xs))
                self.assertGreater(min(xs), 0)
                q1 = (xs[249] + 3*xs[250])/4
                q3 = (3*xs[749] + xs[750])/4
                self.assertEqual(row["median_ns"], statistics.median(xs))
                self.assertEqual((row["q1_ns"], row["q3_ns"], row["iqr_ns"]),
                                 (q1, q3, q3-q1))
                print(name, op, len(xs), "median_ns", row["median_ns"], "iqr_ns", q3-q1)
        print("PASS: 100 mainnet blocks,", total, "transactions, 8000 timings")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        Evidence.folder = Path(sys.argv.pop())
    unittest.main()
