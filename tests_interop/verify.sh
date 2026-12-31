#!/bin/bash
# Package for a later run on the operator's own machine.
# Uses only /usr/bin/openssl. Does not cover ML-KEM.
# Success needs the complete package: 23 rounds, 4 checks each, 92 in total.
set -u
export LC_ALL=C

openssl_bin=/usr/bin/openssl
families="ML-DSA-65:20 SLH-DSA-SHA2-128s:3"
expected_total=92
files="message.bin message.tampered.bin public.spki.der signature.bin signature.tampered.bin wrong-public.spki.der"

echo "Este pacote não cobre ML-KEM."
echo "Este script usa somente $openssl_bin e imprime a identificacao do sistema em que corre."
echo "Uma execucao neste host nao e o resultado da execucao no UBI 10."

if [[ ! -x $openssl_bin ]]; then
  echo "openssl do sistema ausente em $openssl_bin" >&2
  exit 1
fi
if [[ -r /etc/redhat-release ]]; then
  echo "sistema: $(cat /etc/redhat-release)"
else
  echo "sistema: /etc/redhat-release ausente"
fi
echo "openssl: $("$openssl_bin" version)"
if command -v rpm >/dev/null 2>&1; then
  echo "rpm: $(rpm -q openssl 2>/dev/null || echo ausente)"
else
  echo "rpm: comando ausente"
fi

root=$(cd "$(dirname "$0")" && pwd) || exit 1
work=$(mktemp -d) || exit 1
trap 'rm -rf "$work"' EXIT
passed=0
failed=0

problem() {
  echo "falha: $1" >&2
  failed=$((failed + 1))
}

# Same rule as classify_verify in guards.py: anything besides the verdict
# and the provider's signature-failure reason is an operational error.
verdict() {
  local rc=0 out err
  if ! "$openssl_bin" pkey -pubin -inform DER -in "$1" -out "$work/key.pem" >/dev/null 2>&1; then
    echo operational_error
    return
  fi
  "$openssl_bin" pkeyutl -verify -rawin -pubin -inkey "$work/key.pem" \
    -in "$2" -sigfile "$3" >"$work/out" 2>"$work/err" || rc=$?
  out=$(cat "$work/out")
  err=$(cat "$work/err")
  if [[ $rc -eq 0 && $out == "Signature Verified Successfully" && -z $err ]]; then
    echo accept
  elif [[ $rc -eq 1 && $out == "Signature Verification Failure" && -n $err ]] &&
    ! grep -qvE '^[0-9A-F]+:error:[0-9A-F]+:digital envelope routines:[^:]*:provider signature failure:' "$work/err"; then
    echo crypto_reject
  else
    echo operational_error
  fi
}

check() {
  local expect=$1 label=$2 got
  got=$(verdict "$3" "$4" "$5")
  if [[ $got == "$expect" ]]; then
    echo "$got $label"
    passed=$((passed + 1))
  else
    problem "$label: esperado $expect, obtido $got"
  fi
}

for family in $families; do
  alg=${family%:*}
  rounds=${family#*:}
  want=$(for ((i = 0; i < rounds; i++)); do printf 'round-%02d\n' "$i"; done)
  have=$(ls -A "$root/$alg" 2>/dev/null)
  if [[ $have != "$want" ]]; then
    problem "$alg: rodadas diferentes das $rounds esperadas"
    continue
  fi
  for name in $want; do
    dir=$root/$alg/$name
    if [[ $(ls -A "$dir" | tr '\n' ' ') != "$files " ]]; then
      problem "$alg/$name: arquivos diferentes dos esperados"
      continue
    fi
    check accept "$alg/$name valido" "$dir/public.spki.der" "$dir/message.bin" "$dir/signature.bin"
    check crypto_reject "$alg/$name mensagem adulterada" "$dir/public.spki.der" "$dir/message.tampered.bin" "$dir/signature.bin"
    check crypto_reject "$alg/$name assinatura adulterada" "$dir/public.spki.der" "$dir/message.bin" "$dir/signature.tampered.bin"
    check crypto_reject "$alg/$name chave publica errada" "$dir/wrong-public.spki.der" "$dir/message.bin" "$dir/signature.bin"
  done
done

echo "Este pacote não cobre ML-KEM."
echo "total: $passed de $expected_total, falhas: $failed"
[[ $passed -eq $expected_total && $failed -eq 0 ]]
