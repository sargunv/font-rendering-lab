set -e
cd "$(dirname "$0")/.."
ndk=$HOME/Library/Android/sdk/ndk/29.0.14206865/toolchains/llvm/prebuilt/darwin-x86_64/bin
export PATH=$HOME/.cargo/bin:/opt/homebrew/bin:$ndk:$PATH RUSTC_WRAPPER='' CARGO_TARGET_DIR=$PWD/phone-target
export CC_aarch64_linux_android=$ndk/aarch64-linux-android28-clang CXX_aarch64_linux_android=$ndk/aarch64-linux-android28-clang++ AR_aarch64_linux_android=$ndk/llvm-ar CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER=$ndk/aarch64-linux-android28-clang
for v in "$@"; do
 (cd $v; cargo +1.101.0 build --config tools/bench/profile.toml --profile benchmark -p mln-rs-bench --bin mln-bench --target aarch64-linux-android)
 cp phone-target/aarch64-linux-android/benchmark/mln-bench $v-phone
done
