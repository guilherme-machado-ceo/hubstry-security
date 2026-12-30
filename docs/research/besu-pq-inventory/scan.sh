#!/usr/bin/env bash
# Busca estática reproduzível da criptografia do Hyperledger Besu.
# Não compila o Besu: faz um clone raso da tag de release e roda ripgrep.
#
# Uso:
#   ./scan.sh clone    clone raso da tag fixada e conferência do SHA
#   ./scan.sh search   roda os padrões e compara com search-summary.tsv
#   ./scan.sh verify   confere cada arquivo:linha dos CSV contra o código
#   ./scan.sh all      as três etapas, nessa ordem
#
# Requisitos: git, ripgrep (rg), python3.
# Variável opcional: BESU_PQ_WORK (diretório de trabalho; padrão /tmp/besu-pq-inventory).
set -euo pipefail

BESU_REPO="https://github.com/besu-eth/besu.git"
BESU_TAG="26.12.1"
BESU_SHA="fd5c6b04693880e79d4331ec2adc9e338b3d41fb"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="${BESU_PQ_WORK:-/tmp/besu-pq-inventory}"
SRC="$WORK/besu"
HITS="$WORK/hits"

# Código de produção apenas: testes, fixtures, benchmarks e ferramentas de teste ficam fora.
EXCLUDES=(
  -g '!**/src/test/**' -g '!**/src/test-support/**' -g '!**/src/testFixtures/**'
  -g '!**/src/integration-test/**' -g '!**/src/jmh/**'
  -g '!acceptance-tests/**' -g '!testfuzz/**' -g '!testutil/**'
  -g '!ethereum/referencetests/**' -g '!ethereum/evmtool/**'
)

