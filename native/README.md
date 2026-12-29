# Font rendering experiment

This lab builds two isolated benchmark binaries from exact commits. The engine patches and wgpu shaders are research code for native hosts. They replace the benchmark entry point and use process-wide mode selection, packed atlas metadata, shader rewriting and timing hooks. Keep them separate from production builds. The experimental fields and coverage caches apply to monochrome local outlines. Supplied PBF, bitmap strike and COLR paint inputs keep their existing representations.

## Reproduce on Linux

Use the repository's pinned toolchain and benchmark fixtures. The host needs an accelerated Vulkan driver and the project's SPIR-V tools. Start with a fresh copy of this directory. The prepare script exports source into two new directories, checks and applies both patches and builds the generated shader packs. It leaves an existing checkout intact. The repository must have both pinned commits.

```sh
repo=/path/to/mln-rs
(cd "$repo" && mise install && mise run bench:fixtures)
bash prepare.sh "$repo"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy pillow
bash run.sh
```

Open the generated results/compare.html locally for full-frame quality sweeps and map crops. The results/maps directory holds full PNGs. The comparison uses only local data. Run from a fresh results directory when changing the renderer, since the image scripts reuse existing frames. On a headless machine with a stale compositor connection, unset DISPLAY and WAYLAND_DISPLAY before running.

The measured directory preserves the recorded run summaries, per-lap data and error tables. To audit timing coverage without rebuilding, copy measured to an empty results directory and run `python lab/checkruns.py` and `python lab/compute.py`. The coverage check expects the supplied Android matrix. For a new desktop-only run use run.sh. To include phone data in a local report, copy only the phone logs into results, then rerun compute.py and report.py with the generated images present.

## Label GPU cost

After running the steps above, run `python lab/color.py` and `python lab/labels.py`. The latter needs Vulkan timestamp and pipeline statistics queries. Each timed configuration first renders the normal 20-frame sequence again and checks every PNG against the viewer inputs. The benchmark then uses the same native camera, style and 2× density, with one label in the scene. Both binaries include the same [instrumentation](label.patch). Only the specimen benchmark enables it.

For each renderer and scene the GPU warms up for 450 ms. At each camera position we settle placement and prime both batch sizes. We repeat each symbol draw 16 or 144 times, including native halo draws where present. Background and other commands are unchanged. We time render passes with GPU timestamps and alternate the batch order across five pairs. Each pair gives an incremental time per label of `(long_ns - short_ns) / 128 / 1000` microseconds. Both vertex and fragment counts must increase. The viewer reports the median of five estimates and the median across the 20 frame medians.

The [raw measurements](measured/labels.jsonl.gz) contain one JSON record per scene and method. Each frame holds five arrays of short and long durations in nanoseconds, extra fragment invocations and extra vertex invocations. The [packer](lab/label_data.py) checks coverage and computes the viewer data and CSV. To use the recorded run during packing, copy the archive to results instead of running the label benchmark.

Repeated draws reuse cached data and touch the same pixels. GPU clocks can change with load, including as the camera moves through the sequence. For example, the large text test moves by less than one pixel but its frame times can vary substantially. Do not attribute those changes to subpixel position alone. Timings exclude shaping, cache construction, CPU rasterization, uploads and the optional browser halo. They estimate throughput for warm draws. Multiplying these values by the number of labels on a map would ignore batching, cache behavior, overlap and other map work.

## Mode names

Run the original binary for base and the prototype binary for other modes. For example, `SCENE=pan STEPS=120 LAPS=3 MLN_RENDER_BACKEND=webgpu PATH_MODE=local ./src-bin` measures SF. Setting SAVE to a directory writes one PNG per step instead of timing. DESKTOP=1 sets the logical viewport to 1024 × 768. The default is 360 × 800 at DPR=2.

| Names | Implementation |
|---|---|
| base, slug | Original fixed SDF at 82b6f68b2 and direct outline shader at f0086d721 |
| cpu, cpuwide, cpu2, double | Raster plus distance transform at demand density with four units of margin, eight units, eight and a 48 px floor, or eight and doubled density capped at 192 px |
| lite, local | Six units of margin and 0.76× smoothing restricted to local text. Raster plus EDT for lite, distance to flattened contours with a coverage-derived sign for local |
| mask, sdf, gmask, gpu, crisp | RGBA cache with CPU coverage, CPU SDF, GPU coverage, GPU geometric SDF or GPU geometric SDF with 0.76× smoothing. All cache a distance channel for halos |
| hybrid, auto, route, large | Analytic fill with cached halo everywhere, on map-rotated or pitched or line-following or large labels, both passes analytic under those conditions, or only large analytic fills |
| select | Direct for demand buckets at least 4× and cpu2 otherwise |
| sharp, lean, edge, thin, geom, near | Smoothing controls that also affect PBFs. Respectively cpu2 with 0.76× fill, six-unit 0.76× fill, six-unit 0.76× both, 0.62× both, geometric 0.76× both, and an EDT with a two-texel geometric correction |
| ref, check | Quality references at six times linear resolution using direct Slug and CPU coverage |

The CPU paths share the direct prototype's contour preprocessing. Geometric distance uses chords and coverage sign rather than exact quadratic root solving. Cached coverage is sampled with bilinear filtering. The GPU cache batches tagged atlas writes and computes distances on the GPU before their first draw. The RGBA experiments retain metadata and, where needed, packed contours. The scripts are specific to these source revisions and trusted benchmark inputs. They do not handle arbitrary font sizes or untrusted texture contents.

## Android hardware

The macOS helper builds AArch64 binaries with Android NDK 29 and the same benchmark profile. Use an Apple Silicon host with the Rust target installed and the fixture snapshot in the standard user cache. The device script limits execution to the three physical models in the measurement and skips emulators. MODEL further restricts it to one of their alphanumeric names. The helper owns its temporary directory under /data/local/tmp/mln-paths-2377.

```sh
bash lab/android.sh base src
bash lab/devices.sh prepare
export SCENES="pan tokyo" STEPS=60 LAPS=2
bash lab/devices.sh sweep base slug cpu mask gmask gpu hybrid auto route large select lite local crisp
MODEL=HBNLX9 DPR=3.5 SUFFIX=Hi bash lab/devices.sh density base slug cpu local crisp
bash lab/devices.sh remove
```

Keep the files with RESULT lines when moving Android logs into results. A single process warms one camera lap and measures the following laps. Lowercase 4x is a separate desktop high-density pan. Cold timing includes device and pipeline initialization. Counters record generated payload, not resident atlas size. The two raster SDF modes perform their final EDT outside the front-end timer. Use the per-lap and cold-map measurements for cross-method comparisons.
