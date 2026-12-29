set -e
cd "$(dirname "$0")/.."
mkdir -p results
a=$HOME/Library/Android/sdk/platform-tools/adb
f=$(echo ~/Library/Caches/mln-rs/bench-fixtures/c54*)
dest=/data/local/tmp/mln-paths-2377
for id in $($a devices | awk '/device$/{print $1}' | grep -v emulator); do
 model=$($a -s "$id" shell getprop ro.product.model|tr -dc '[:alnum:]')
 if [ -n "${MODEL:-}" ] && [ "$model" != "$MODEL" ]; then continue; fi
 case $model in SMA075M|HBNLX9|motogplay2024) ;; *) echo skipping "$model"; continue;; esac
 echo "$model"
 (
  set -e
  dev(){ "$a" -s "$id" "$@"; }
  if [ "$1" = "prepare" ]; then
   dev shell "mkdir -p $dest/$(basename $f)/tiles"
   dev push -q "$f/fonts" "$f/glyphs" "$f/sprites" "$f/styles" "$dest/$(basename $f)/"
   dev push -q "$f/tiles/street.pmtiles" "$f/tiles/cjk.pmtiles" "$dest/$(basename $f)/tiles/"
   echo ready
  elif [ "$1" = "remove" ]; then
   dev shell "rm -rf $dest"
  else
   dev push -q base-phone src-phone "$dest/"
   dev shell "cd $dest && chmod +x *-phone"
   shift
   for scene in $SCENES; do
    for v in "$@"; do
     bin=src; if [ "$v" = base ];then bin=base;fi
     echo "$scene $v"
     dev shell "cd $dest && DPR=${DPR:-2} MLN_RENDER_BACKEND=webgpu MLN_BENCH_FIXTURES=$dest STEPS=$STEPS LAPS=$LAPS PATH_MODE=$v SCENE=$scene ./$bin-phone"
    done
   done
  fi
 ) >"results/$model${SUFFIX:-}-$1.log" 2>&1 &
done
wait
