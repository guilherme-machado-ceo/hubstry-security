#!/usr/bin/env bash
# Observe which TLS groups a stock Besu node accepts on JSON-RPC, with and
# without an OpenSSL-based reverse proxy (nginx) in front.
#
# Disposable CI runner only. The test certificate and its key are generated
# here, live in a temporary directory and are deleted at the end; a check
# before the end refuses to leave key material in the results folder.
#
# Every probe is classified as NEGOTIATED (handshake completed with the
# requested version and group), REJECTED (the service was up and answered
# with a TLS alert) or INCONCLUSIVE (anything else: service down, timeout,
# unexpected version or group, no evidence). The script exits non-zero when
# any probe is INCONCLUSIVE, when a proxy control does not give its expected
# result, or when required metadata is missing.
set -euo pipefail
out=$(realpath -m "${1:-results}")
mkdir -p "$out"
ossl="$PWD/.tls-build/ssl/bin/openssl"
# The built OpenSSL has no openssl.cnf; run it without one, as tls_compare does.
export OPENSSL_CONF=/dev/null
besu_image=${BESU_IMAGE:-hyperledger/besu:26.12.1}
nginx_image=${NGINX_IMAGE:-nginx:alpine}
here=$(cd "$(dirname "$0")" && pwd)
for image in "$besu_image" "$nginx_image"; do
  [[ "$image" =~ ^[a-z0-9./_-]+(:[A-Za-z0-9._-]+)?(@sha256:[0-9a-f]{64})?$ ]] \
    || { echo "erro: nome de imagem inválido: $image" >&2; exit 2; }
done

umask 077
work=$(mktemp -d)
cleanup() {
  docker logs besu >"$out/besu.log" 2>&1 || true
  docker logs proxy >"$out/proxy.log" 2>&1 || true
  docker rm -f besu proxy >/dev/null 2>&1 || true
  rm -rf "$work"
}
trap cleanup EXIT

fail() { echo "erro: $*" >&2; exit 1; }

"$ossl" version | tee "$out/client-openssl.txt"
grep -q '^OpenSSL 3\.5\.' "$out/client-openssl.txt" || fail "cliente OpenSSL não é 3.5"

# Ephemeral test identity (never committed, removed by the trap).
"$ossl" req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
  -keyout "$work/key.pem" -out "$work/cert.pem" -days 1 -subj /CN=localhost \
  -addext subjectAltName=DNS:localhost,IP:127.0.0.1 2>/dev/null
head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n' >"$work/pw"
"$ossl" pkcs12 -export -inkey "$work/key.pem" -in "$work/cert.pem" \
  -out "$work/ks.p12" -passout "file:$work/pw"
# The containers run as their own users, so the files they read must be
# readable by others. The directory is traversable but not listable.
chmod 711 "$work"
chmod 644 "$work/cert.pem" "$work/key.pem" "$work/pw" "$work/ks.p12"

# Images: record the digest actually pulled. A tag without @sha256 is allowed
# but marked as unpinned in the summary.
: >"$out/images.txt"
for image in "$besu_image" "$nginx_image"; do
  docker pull -q "$image" >/dev/null
  digest=$(docker image inspect --format '{{index .RepoDigests 0}}' "$image")
  [ -n "$digest" ] || fail "sem digest para $image"
  case "$image" in *@sha256:*) pinned=yes ;; *) pinned=no ;; esac
  printf '%s %s pinned=%s\n' "$image" "$digest" "$pinned" | tee -a "$out/images.txt"
done

docker run -d --name besu --network host -v "$work:/tls:ro" "$besu_image" \
  --p2p-enabled=false --rpc-http-enabled --rpc-http-host=127.0.0.1 \
  --rpc-http-port=8545 --host-allowlist='*' \
  --rpc-http-tls-enabled --rpc-http-tls-keystore-file=/tls/ks.p12 \
  --rpc-http-tls-keystore-password-file=/tls/pw >/dev/null

