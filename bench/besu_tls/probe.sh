#!/usr/bin/env bash
# Observe which TLS groups a stock Hyperledger Besu node accepts on JSON-RPC,
# with and without an OpenSSL-based reverse proxy in front.
# Disposable CI runner only. The test certificate and its key are generated
# here, live in a temporary directory and are deleted at the end.
set -euo pipefail
out=$(realpath -m "${1:-results}")
mkdir -p "$out"
ossl="$PWD/.tls-build/ssl/bin/openssl"
besu_image=${BESU_IMAGE:-hyperledger/besu:26.12.1}
nginx_image=${NGINX_IMAGE:-nginx:alpine}
work=$(mktemp -d)
cleanup() {
  docker logs besu >"$out/besu.log" 2>&1 || true
  docker logs proxy >"$out/proxy.log" 2>&1 || true
  docker rm -f besu proxy >/dev/null 2>&1 || true
  rm -rf "$work"
}
trap cleanup EXIT

"$ossl" version | tee "$out/client-openssl.txt"

# Ephemeral test identity (never committed, removed by the trap).
"$ossl" req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
  -keyout "$work/key.pem" -out "$work/cert.pem" -days 1 -subj /CN=localhost \
  -addext subjectAltName=DNS:localhost,IP:127.0.0.1 2>/dev/null
head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n' >"$work/pw"
"$ossl" pkcs12 -export -inkey "$work/key.pem" -in "$work/cert.pem" \
  -out "$work/ks.p12" -passout "file:$work/pw"
chmod 755 "$work"
chmod 644 "$work"/*

for image in "$besu_image" "$nginx_image"; do
  docker pull -q "$image" >/dev/null
  printf '%s %s\n' "$image" "$(docker image inspect --format '{{index .RepoDigests 0}}' "$image")"
done | tee "$out/images.txt"

docker run -d --name besu --network host -v "$work:/tls:ro" "$besu_image" \
  --p2p-enabled=false --rpc-http-enabled --rpc-http-host=127.0.0.1 \
  --rpc-http-port=8545 --host-allowlist='*' \
  --rpc-http-tls-enabled --rpc-http-tls-keystore-file=/tls/ks.p12 \
  --rpc-http-tls-keystore-password-file=/tls/pw >/dev/null

rpc='{"jsonrpc":"2.0","method":"eth_chainId","params":[],"id":1}'
ready=no
for _ in $(seq 1 90); do
  if curl -fsk https://127.0.0.1:8545 -H 'Content-Type: application/json' -d "$rpc" >"$out/besu-rpc.json" 2>/dev/null; then
    ready=yes; break
  fi
  sleep 2
done
echo "besu_ready=$ready" | tee "$out/status.txt"
docker exec besu sh -c 'java -version 2>&1; besu --version 2>&1' >"$out/besu-runtime.txt" 2>&1 || true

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
docker run -d --name proxy --network host -v "$work:/tls:ro" \
  -v "$work/nginx.conf:/etc/nginx/nginx.conf:ro" "$nginx_image" >/dev/null
docker exec proxy nginx -V >"$out/proxy-runtime.txt" 2>&1 || true
proxy=no
for _ in $(seq 1 30); do
  if curl -fsk https://127.0.0.1:8443 -H 'Content-Type: application/json' -d "$rpc" >"$out/proxy-rpc.json" 2>/dev/null; then
    proxy=yes; break
  fi
  sleep 1
done
echo "proxy_ready=$proxy" | tee -a "$out/status.txt"

probe() { # name port openssl-args...
  local name=$1 port=$2; shift 2
  local rc=0
  "$ossl" s_client -connect "127.0.0.1:$port" -servername localhost "$@" \
    </dev/null >"$out/probe-$name.txt" 2>&1 || rc=$?
  printf '%s rc=%s %s\n' "$name" "$rc" \
    "$(grep -E '^[[:space:]]*(Negotiated TLS1.3 group|Server Temp Key|Protocol *:|New, )' "$out/probe-$name.txt" | tr '\n' ' ')"
}
{
  probe besu-tls13-default 8545 -tls1_3
  probe besu-tls13-mlkem-only 8545 -tls1_3 -groups X25519MLKEM768
  probe besu-tls13-x25519-only 8545 -tls1_3 -groups X25519
  probe besu-tls12 8545 -tls1_2
  probe proxy-tls13-mlkem-only 8443 -tls1_3 -groups X25519MLKEM768
  probe proxy-tls13-x25519-only 8443 -tls1_3 -groups X25519
} | tee "$out/summary.txt"
