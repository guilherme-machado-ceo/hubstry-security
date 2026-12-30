#!/usr/bin/env bash
# Run only on a trusted checkout, on a disposable Linux runner.
set -euo pipefail
[[ $EUID == 0 ]] || { echo "requires sudo for network namespaces" >&2; exit 1; }
a="tls-i-$$"
b="tls-r-$$"
out="$PWD/results"
if [[ ! -d $out ]]; then
  install -d -o "${SUDO_UID:-0}" -g "${SUDO_GID:-0}" "$out"
fi
ip netns add "$a"
trap 'ip netns del "$a"' EXIT
ip netns add "$b"
trap 'ip netns del "$b"; ip netns del "$a"' EXIT
ip -n "$a" link add name wireI type veth peer name wireR
ip -n "$a" link set wireR netns "$b"
ip -n "$a" addr add 192.0.2.1/30 dev wireI
ip -n "$b" addr add 192.0.2.2/30 dev wireR
for ns in "$a" "$b"; do
  dev=wireI; if [[ $ns == "$b" ]]; then dev=wireR; fi
  ip -n "$ns" link set "$dev" mtu 1500 up
  # Probe the kernel on the disposable veth only. No fallback to loopback.
  ip netns exec "$ns" tc qdisc add dev "$dev" root netem delay 25ms loss 0%
  ip netns exec "$ns" ethtool -K "$dev" tso off gso off gro off
  features=$(ip netns exec "$ns" ethtool -k "$dev")
  for feature in tcp-segmentation-offload generic-segmentation-offload generic-receive-offload; do
    grep "^$feature: off" <<<"$features"
  done
  ip -n "$ns" -o link show dev "$dev" | grep 'mtu 1500 '
done
export BUILD_ROOT="$PWD/.tls-build"
export OQS_INSTALL_PATH="$BUILD_ROOT/oqs"
export LD_LIBRARY_PATH="$OQS_INSTALL_PATH/lib"
for loss in 0 1 5; do
  ip netns exec "$a" tc qdisc replace dev wireI root netem delay 25ms loss "$loss%"
  ip netns exec "$b" tc qdisc replace dev wireR root netem delay 25ms loss "$loss%"
  ip netns exec "$a" tc qdisc show dev wireI
  ip netns exec "$b" tc qdisc show dev wireR
  .venv/bin/python -m bench.tls_compare.measure "$out/netem-$loss.json" \
    --netns "$a" "$b" --loss "$loss" --repeats "${1:-10}"
  ip netns exec "$a" tc -s qdisc show dev wireI
  ip netns exec "$b" tc -s qdisc show dev wireR
done
chown -R "${SUDO_UID:-0}:${SUDO_GID:-0}" "$out"
