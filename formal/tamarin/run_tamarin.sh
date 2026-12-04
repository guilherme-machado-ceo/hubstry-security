#!/usr/bin/env bash
# Reproduction helper for M2-F. Downloads only official, checksummed releases
# into a per-run temporary directory; no verifier binary is versioned here.
set -u

if [ "$#" -lt 3 ] || [ "$#" -gt 4 ]; then
  echo "usage: bash formal/tamarin/run_tamarin.sh MODEL RESULT_PREFIX LEMMA_OR_ALL [WALL_LIMIT_SECONDS]" >&2
  exit 64
fi

model="$1"
prefix="$2"
lemma="$3"
wall_limit="${4:-600}"
results_dir="formal/tamarin/results"
work_dir="$(mktemp -d /tmp/hsl-v2-tamarin.XXXXXX)"
trap 'rm -rf "$work_dir"' EXIT

mkdir -p "$results_dir"
stdout_file="$results_dir/${prefix}.stdout"
stderr_file="$results_dir/${prefix}.stderr"
metadata_file="$results_dir/${prefix}.metadata"

tamarin_url="https://github.com/tamarin-prover/tamarin-prover/releases/download/1.12.0/tamarin-prover-1.12.0-linux64-ubuntu.tar.gz"
tamarin_sha="201be06f469e47cff554df6ca93db8366fc2c69d70c61fcbd1370a1074b469c6"
maude_url="https://github.com/maude-lang/Maude/releases/download/Maude3.5.1/Maude-3.5.1-linux-x86_64.zip"
maude_sha="72ed1ca87e3b3d0dfc6ee1436baf154bf04c45ff97d521bec040c5e8dfc8f92c"

set +e
curl --fail --location --silent --show-error --output "$work_dir/tamarin.tar.gz" "$tamarin_url"
tamarin_download=$?
if [ "$tamarin_download" -eq 0 ]; then
  printf '%s  %s\n' "$tamarin_sha" "$work_dir/tamarin.tar.gz" | sha256sum --check
  tamarin_checksum=$?
else
  tamarin_checksum=1
fi
curl --fail --location --silent --show-error --output "$work_dir/maude.zip" "$maude_url"
maude_download=$?
if [ "$maude_download" -eq 0 ]; then
  printf '%s  %s\n' "$maude_sha" "$work_dir/maude.zip" | sha256sum --check
  maude_checksum=$?
else
  maude_checksum=1
fi

if [ "$tamarin_checksum" -eq 0 ] && [ "$maude_checksum" -eq 0 ]; then
  tar --extract --gzip --file "$work_dir/tamarin.tar.gz" --directory "$work_dir"
  unzip -oq "$work_dir/maude.zip" -d "$work_dir/maude"
  chmod +x "$work_dir/tamarin-prover" "$work_dir/maude/maude"
  if [ "$lemma" = "all" ]; then
    verifier_command=("$work_dir/tamarin-prover" --prove "$model")
  else
    verifier_command=("$work_dir/tamarin-prover" "--prove=$lemma" "$model")
  fi
  SECONDS=0
  /usr/bin/timeout --preserve-status "$wall_limit" env PATH="$work_dir/maude:$PATH" "${verifier_command[@]}" >"$stdout_file" 2>"$stderr_file"
  verifier_exit=$?
  elapsed=$SECONDS
else
  verifier_exit=125
  elapsed=0
fi

if [ "$verifier_exit" -eq 124 ] || [ "$verifier_exit" -eq 143 ]; then
  did_timeout=yes
else
  did_timeout=no
fi
{
  printf 'model=%s\n' "$model"
  printf 'model_sha256='; sha256sum "$model" | cut -d' ' -f1
  printf 'command='
  if [ "$lemma" = "all" ]; then
    printf 'tamarin-prover --prove %s\n' "$model"
  else
    printf 'tamarin-prover --prove=%s %s\n' "$lemma" "$model"
  fi
  printf 'wall_limit_seconds=%s\n' "$wall_limit"
  printf 'verifier_exit_code=%s\n' "$verifier_exit"
  printf 'elapsed_seconds=%s\n' "$elapsed"
  printf 'timeout=%s\n' "$did_timeout"
  printf 'tamarin_release=1.12.0\n'
  printf 'tamarin_source=%s\n' "$tamarin_url"
  printf 'tamarin_asset_sha256=%s\n' "$tamarin_sha"
  printf 'maude_release=3.5.1\n'
  printf 'maude_source=%s\n' "$maude_url"
  printf 'maude_asset_sha256=%s\n' "$maude_sha"
  printf 'cpu_count='; nproc
  printf 'memory_available='; free -b | awk '/^Mem:/ {print $7}'
  printf 'installation=temporary official release archives, SHA-256 checked, extracted under mktemp\n'
} >"$metadata_file"

# The metadata records verifier failure so all raw evidence persists.
exit 0
