"""Regression test for the exit path of probe.sh, without Docker or network.

docker, curl and openssl are replaced by stubs: the services never become
ready and every s_client call fails while printing a session master key.
The run must fail, still sanitize every output, and write publish.ok, which
the workflow requires before it copies or uploads anything. When key
material reaches the results folder, publish.ok must not be written.

Run: python3 -m unittest bench.besu_tls.test_probe_flow
"""
import os
import pathlib
import stat
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent

DOCKER = r"""#!/usr/bin/env bash
case "$1" in
  image) echo "$4@sha256:0000000000000000000000000000000000000000000000000000000000000000" ;;
  exec) if [ "$2" = proxy ]; then echo "built with OpenSSL 3.5.10"; else echo "openjdk version stub"; fi ;;
  logs) [ -n "${STUB_LEAK:-}" ] && echo "-----BEGIN PRIVATE KEY-----" ; echo "stub log" ;;
esac
exit 0
"""

CURL = "#!/usr/bin/env bash\nexit 7\n"

OPENSSL = r"""#!/usr/bin/env bash
cmd=$1; shift
case "$cmd" in
  version) echo "OpenSSL 3.5.10 stub" ;;
  req|pkcs12)
    while [ $# -gt 0 ]; do
      case "$1" in -keyout|-out) : >"$2"; shift ;; esac
      shift
    done ;;
  s_client)
    echo "    Master-Key: 01C03FF8F91DDB98D704D525B3282678"
    echo "New, (NONE), Cipher is (NONE)"
    exit 1 ;;
esac
"""


def stub(folder, name, body):
    path = folder / name
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


class ProbeExitPath(unittest.TestCase):
    def run_probe(self, leak=False):
        tmp = pathlib.Path(tempfile.mkdtemp())
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        stub(bin_dir, "docker", DOCKER)
        stub(bin_dir, "curl", CURL)
        ossl = stub(bin_dir, "openssl-stub", OPENSSL)
        out = tmp / "results"
        env = dict(os.environ, PATH=f"{bin_dir}:{os.environ['PATH']}", OSSL=str(ossl),
                   BESU_READY_TRIES="1", PROXY_READY_TRIES="1")
        if leak:
            env["STUB_LEAK"] = "1"
        proc = subprocess.run(["bash", str(HERE / "probe.sh"), str(out)], env=env,
                              capture_output=True, text=True, timeout=120)
        return proc, out

    def test_inconclusive_run_still_sanitizes_and_may_publish(self):
        proc, out = self.run_probe()
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        rows = (out / "results.tsv").read_text(encoding="utf-8").splitlines()[1:]
        self.assertEqual(len(rows), 8)
        self.assertTrue(all("\tINCONCLUSIVE\t" in r for r in rows))
        for f in out.glob("probe-*.txt"):
            text = f.read_text(encoding="utf-8")
            self.assertNotIn("01C03FF8", text, f.name)
            self.assertIn("Master-Key: [removed]", text, f.name)
        self.assertTrue((out / "publish.ok").exists())

    def test_key_material_blocks_publishing(self):
        proc, out = self.run_probe(leak=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertFalse((out / "publish.ok").exists())


if __name__ == "__main__":
    unittest.main()
