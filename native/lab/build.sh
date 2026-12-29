set -e
root=$(cd "$(dirname "$0")/.."; pwd)
export RUSTC_WRAPPER="" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$root/target}"
for v in "$@"; do
 cd "$root/$v"
 cargo build --config tools/bench/profile.toml --profile benchmark -p mln-rs-bench --bin mln-bench -j 9
 cp "$CARGO_TARGET_DIR/benchmark/mln-bench" "$root/$v-bin"
done
