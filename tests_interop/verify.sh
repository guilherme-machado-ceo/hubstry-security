#!/bin/bash
# Package for a later run on the operator's own machine.
# Uses only /usr/bin/openssl. Does not cover ML-KEM.
set -u

echo "Este pacote não cobre ML-KEM."
echo "Este script usa somente /usr/bin/openssl e imprime a identificacao do sistema em que corre."
echo "Uma execucao neste host nao e o resultado da execucao no UBI 10."

if [[ ! -x /usr/bin/openssl ]]; then
  echo "openssl do sistema ausente em /usr/bin/openssl" >&2
  exit 1
fi

if [[ -r /etc/redhat-release ]]; then
  echo "sistema: $(cat /etc/redhat-release)"
else
  echo "sistema: /etc/redhat-release ausente"
fi
echo "openssl: $(/usr/bin/openssl version)"
if command -v rpm >/dev/null 2>&1; then
  echo "rpm: $(rpm -q openssl 2>/dev/null || echo ausente)"
else
  echo "rpm: comando ausente"
fi

root=$(cd "$(dirname "$0")" && pwd)
fail=0

check_verify() {
  local expect="$1"
  local key="$2"
  local message="$3"
  local signature="$4"
  local label="$5"
  local out rc pem
  pem=$(mktemp)
  if ! /usr/bin/openssl pkey -pubin -inform DER -in "$key" -out "$pem" >/dev/null 2>&1; then
    rm -f "$pem"
    echo "falha de formato ao ler SPKI DER $label" >&2
    fail=1
    return
  fi
  set +e
  out=$(/usr/bin/openssl pkeyutl -verify -rawin -pubin \
    -inkey "$pem" -in "$message" -sigfile "$signature" 2>&1)
  rc=$?
  set -e
  rm -f "$pem"
  if [[ "$expect" == accept ]]; then
    if [[ $rc -eq 0 && "$out" == *"Signature Verified Successfully"* && "$out" != *"Signature Verification Failure"* ]]; then
      echo "aceito $label"
      return
    fi
  elif [[ "$expect" == reject ]]; then
    if [[ $rc -ne 0 && "$out" == *"Signature Verification Failure"* && "$out" != *"Signature Verified Successfully"* ]]; then
      echo "recusado $label"
      return
    fi
  fi
  echo "falha $label exit=$rc" >&2
  fail=1
}

shopt -s nullglob
found=0
for alg in ML-DSA-65 SLH-DSA-SHA2-128s; do
  for round in "$root/$alg"/round-*; do
    found=1
    name="$alg/$(basename "$round")"
    check_verify accept "$round/public.spki.der" "$round/message.bin" \
      "$round/signature.bin" "$name valido"
    check_verify reject "$round/public.spki.der" "$round/message.tampered.bin" \
      "$round/signature.bin" "$name mensagem adulterada"
    check_verify reject "$round/public.spki.der" "$round/message.bin" \
      "$round/signature.tampered.bin" "$name assinatura adulterada"
    check_verify reject "$round/wrong-public.spki.der" "$round/message.bin" \
      "$round/signature.bin" "$name chave publica errada"
  done
done

if [[ $found -eq 0 ]]; then
  echo "nenhum vetor de assinatura encontrado" >&2
  exit 1
fi

echo "Este pacote não cobre ML-KEM."
exit "$fail"
