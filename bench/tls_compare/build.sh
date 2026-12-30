#!/usr/bin/env bash
set -euo pipefail
root=${BUILD_ROOT:-"$PWD/.tls-build"}
mkdir -p "$root"
root=$(realpath "$root")
ssl="$root/ssl"
v=3.5.10
sha=809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03
oqs=5a1a854b0dc9f2141bdc771c555ee60c37950183
case ${1:-all} in
ssl|all)
  (
    cd "$root"
    file=openssl-$v.tar.gz
    if [[ ! -f $file ]]; then
      curl --retry 3 -fLsS "https://github.com/openssl/openssl/releases/download/openssl-$v/$file" -o "$file.part"
      mv "$file.part" "$file"
    fi
    echo "$sha  $file" | sha256sum -c -
    sha256sum "$file"
    if [[ ! -f "$ssl/ready-$sha" ]]; then
      tar -xzf "$file"
      cd "openssl-$v"
      ./Configure no-shared no-tests no-docs --prefix="$ssl" --openssldir="$ssl/etc" --libdir=lib -O1
      make -s -j2
      make -s install_sw
      touch "$ssl/ready-$sha"
    fi
    "$ssl/bin/openssl" version
    "$ssl/bin/openssl" version | grep -F "OpenSSL $v "
  )
  ;;
esac
case ${1:-all} in
oqs|all)
  src="$root/liboqs"
  if [[ ! -d "$src" ]]; then
    git clone --depth 1 --branch 0.16.0 https://github.com/open-quantum-safe/liboqs.git "$src"
  fi
  git -C "$src" rev-parse HEAD
  test "$(git -C "$src" rev-parse HEAD)" = "$oqs"
  cmake -S "$src" -B "$root/oqs-build" -DCMAKE_INSTALL_PREFIX="$root/oqs" \
    -DCMAKE_INSTALL_LIBDIR=lib -DOQS_USE_OPENSSL=OFF -DBUILD_SHARED_LIBS=ON \
    -DOQS_BUILD_ONLY_LIB=ON -DCMAKE_BUILD_TYPE=Release \
    '-DOQS_MINIMAL_BUILD=KEM_ml_kem_768;SIG_ml_dsa_65'
  cmake --build "$root/oqs-build" --target install --parallel 2
  ;;
esac
case ${1:-all} in
endpoint|all)
  cc -O2 -Wall -Wextra -Werror -I"$ssl/include" bench/tls_compare/endpoint.c \
    "$ssl/lib/libssl.a" "$ssl/lib/libcrypto.a" -pthread -ldl -o "$root/endpoint"
  ;;
esac
