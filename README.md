# Font rendering lab

[Open the comparison](https://sargunv.github.io/font-rendering-lab/) · [Curved street](https://sargunv.github.io/font-rendering-lab/#scene=curve&a=base&b=local&frame=9) · [Color shields](https://sargunv.github.io/font-rendering-lab/#scene=shield&halo=1) · [Results](native/measured/README.md)

Compare native [mln-rs](https://github.com/maplibre/mln-rs) label rendering across 11 motion, size and halo tests, four real maps and three color-font scenes. The starting comparison is a 24 px per em signed distance field (SDF) against a demand-scaled field computed directly from glyph geometry.

Select two renderers. Scrub the frame slider, play a sequence with Space, or step through it with the arrow keys. Split overlays the same crop with a draggable divider. Difference shows the absolute RGB difference multiplied by four. Zoom and drag to inspect pixels. Copy link preserves the scene, frame, renderer choices and view settings.

## How it works

The static app loads the selected pair of lossless frame sheets on demand. It uses native captures so every browser compares the same frames. The original and experimental Rust and WGSL implementations are in [the native lab](native/README.md), as patches against two pinned upstream commits. The browser handles playback, magnification, pixel differences and a live color halo experiment. It does not run native GPU benchmarks or infer device performance from JavaScript frame rates.

- The quality table uses all 20 frames, regardless of the selected crop. Lower error means closer to the sixfold supersampled reference. Six scenes also have a separate CPU coverage reference.
- Performance measurements use independent offscreen runs with physical phones and a desktop GPU. They include CPU work and a GPU drain at the end of each lap. Read [the methodology and caveats](native/measured/README.md) before inferring display refresh rates.
- COLR scenes compare demand-scaled CPU composition with direct GPU paint programs. The emoji scene also includes an embedded bitmap from the corresponding bitmap font. A browser-side Euclidean distance transform of the final alpha mask illustrates a separate outer halo. It has no native timing or quality score. The color renders come from the same two revisions but were captured separately from the monochrome experiment.

## Reproduce

GitHub Pages serves the `docs` directory on `main`. No site compilation, backend or external runtime requests are needed. Any static host supporting ES modules works. Relative URLs and fragment navigation support project subdirectories.

Run the [native instructions](native/README.md) in `native` first. Then, from that directory and the same Python environment, run the following commands. The color script downloads two checksum-pinned SIL OFL Noto Emoji fonts from the v2.051 release. The packer builds the frame sheets, deduplicates identical images and writes the manifest and tables. For the full recorded phone matrix copy the supplied measurement logs before computing the summary.

```sh
python lab/color.py
cp measured/*.log results/
python lab/compute.py
python lab/pack.py
```

Run the browser smoke tests from the repository root with Python Playwright and Chromium installed. They intercept local asset requests by default. Set `SITE_URL` to a deployed URL with a trailing slash to check the live site.

```sh
python tests/smoke.py
node --test tests/*.test.mjs
```

## Credits

- Native code, test fonts and render fixtures from [MapLibre](https://github.com/maplibre/mln-rs), under the [BSD 2-Clause license](LICENSE.md).
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). [OpenFreeMap](https://openfreemap.org/) Liberty with experimental font substitutions. [OpenMapTiles](https://openmaptiles.org/) and [OSM Liberty](https://github.com/maputnik/osm-liberty) design under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [map credits](docs/data/map-license.md).
- Rendered labels use Noto Sans, Noto Sans JP and [Noto Emoji](https://github.com/googlefonts/noto-emoji/tree/v2.051/fonts). The interface uses [Public Sans](https://github.com/uswds/public-sans) under the [SIL Open Font License](docs/type/OFL.txt).
