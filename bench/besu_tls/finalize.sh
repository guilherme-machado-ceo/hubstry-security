#!/usr/bin/env bash
# Run on every exit of probe.sh, success or failure. Removes TLS session
# secrets from the s_client outputs, then checks that no key material is
# left. Only when both succeed does it write OUT/publish.ok, which the
# workflow requires before it copies or uploads anything.
set -uo pipefail
out=$1
here=$(cd "$(dirname "$0")" && pwd)
rm -f "$out/publish.ok"
shopt -s nullglob
probes=("$out"/probe-*.txt)
if [ "${#probes[@]}" -gt 0 ]; then
  python3 -I "$here/sanitize.py" "${probes[@]}" >"$out/sanitize.txt" \
    || { echo "erro: a limpeza das saídas TLS falhou" >&2; exit 1; }
  if grep -lE '^[[:space:]]*Master-Key: [0-9A-Fa-f]' "${probes[@]}" >/dev/null; then
    echo "erro: material de sessão TLS ainda presente" >&2; exit 1
  fi
fi
if grep -rlE -- '-----BEGIN ([A-Z ]+ )?PRIVATE KEY-----' "$out" >/dev/null \
   || [ -n "$(find "$out" \( -name '*.p12' -o -name '*.pem' -o -name '*.key' \) -print -quit)" ]; then
  echo "erro: material de chave encontrado em $out" >&2; exit 1
fi
date -u +%Y-%m-%dT%H:%M:%SZ >"$out/publish.ok"
