#!/usr/bin/env bash
set -euo pipefail
root="$PWD/.besu-build"
mkdir "$root"
src="$root/liboqs"
git clone --depth 1 --branch 0.16.0 https://github.com/open-quantum-safe/liboqs.git "$src"
git -C "$src" rev-parse HEAD
test "$(git -C "$src" rev-parse HEAD)" = 5a1a854b0dc9f2141bdc771c555ee60c37950183
cmake -S "$src" -B "$root/build" -DCMAKE_INSTALL_PREFIX="$root/oqs" \
  -DCMAKE_INSTALL_LIBDIR=lib -DOQS_USE_OPENSSL=OFF -DBUILD_SHARED_LIBS=ON \
  -DOQS_BUILD_ONLY_LIB=ON -DCMAKE_BUILD_TYPE=Release \
  '-DOQS_MINIMAL_BUILD=SIG_ml_dsa_44;SIG_ml_dsa_65;SIG_slh_dsa_pure_sha2_128s'
cmake --build "$root/build" --target install --parallel 2
sha256sum "$root/oqs/lib/liboqs.so"
