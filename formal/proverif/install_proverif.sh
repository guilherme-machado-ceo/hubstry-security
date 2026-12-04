#!/usr/bin/env bash
# Acquire the source archive. The caller supplies the pinned checksum and sources.
set -euo pipefail

if (( $# < 3 )) || [[ ! $1 =~ ^[0-9a-f]{64}$ ]]; then
    printf 'Usage: %s SHA256 DESTINATION URL [URL ...]\n' "$0" >&2
    exit 2
fi
expected=$1
destination=$2
shift 2

matches_checksum() {
    local digest
    digest=$(sha256sum -- "$1") || return
    [[ ${digest%% *} == "$expected" ]]
}

if [[ -e $destination ]]; then
    if matches_checksum "$destination"; then
        printf 'Source: Actions cache (SHA-256 verified: %s)\n' "$expected"
        exit 0
    fi
    printf 'Cached package failed SHA-256 verification; removing local copy.\n' >&2
    rm -f -- "$destination"
else
    printf 'No cached archive available.\n'
fi

mkdir -p -- "$(dirname -- "$destination")"
temporary=$(mktemp "${destination}.XXXXXX")
trap 'rm -f -- "$temporary"' EXIT

for url in "$@"; do
    printf 'Trying source: %s\n' "$url"
    if ! curl --fail --silent --show-error --location \
        --proto '=https,file' --proto-redir '=https' \
        --connect-timeout 5 --max-time 15 \
        --retry 2 --retry-delay 1 --retry-max-time 35 \
        --output "$temporary" -- "$url"; then
        printf 'Download failed: %s\n' "$url" >&2
    elif matches_checksum "$temporary"; then
        mv -f -- "$temporary" "$destination"
        printf 'Source: %s (SHA-256 verified: %s)\n' "$url" "$expected"
        exit 0
    else
        printf 'SHA-256 mismatch: %s\n' "$url" >&2
    fi
    rm -f -- "$temporary"
done

printf 'No authorized source supplied an archive matching SHA-256 %s.\n' "$expected" >&2
exit 1