rpc='{"jsonrpc":"2.0","method":"eth_chainId","params":[],"id":1}'
# Ready means a valid JSON-RPC answer: id 1, no error, a hex chain id.
rpc_ok() { # file
  python3 -I - "$1" <<'PY'
import json, re, sys
try:
    r = json.load(open(sys.argv[1]))
except Exception:
    sys.exit(1)
ok = (isinstance(r, dict) and r.get("id") == 1 and "error" not in r
      and isinstance(r.get("result"), str) and re.fullmatch(r"0x[0-9a-fA-F]+", r["result"]))
sys.exit(0 if ok else 1)
PY
}
wait_rpc() { # port file tries pause
  local port=$1 file=$2 tries=$3 pause=$4
  for _ in $(seq 1 "$tries"); do
    if curl -sk --connect-timeout 3 --max-time 5 "https://127.0.0.1:$port" \
        -H 'Content-Type: application/json' -d "$rpc" >"$file" 2>/dev/null && rpc_ok "$file"; then
      echo yes; return
    fi
    sleep "$pause"
  done
  echo no
}

besu_ready=$(wait_rpc 8545 "$out/besu-rpc.json" 90 2)
echo "besu_ready=$besu_ready" | tee "$out/status.txt"
timeout 30 docker exec besu sh -c 'java -version 2>&1; besu --version 2>&1' >"$out/besu-runtime.txt" 2>&1 \
  || fail "não foi possível registrar java e besu"
grep -qi 'version' "$out/besu-runtime.txt" || fail "versões de java e besu ausentes"

cat >"$work/nginx.conf" <<'CONF'
events {}
http {
  server {
    listen 127.0.0.1:8443 ssl;
    ssl_certificate /tls/cert.pem;
    ssl_certificate_key /tls/key.pem;
    ssl_protocols TLSv1.3;
    ssl_ecdh_curve X25519MLKEM768:X25519;
    location / {
      proxy_pass https://127.0.0.1:8545;
      proxy_ssl_verify off;
    }
  }
}
CONF
chmod 644 "$work/nginx.conf"
docker run -d --name proxy --network host -v "$work:/tls:ro" \
  -v "$work/nginx.conf:/etc/nginx/nginx.conf:ro" "$nginx_image" >/dev/null
timeout 30 docker exec proxy nginx -V >"$out/proxy-runtime.txt" 2>&1 || fail "não foi possível registrar nginx -V"
grep -q 'built with OpenSSL' "$out/proxy-runtime.txt" || fail "nginx -V não mostra a versão do OpenSSL"
proxy_ready=$(wait_rpc 8443 "$out/proxy-rpc.json" 30 1)
echo "proxy_ready=$proxy_ready" | tee -a "$out/status.txt"

probe() { # name port openssl-args...
  local name=$1 port=$2; shift 2
  local rc=0
  timeout 20 "$ossl" s_client -connect "127.0.0.1:$port" -servername localhost "$@" \
    </dev/null >"$out/probe-$name.txt" 2>&1 || rc=$?
  echo "$rc" >"$out/probe-$name.rc"
}
probe besu-tls13-default     8545 -tls1_3
probe besu-tls13-mlkem-only  8545 -tls1_3 -groups X25519MLKEM768
probe besu-tls13-x25519-only 8545 -tls1_3 -groups X25519
probe besu-tls12             8545 -tls1_2
probe proxy-tls13-default     8443 -tls1_3
probe proxy-tls13-mlkem-only  8443 -tls1_3 -groups X25519MLKEM768
probe proxy-tls13-x25519-only 8443 -tls1_3 -groups X25519
probe proxy-tls12             8443 -tls1_2

python3 -I "$here/classify.py" "$out" "$besu_ready" "$proxy_ready" | tee "$out/summary.txt"
status=${PIPESTATUS[0]}

# Remove TLS session secrets (master key, session ID, ticket) before upload.
python3 -I "$here/sanitize.py" "$out"/probe-*.txt >"$out/sanitize.txt"
if grep -lE '^[[:space:]]*Master-Key: [0-9A-F]' "$out"/probe-*.txt >/dev/null 2>&1; then
  fail "material de sessão TLS ainda presente nos resultados"
fi

# No key material may leave the runner.
if grep -rlE -- '-----BEGIN ([A-Z ]+ )?PRIVATE KEY-----' "$out" >/dev/null 2>&1 \
   || find "$out" -name '*.p12' -o -name '*.pem' | grep -q .; then
  fail "material de chave encontrado em $out"
fi
exit "$status"
