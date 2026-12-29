# Font paths on real maps

**Use a demand-sized, one-channel geometric signed distance field for ordinary outline text.** It gives the best balance here for road names, rotations, zooms, pitch, Japanese labels and halos. Compute distances from the outline once on the CPU and use the same texture for fill and halo. Keep supplied PBFs, bitmap strikes and COLR paint graphs on their own paths. This is a prototype recommendation for the next implementation. The experiments only vary monochrome outlines.

The smallest change worth considering is a demand-sized raster plus the existing CPU distance transform, a six-unit margin, and tighter smoothing for generated glyphs. That gets much of the improvement with cheaper cache misses. Geometric distances improve fine stems, rotation and halo edges further at essentially the same warm cost. No hybrid or orientation switch was worth its extra code, mixed atlas and variable per-frame cost here.

## Label timings and map timings

[Label GPU cost](../README.md#label-gpu-cost) measures warm draws for each specimen in microseconds on the Radeon 780M. The [label CSV](../../docs/data/labels.csv) uses frame numbers 1 through 20. The map times below and in [speed.csv](speed.csv) measure a separate workload that includes all map layers and CPU work. They cannot tell you how long a single label takes to draw.

## What wins where

| Use case | Choice | Evidence and cost |
|---|---|---|
| Rotating, pitched, zooming and curved text | CPU geometric SDF | Near the GPU-generated field's error, a single R8 sample per pass, no compute pipeline. Rotation motion error falls from 33.56 to 3.62. |
| Crisp, wide and blurred halos | Same geometric field | A six-unit margin fixed clipping in the four-pixel test. Distances stay dynamic for width and blur. The narrower smoothing also scales blur, so check other blur values before shipping. |
| Cold loads with many new characters | Ordinary demand CPU SDF, or tuned CPU SDF when margins matter | On the Moto, Tokyo loads in 2.06 s with compact CPU SDF, 2.11 s with tuned CPU SDF and 2.19 s with CPU geometry. The original takes 1.90 s. These totals include startup. |
| Small isolated text or oversized artwork | Direct Slug if still sharpness dominates | 11 px error was 4.69 vs 7.55 for CPU geometry. The 65 px advantage depends on the reference. Geometric SDF had lower motion error for tiny text. Real-map timing rules out enabling direct paths for all small labels. |
| Limits on atlas bytes | Supplied fields or compact demand CPU SDF | Direct vector storage was smallest among generated representations, but much slower on the phones. Four units of margin can clip wide halos. |
| Fully GPU-resident quality | GPU geometric SDF | Lowest error in eight of eleven scenes. The compute path needs storage textures, upload tracking and scheduling. Its warm cost and cold loads did not justify those additions in this prototype. |
| Cached coverage | Skip for scalable map labels | Interpolating the mask softened strokes under resampling. Both coverage experiments also generated a distance channel to support dynamic halos. An exactly pixel-aligned one-to-one bitmap is a different use case. |
| Orientation or scale routing | Skip | On Moto SF, Slug fill plus SDF halo cost 19.78 ms and orientation routing 16.74 ms, versus 7.12 ms for CPU geometry. At 4× desktop density, the scale switch actually fired and cost 1.34 ms versus 1.06 ms for CPU geometry. |

## Quality

Each number is the full-image sum of absolute 8-bit grayscale errors divided by the count of reference pixels more than two levels from the background. Lower is better. Motion uses the change in residual between successive frames, normalized over the union of active reference pixels. It includes changes in alignment and edge shape. It is a proxy for temporal consistency, not a perceptual score. Each scene has 20 frames at 768 × 368, with a direct Slug reference rendered at six times the linear resolution and box-filtered. This compares against the prototype's own high-resolution rendering. It does not establish style-spec correctness.

| Scene | Original | Direct Slug | CPU raster SDF | Tuned CPU raster SDF | CPU geometric | GPU geometric |
|---|---:|---:|---:|---:|---:|---:|
| Rotation | 27.64 | 6.88 | 10.14 | 7.91 | 3.01 | 2.93 |
| Pitch | 29.37 | 8.23 | 15.63 | 9.29 | 5.70 | 5.66 |
| Zoom | 28.19 | 4.20 | 6.47 | 4.34 | 2.63 | 2.59 |
| Curved street | 22.86 | 6.19 | 8.83 | 7.92 | 2.00 | 1.95 |
| Japanese | 42.04 | 9.67 | 12.67 | 9.13 | 3.13 | 3.10 |
| 1.5 px halo | 22.32 | 6.36 | 9.33 | 8.37 | 1.91 | 1.87 |
| 4 px halo | 20.85 | 3.20 | 8.64 | 4.07 | 0.92 | 0.89 |
| Blurred halo | 13.16 | 5.66 | 7.00 | 5.86 | 2.97 | 2.94 |
| Subpixel pan | 28.21 | 2.77 | 10.48 | 7.73 | 3.34 | 3.26 |
| 11 px | 27.36 | 4.68 | 16.95 | 13.34 | 7.55 | 7.32 |
| 65 px | 36.04 | 0.72 | 3.92 | 3.14 | 2.78 | 2.72 |

A second reference uses supersampled CPU coverage for the six fill-only cases without zoom. For rotation it yielded 26.21 original, 6.66 direct, 2.71 CPU geometric and 2.66 GPU geometric. It agrees on the small-text advantage for direct rendering. On the 65 px sample it puts all three improved paths around 5.29, and for a flat subpixel pan it favors geometric SDF. Do not overinterpret differences of a few tenths. Both references share shaping, layout and the prototype's contour preparation. The synthetic cases use Noto Sans and Noto Sans JP. They cannot cover all fonts, hinting, overlaps or extreme transforms.

## Warm map throughput

Mean milliseconds per frame. Values below 11.11 ms at 90 Hz or 8.33 ms at 120 Hz fit the mean render budget only. Each lap ends with a GPU drain. Input, OS composition, scanout, tail latency and prolonged thermal behavior were outside the test. Timing includes renderer CPU work, with workers and GPU overlapped. Each renderer advances the same camera path one step per frame. The full per-lap values, medians and repetitions are in the CSV.

| Hardware and scene | Original | Direct | CPU raster SDF | Tuned CPU raster SDF | CPU geometric | GPU geometric |
|---|---:|---:|---:|---:|---:|---:|
| 780M · SF | 0.88 | 1.51 | 0.91 | 0.81 | 0.80 | 0.83 |
| 780M · Tokyo | 2.09 | 4.23 | 2.15 | 2.00 | 2.02 | 2.04 |
| Moto G Play · SF | 6.93 | 31.45 | 6.93 | 7.10 | 7.12 | 8.08 |
| Moto G Play · Tokyo | 24.55 | 74.52 | 24.58 | 24.77 | 24.68 | 25.75 |
| Samsung A07 · SF | 7.30 | 12.61 | 7.24 | 6.71 | 6.30 | 7.00 |
| Samsung A07 · Tokyo | 14.59 | 28.26 | 14.47 | 16.63 | 17.21 | 14.23 |
| Huawei 2× · SF | 2.74 | 7.97 | 2.46 | 2.60 | 2.54 | 2.93 |
| Huawei 2× · Tokyo | 8.12 | 18.04 | 7.97 | 8.21 | 8.15 | 8.11 |
| Huawei 3.5× · SF | 5.71 | 15.70 | 5.13 | 5.71 | 5.94 | 5.77 |
| Huawei 3.5× · Tokyo | 9.86 | 30.99 | 10.18 | 10.27 | 10.33 | 10.70 |

All paths use native wgpu over Vulkan, including on physical Android phones. Linux ran on a Radeon 780M at 2048 × 1536 with two opposite orders, each warming up and then timing three laps of 120 frames. The 4× SF test used 1440 × 3200. Phone runs warm up once and measure two laps of 60 frames per process. Reported means pool all laps, including outliers. Device runs use multiple batches and different replication counts. On the Samsung, one 32.28 ms lap pulled CPU geometric Tokyo up to 17.21 ms. Its median was 15.01 ms and an interleaved follow-up averaged 14.74 ms against the original's 14.74 ms. Small differences among cached paths are within observed variation.

The Moto G Play 2024 (Adreno 610) and Samsung SM-A075M (Mali-G57 MC2) ran at 720 × 1600, matching the pixel count of their 90 Hz displays. Huawei HBN-LX9 (Maleoon 910) ran the same workload and a second one at 1260 × 2800, close to its 1260 × 2844 panel at 120 Hz. At 3.5× the CPU field sustains about 168 fps in SF and 97 in Tokyo. The Tokyo map already misses 120 Hz with the original. The previous surface, browser and native backend experiments measure different conditions and only the original and direct implementations.

OpenFreeMap Liberty uses local snapshot 2026-11-17c. SF pans downtown at z16 with Noto Sans Regular in all three stacks. Tokyo pans at z14 with Japanese outlines and Latin PBF glyphs. The stock SF control uses PBFs and produced byte-identical PNGs in both recommended modes and the original. The 60° tilted rotation had incomplete frames on phones, so use it only as context. All other timed runs reported zero incomplete frames. The scoped and global AA variants matched across all 440 outline-only frame pairs. All 24 SF renders reproduced with the final binary.

## Cache and complexity

The Moto Tokyo run generated 1,142 glyphs across density buckets for CPU geometry, 3.18 MB of R8 glyph data against 2.45 MB for the compact field. The GPU prototype generated 20.42 MB and loaded in 3.29 s. It keeps the vector program, staging space and two channels in an RGBA atlas, so this measures the current implementation. It is not a lower bound on GPU memory. The direct path generated 1.53 MB. Counts are cumulative bitmap payloads, excluding page slack, driver allocations and duplicate copies. The original lacks this instrumentation. Cold map time spans device creation, shader setup, fixture loading, layout, glyphs and the first settled map. The front-end counter excludes the later alpha distance transform and GPU work, so it cannot compare total cache-generation cost across methods.

The ordinary CPU path still packs curves before rasterizing, and the geometric path flattens quadratics and uses coverage for the sign. A shipping version should avoid packing unused vector programs, bound scratch space, resolve overlapping contours, test cache eviction and preserve blur semantics. The experiment reuses existing demand buckets at 24, 48, 96 and 192 pixels per em. No new production API, permanent benchmark, shader backend or automatic routing policy was added. GPU jobs, marker words and environment switches are isolated research code. SVG and new COLR policies were outside this comparison.
