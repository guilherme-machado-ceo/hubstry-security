#!/bin/bash
# Build pinned liboqs without libcrypto and run the interop runner.
# Uses the image OpenSSL package. Does not compile another OpenSSL.
set -euo pipefail
umask 077

src="${SRC_DIR:-/src}"
# Results stay in a directory of the container. Only a clean run copies them
# to the mounted directory that the workflow uploads.
out=/tmp/interop-staging
publish="${PUBLISH_DIR:-/out}"
prefix=/opt/liboqs
commit=5a1a854b0dc9f2141bdc771c555ee60c37950183
minimal='KEM_ml_kem_768;SIG_ml_dsa_65;SIG_slh_dsa_pure_sha2_128s'

mkdir -p "$out" /tmp/interop-home
export HOME=/tmp/interop-home

if [[ -f /host-ca/ca-certificates.crt ]]; then
  cp /host-ca/ca-certificates.crt /etc/pki/tls/certs/ca-bundle.crt
fi

# The digest pins the image, not what dnf installs next. Record both states.
rpm_state() {
  local name
  for name in openssl openssl-libs; do
    rpm -q "$name" || true
  done
}
rpm_state | tee "$out/openssl-rpm-image.txt"

dnf install -y \
  openssl gcc gcc-c++ make cmake git \
  python3 python3-pip python3-devel binutils

test -x /usr/bin/openssl
test "$(command -v openssl)" = /usr/bin/openssl
test "$(readlink -f /usr/bin/openssl)" = /usr/bin/openssl

cat /etc/redhat-release | tee "$out/redhat-release.txt"
rpm -q openssl | tee "$out/openssl-rpm.txt"
rpm_state | tee "$out/openssl-rpm-installed.txt"
openssl version -a > "$out/openssl-version.txt"
openssl list -providers > "$out/openssl-providers.txt"
openssl list -public-key-algorithms > "$out/openssl-public-key-algorithms.txt"
openssl list -kem-algorithms -verbose > "$out/openssl-kem-algorithms.txt"
openssl list -signature-algorithms -verbose > "$out/openssl-signature-algorithms.txt"

if openssl list -providers | grep -q oqsprovider; then
  echo "oqsprovider is active; this run must use the system default provider" >&2
  exit 1
fi

src_oqs=/tmp/liboqs-src
if [[ -f "$prefix/lib/liboqs.so" && -f "$prefix/BUILD_COMMIT" && "$(cat "$prefix/BUILD_COMMIT")" == "$commit" ]]; then
  echo "reusing liboqs install at $prefix"
  cat "$prefix/BUILD_COMMIT" | tee "$out/liboqs-commit.txt"
  cp "$prefix/CMAKE_ARGS.txt" "$out/liboqs-cmake.txt"
else
  git clone --depth 1 --branch 0.16.0 https://github.com/open-quantum-safe/liboqs.git "$src_oqs"
  got=$(git -C "$src_oqs" rev-parse HEAD)
  echo "$got" | tee "$out/liboqs-commit.txt"
  test "$got" = "$commit"

  cmake_args=(
    -S "$src_oqs" -B "$src_oqs/build"
    -DCMAKE_BUILD_TYPE=Release
    -DBUILD_SHARED_LIBS=ON
    -DOQS_BUILD_ONLY_LIB=ON
    -DOQS_USE_OPENSSL=OFF
    -DCMAKE_INSTALL_PREFIX="$prefix"
    -DCMAKE_INSTALL_LIBDIR=lib
    "-DOQS_MINIMAL_BUILD=${minimal}"
  )
  printf '%q ' cmake "${cmake_args[@]}" > "$out/liboqs-cmake.txt"
  echo >> "$out/liboqs-cmake.txt"
  cmake "${cmake_args[@]}"
  cmake --build "$src_oqs/build" --target install --parallel 2
  echo "$commit" > "$prefix/BUILD_COMMIT"
  cp "$out/liboqs-cmake.txt" "$prefix/CMAKE_ARGS.txt"
fi

test -f "$prefix/lib/liboqs.so"
readelf -d "$prefix/lib/liboqs.so" > "$out/liboqs-needed.txt"
if grep -E 'NEEDED.*libcrypto' "$out/liboqs-needed.txt"; then
  echo "liboqs.so depends on libcrypto" >&2
  exit 1
fi

if python3 -m venv /opt/interop-venv; then
  /opt/interop-venv/bin/pip install --disable-pip-version-check "liboqs-python==0.16.0.2"
  export PATH="/opt/interop-venv/bin:${PATH}"
else
  python3 -m pip install --disable-pip-version-check --target /opt/interop-py "liboqs-python==0.16.0.2"
  export PYTHONPATH="/opt/interop-py${PYTHONPATH:+:$PYTHONPATH}"
fi

export OQS_INSTALL_PATH="$prefix"
export LD_LIBRARY_PATH="$prefix/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
if [[ ! -f "$src_oqs/docs/algorithms/kem/ml_kem.yml" ]]; then
  rm -rf "$src_oqs"
  git clone --depth 1 --branch 0.16.0 https://github.com/open-quantum-safe/liboqs.git "$src_oqs"
  test "$(git -C "$src_oqs" rev-parse HEAD)" = "$commit"
fi
export LIBOQS_SRC="$src_oqs"
test -f "$prefix/lib/liboqs.so"

export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY'
import os
import pathlib
import py_compile

root = pathlib.Path(os.environ.get("SRC_DIR", "/src")) / "tests_interop"
out = pathlib.Path("/tmp/interop-pyc")
out.mkdir(exist_ok=True)
for path in sorted(root.glob("*.py")):
    py_compile.compile(path, cfile=out / f"{path.name}c", doraise=True)
PY
(cd "$src/tests_interop" && python3 -m unittest -v test_guards)
OUT_DIR="$out" python3 "$src/tests_interop/run_interop.py"

# Reached only when every case, the allow-list and the secret scan passed.
cp -r "$out/." "$publish/"
chmod -R a+rX "$publish"
