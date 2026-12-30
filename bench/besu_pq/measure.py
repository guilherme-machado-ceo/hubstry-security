"""Mainnet accounting and native signature microbenchmark. Linux, Python 3.12."""
import argparse
import hashlib
import json
import os
import platform
import re
import statistics
import time
import urllib.request
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

RPC = "https://ethereum-rpc.publicnode.com"
HEIGHTS = range(21_000_000, 21_000_100)
EC = "ECDSA-secp256k1"
SLH = "SLH-DSA-SHA2-128s"
# Raw signature, additional public key carried per transaction.
SIZES = {EC: (65, 0), "ML-DSA-44": (2420, 1312),
         "ML-DSA-65": (3309, 1952), SLH: (7856, 32)}
N = 1000


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def write(path, obj):
    with path.open("x") as stream:
        json.dump(obj, stream, indent=2)
        stream.write("\n")


def rpc(method, params, request_id):
    body = json.dumps(dict(jsonrpc="2.0", method=method, params=params,
                           id=request_id)).encode()
    req = urllib.request.Request(RPC, body, {"Content-Type": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                raw = response.read()
            result = json.loads(raw)
            require(result["id"] == request_id and result["jsonrpc"] == "2.0"
                    and result.get("result") is not None and "error" not in result,
                    f"RPC failure: {request_id}")
            return raw, result["result"]
        except (OSError, ValueError, KeyError):
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def counts(n):
    return {name: n * (sig + key) for name, (sig, key) in SIZES.items()}


def quorum(n):
    """Commit seals Besu requires: ceil(2n/3) (BftHelpers.calculateRequiredValidatorQuorum)."""
    return -(-2 * n // 3)


def qbft(n):
    """Signature bytes of the commit seals: Besu quorum first, textbook 2f+1 kept apart."""
    f = (n - 1) // 3
    seals = {"besu_quorum": quorum(n), "two_f_plus_one": 2*f + 1}
    return {case: {"seals": q, "bytes": {k: q*sig for k, (sig, _) in SIZES.items()}}
            for case, q in seals.items()}


def collect(out):
    folder = out / "blocks"
    folder.mkdir()
    raw, chain = rpc("eth_chainId", [], 1)
    require(chain == "0x1", "not Ethereum mainnet")
    (folder / "chain.json").write_bytes(raw)
    rows, previous, seen = [], None, set()
    for height in HEIGHTS:
        raw, block = rpc("eth_getBlockByNumber", [hex(height), False], height)
        txs = block["transactions"]
        require(block["number"] == hex(height) and isinstance(txs, list), height)
        require(all(re.fullmatch("0x[0-9a-f]{64}", h)
                    for h in [block["hash"], block["parentHash"], *txs]), height)
        require(previous is None or block["parentHash"] == previous, "broken chain")
        require(len(set(txs)) == len(txs) and seen.isdisjoint(txs), "duplicate tx")
        seen.update(txs)
        previous = block["hash"]
        path = folder / f"{height}.json"
        path.write_bytes(raw)
        rows.append(dict(height=height, hash=previous, parent=block["parentHash"],
                         file=str(path.relative_to(out)), sha256=hashlib.sha256(raw).hexdigest(),
                         transactions=len(txs), calculated_bytes=counts(len(txs))))
    write(out / "blocks.json", dict(source=RPC, chain_id=chain,
          chain_sha256=hashlib.sha256((folder / "chain.json").read_bytes()).hexdigest(),
          utc=datetime.now(timezone.utc).isoformat(), method="eth_getBlockByNumber",
          full_transactions=False, rows=rows, transactions=len(seen),
          calculated_bytes=counts(len(seen)),
          calculated_qbft_commit_seals={n: qbft(n) for n in (4, 7, 21)}))


def summary(samples):
    q1, median, q3 = statistics.quantiles(samples, n=4, method="inclusive")
    return dict(n=len(samples), median_ns=median, q1_ns=q1, q3_ns=q3,
                iqr_ns=q3-q1, samples_ns=samples)


def measure(name, messages, sign, prepare, verify):
    signs, checks = [], []
    for i, message in enumerate(messages):
        start = time.perf_counter_ns()
        raw = sign(message)
        elapsed = time.perf_counter_ns() - start
        require(len(raw) == SIZES[name][0], name)
        signature = prepare(raw)
        start = time.perf_counter_ns()
        valid = verify(message, signature)
        checked = time.perf_counter_ns() - start
        require(valid, name)
        if i == 0:
            require(not verify(messages[1], signature), "wrong message accepted")
        else:
            signs.append(elapsed)
            checks.append(checked)
    require(len(signs) == N, "sample count")
    return dict(sign=summary(signs), verify=summary(checks))


def benchmark(out):
    import oqs
    from coincurve import PrivateKey
    from coincurve.ecdsa import cdata_to_der, deserialize_compact

    versions = dict(liboqs=oqs.oqs_version(), binding=version("liboqs-python"),
                    coincurve=version("coincurve"))
    require(list(versions.values()) == ["0.16.0", "0.16.0.2", "21.0.0"], versions)
    lib = (Path(os.environ["OQS_INSTALL_PATH"]) / "lib/liboqs.so").resolve(strict=True)
    require(str(lib) in Path("/proc/self/maps").read_text(), "unexpected liboqs")
    cpu = Path("/proc/cpuinfo").read_bytes()
    (out / "cpuinfo.txt").write_bytes(cpu)
    manifest = json.loads((out / "blocks.json").read_bytes())
    require([r["height"] for r in manifest["rows"]] == list(HEIGHTS), "missing blocks")
    messages = []
    for row in manifest["rows"]:
        raw = (out / "blocks" / f"{row['height']}.json").read_bytes()
        require(hashlib.sha256(raw).hexdigest() == row["sha256"], "block checksum")
        messages.extend(bytes.fromhex(h[2:]) for h in json.loads(raw)["result"]["transactions"])
    require(len(messages) > N, "insufficient transactions")
    messages = messages[:N+1]
    write(out / "runner.json", dict(versions=versions, pid=os.getpid(),
          utc=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
          platform=platform.platform(), cpuinfo_sha256=hashlib.sha256(cpu).hexdigest(),
          liboqs_sha256=hashlib.sha256(lib.read_bytes()).hexdigest()))
    key = PrivateKey()
    public = key.public_key
    result = measure(EC, messages, lambda m: key.sign_recoverable(m, hasher=None),
                     lambda s: cdata_to_der(deserialize_compact(s[:64])),
                     lambda m, s: public.verify(s, m, hasher=None))
    write(out / f"{EC}.json", result)
    for name in ("ML-DSA-44", "ML-DSA-65", SLH):
        algorithm = "SLH_DSA_PURE_SHA2_128S" if name == SLH else name
        with oqs.Signature(algorithm) as signer:
            pk = signer.generate_keypair()
            require(len(pk) == SIZES[name][1], name)
            result = measure(name, messages, signer.sign, lambda s: s,
                             lambda m, s: signer.verify(m, s, pk))
            write(out / f"{name}.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["collect", "time"])
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    if args.stage == "collect":
        collect(args.out)
    else:
        benchmark(args.out)