# id <TAB> escopo <TAB> padrão (regex do ripgrep)
# escopo "java" = todos os .java de produção; qualquer outro valor é um caminho relativo ao Besu.
patterns() {
  cat <<'PATTERNS'
S-A1	java	recoverPublicKeyFromSignature\(
S-A2	java	SignatureAlgorithmFactory\.(getInstance|switchInstance)\(
S-A3	java	keccak256\(|Hash\.hash\(
S-A4	java	SecureRandom
S-A5	java	static final (SignatureAlgorithm|Supplier<SignatureAlgorithm>)\s
S-B1	java	nodeKey\.sign\(
S-B2	java	signatureToAddress\(
S-B3	java	decodeSignature\(
S-C1	java	calculateECDHKeyAgreement(Compressed)?\(
S-C2	java	Cipher\.getInstance\(|new (SICBlockCipher|AESEngine|HMac|KeccakDigest|SHA256Digest)\(
S-C3	java	(MessageDigest|Mac|Signature|KeyPairGenerator|KeyFactory|KeyAgreement|SecretKeyFactory|KeyStore)\.getInstance\(
S-C4	java	(?i)p2p[-_]?tls
S-D1	java	setSsl\(|setEnabledSecureTransportProtocols|addEnabledCipherSuite|setClientAuth\(|setUseAlpn\(
S-D2	java	PfxOptions|JksOptions|PemKeyCertOptions|PemTrustOptions
S-D3	java	TLSv1|SSLv3|DEFAULT_TLS_PROTOCOLS
S-D4	java	namedGroups|jdk\.tls
S-D5	java	JwtAlgorithm\.|RS256|HS256|ES256
S-D6	java	setSslEngineOptions|OpenSSLEngineOptions|JdkSSLEngineOptions
S-D7	ethereum/api/src/main/java/org/hyperledger/besu/ethereum/api/jsonrpc/websocket	setEnabledSecureTransportProtocols|addEnabledCipherSuite
S-E1	java	loadKeyPair\(|storeKeyPair\(|storeKeyFile\(|getDefaultKeyFile\(
S-E2	java	\bSecurityModule\b
S-R1	java	(?i)web3signer|ethsigner
S-R2	evm/src/main/java/org/hyperledger/besu/evm/precompile/MainnetPrecompiledContracts.java	registry\.put\(
S-R3	platform/build.gradle	bouncycastle|org\.hyperledger\.besu:|tuweni|vertx|netty|consensys\.protocols|spring-security-crypto|jna
PATTERNS
}

need() {
  command -v "$1" >/dev/null 2>&1 || { echo "erro: comando ausente: $1" >&2; exit 2; }
}

cmd_clone() {
  need git
  mkdir -p "$WORK"
  if [ ! -d "$SRC/.git" ]; then
    git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$BESU_TAG" "$BESU_REPO" "$SRC"
  fi
  local got
  got="$(git -C "$SRC" rev-parse HEAD)"
  if [ "$got" != "$BESU_SHA" ]; then
    echo "erro: a tag $BESU_TAG aponta para $got, esperado $BESU_SHA" >&2
    exit 1
  fi
  echo "besu $BESU_TAG @ $got"
}

# ripgrep sai com 0 (achou), 1 (nada achou) ou 2+ (erro). Só 0 e 1 valem;
# um erro não pode virar "zero ocorrências" no resumo.
rg_run() {
  local out="$1" id="$2" rc=0
  shift 2
  (cd "$SRC" && rg -n --no-heading --sort path "$@") > "$out" || rc=$?
  if [ "$rc" -gt 1 ]; then
    echo "erro: ripgrep falhou (código $rc) no padrão $id" >&2
    exit 1
  fi
}

# Confere o commit também quando search ou verify rodam sozinhos.
check_commit() {
  [ -d "$SRC" ] || { echo "erro: rode './scan.sh clone' antes" >&2; exit 2; }
  if [ -d "$SRC/.git" ]; then
    local got
    got="$(git -C "$SRC" rev-parse HEAD)"
    if [ "$got" != "$BESU_SHA" ]; then
      echo "erro: o checkout está em $got, esperado $BESU_SHA" >&2
      exit 1
    fi
  else
    echo "aviso: $SRC não é checkout git; o commit não pôde ser conferido" >&2
  fi
}

cmd_search() {
  need rg
  check_commit
  rm -rf "$HITS"
  mkdir -p "$HITS"
  local out="$WORK/search-summary.tsv"
  printf 'id\tescopo\tpadrao\tlinhas\tarquivos\n' > "$out"
  local id scope pat lines files
  while IFS=$'\t' read -r id scope pat; do
    [ -n "$id" ] || continue
    if [ "$scope" = "java" ]; then
      rg_run "$HITS/$id.raw" "$id" -g '*.java' "${EXCLUDES[@]}" -e "$pat" .
      sed 's|^\./||' "$HITS/$id.raw" > "$HITS/$id.txt"
    else
      rg_run "$HITS/$id.raw" "$id" --with-filename -e "$pat" "$scope"
      mv "$HITS/$id.raw" "$HITS/$id.txt"
    fi
    lines="$(wc -l < "$HITS/$id.txt" | tr -d ' ')"
    files="$(cut -d: -f1 "$HITS/$id.txt" | sort -u | wc -l | tr -d ' ')"
    printf '%s\t%s\t%s\t%s\t%s\n' "$id" "$scope" "$pat" "$lines" "$files" >> "$out"
  done < <(patterns)
  echo "ocorrências em $HITS, resumo em $out"
  if [ -f "$HERE/search-summary.tsv" ]; then
    if diff -u "$HERE/search-summary.tsv" "$out"; then
      echo "resumo idêntico ao search-summary.tsv versionado"
    else
      echo "erro: o resumo difere do search-summary.tsv versionado" >&2
      exit 1
    fi
  fi
}

cmd_verify() {
  need python3
  check_commit
  python3 - "$SRC" "$HERE" <<'PY'
import csv, os, sys

src, here = sys.argv[1], sys.argv[2]
bad = 0
total = 0
for name in ("inventory.csv", "annex-evm-precompiles.csv", "libraries.csv"):
    with open(os.path.join(here, name), newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            total += 1
            path = os.path.join(src, row["file"])
            try:
                with open(path, encoding="utf-8") as code:
                    lines = code.read().split("\n")
            except OSError:
                print(f"{name}: arquivo ausente: {row['file']}")
                bad += 1
                continue
            n = int(row["line"])
            if n < 1 or n > len(lines) or row["anchor"] not in lines[n - 1]:
                print(f"{name}: âncora não encontrada em {row['file']}:{n}")
                bad += 1
print(f"{total} linhas conferidas, {bad} divergentes")
sys.exit(1 if bad else 0)
PY
}

case "${1:-all}" in
  clone) cmd_clone ;;
  search) cmd_search ;;
  verify) cmd_verify ;;
  all) cmd_clone; cmd_search; cmd_verify ;;
  *) echo "uso: $0 [clone|search|verify|all]" >&2; exit 2 ;;
esac
