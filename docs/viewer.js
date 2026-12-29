import { silhouette, tintHalo } from './halo.js';
import { scenes } from './catalog.js';

const $ = (id) => document.getElementById(id);
const canvas = $('screen'),
  ctx = canvas.getContext('2d', { alpha: false });
const buffer = () => document.createElement('canvas');
const picture = [buffer(), buffer()],
  haloBuffer = buffer(),
  diff = buffer();
let images = [],
  generation = 0,
  meta,
  state,
  scale = 1,
  dirty = true;
const mobile = matchMedia('(max-width:620px)');
const cache = new Map();
async function sheet(file) {
  if (cache.has(file)) return cache.get(file);
  const image = new Image();
  image.src = 'assets/' + file;
  await image.decode();
  cache.set(file, image);
  // Full-size sheets decode to about 22 MB each.
  while (cache.size > 3) cache.delete(cache.keys().next().value);
  return image;
}
export async function load(data, s) {
  state = s;
  meta = scenes[s.scene];
  const id = ++generation,
    files = data.scenes[s.scene];
  $('status').textContent = 'Loading frames…';
  $('status').hidden = false;
  images = [];
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  $('stage').classList.toggle('map', s.scene.startsWith('map-'));
  try {
    const next = await Promise.all([sheet(files[s.a]), sheet(files[s.b])]);
    if (id !== generation) return;
    images = next;
    $('status').hidden = true;
    invalidate();
  } catch (e) {
    if (id !== generation) return;
    $('status').hidden = false;
    $('status').textContent = 'Image unavailable. Reload to retry.';
    console.error(e);
  }
}
const fields = new Map();
function prepare() {
  const isMap = state.scene.startsWith('map-');
  const w = isMap ? 720 : 768,
    h = isMap ? 1600 : 368;
  for (let i = 0; i < 2; i++) {
    const frame = picture[i];
    if (frame.width !== w || frame.height !== h) {
      frame.width = w;
      frame.height = h;
    }
    const c = frame.getContext('2d', { willReadFrequently: true });
    c.clearRect(0, 0, w, h);
    const img = images[i],
      f = isMap ? 0 : state.frame;
    c.drawImage(img, (f % 4) * w, Math.floor(f / 4) * h, w, h, 0, 0, w, h);
    if (state.color && state.halo) {
      const key = img.src + '#' + f;
      if (!fields.has(key)) {
        if (fields.size >= 8) fields.delete(fields.keys().next().value);
        fields.set(key, silhouette(c.getImageData(0, 0, w, h).data, w, h));
      }
      if (haloBuffer.width !== w) {
        haloBuffer.width = w;
        haloBuffer.height = h;
      }
      const hc = haloBuffer.getContext('2d'),
        tint = hc.createImageData(w, h);
      tintHalo(fields.get(key), state.width, state.ink, tint);
      hc.putImageData(tint, 0, 0);
      c.globalCompositeOperation = 'destination-over';
      c.drawImage(haloBuffer, 0, 0);
      c.globalCompositeOperation = 'source-over';
    }
    if (state.color) {
      c.globalCompositeOperation = 'destination-over';
      c.fillStyle = '#8393aa';
      c.fillRect(0, 0, w, h);
      c.globalCompositeOperation = 'source-over';
    }
  }
  if (state.view === 'diff') {
    if (diff.width !== w || diff.height !== h) {
      diff.width = w;
      diff.height = h;
    }
    const [a, b] = picture.map((p) => p.getContext('2d').getImageData(0, 0, w, h));
    for (let i = 0; i < a.data.length; i += 4) {
      for (let j = 0; j < 3; j++) a.data[i + j] = 4 * Math.abs(a.data[i + j] - b.data[i + j]);
    }
    diff.getContext('2d').putImageData(a, 0, 0);
  }
  dirty = false;
}
export function invalidate() {
  dirty = true;
  draw();
}
export function draw() {
  if (!images.length) return;
  if (dirty) prepare();
  const ratio = window.devicePixelRatio || 1;
  const W = Math.round(canvas.clientWidth * ratio),
    H = Math.round(canvas.clientHeight * ratio);
  if (canvas.width !== W || canvas.height !== H) {
    canvas.width = W;
    canvas.height = H;
  }
  const pair = state.view === 'pair',
    stack = pair && mobile.matches;
  const w = pair && !stack ? W / 2 : W,
    h = stack ? H / 2 : H;
  const isMap = state.scene.startsWith('map-');
  const sw = picture[0].width,
    sh = picture[0].height;
  // Keep a fixed crop through a sweep, including the most tilted frame.
  const extent = {
    curve: 190,
    pan: 86,
    pitch: 196,
    zoom: 206,
    tiny: 72,
    large: 155,
    paint: 368,
    shield: 314,
    emoji: 336,
    cjk: 300,
    rotate: 308,
    halo: 316,
    wide: 266,
    blur: 266,
  };
  const auto = isMap ? w / meta[4] : Math.min(w / meta[4], h / extent[state.scene]);
  const cx = meta[5] ?? sw / 2,
    cy = meta[6] ?? sh / 2;
  scale = state.zoom === 0 ? auto : state.zoom;
  const center = (at, dim, viewport) =>
    dim * scale <= viewport
      ? dim / 2
      : Math.min(dim - viewport / scale / 2, Math.max(viewport / scale / 2, at));
  const x = center(cx + state.dx, sw, w),
    y = center(cy + state.dy, sh, h);
  state.dx = x - cx;
  state.dy = y - cy;
  const left = Math.round(w / 2 - x * scale),
    top = Math.round(h / 2 - y * scale);
  ctx.imageSmoothingEnabled = scale < 1 || (state.zoom === 0 && scale < 2);
  ctx.imageSmoothingQuality = 'high';
  function paint(image, ox, oy, clip) {
    ctx.save();
    ctx.translate(ox, oy);
    ctx.beginPath();
    ctx.rect(0, 0, clip, h);
    ctx.clip();
    ctx.fillStyle =
      state.view === 'diff'
        ? 'black'
        : isMap
          ? '#e3e8ee'
          : state.color
            ? '#8393aa'
            : ['curve', 'blur', 'halo', 'wide'].includes(state.scene)
              ? '#888'
              : 'white';
    ctx.fillRect(0, 0, w, h);
    ctx.drawImage(image, left, top, Math.round(sw * scale), Math.round(sh * scale));
    ctx.restore();
  }
  if (pair) {
    paint(picture[0], 0, 0, w);
    paint(picture[1], stack ? 0 : w, stack ? h : 0, w);
  } else if (state.view === 'wipe') {
    paint(picture[1], 0, 0, w);
    paint(picture[0], 0, 0, (w * state.split) / 100);
  } else paint(diff, 0, 0, w);
  $('reset').textContent = state.zoom === 0 ? 'Fit' : state.zoom + '×';
  $('reset').title = 'Reset view · ' + scale.toFixed(2) + ' display pixels per source pixel';
  $('plus').disabled = scale >= 16;
  $('minus').disabled = scale <= 0.25;
}
export function zoom(step) {
  if (!state) return;
  const sizes = [0.25, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 12, 16];
  if (!step) state.zoom = state.dx = state.dy = 0;
  else
    state.zoom =
      step > 0
        ? (sizes.find((k) => k > scale + 0.001) ?? 16)
        : (sizes.reverse().find((k) => k < scale - 0.001) ?? 0.25);
  draw();
}
let drag;
canvas.onpointerdown = (e) => {
  if (!images.length) return;
  canvas.setPointerCapture(e.pointerId);
  drag = [e.clientX, e.clientY, state.dx, state.dy];
};
canvas.onpointermove = (e) => {
  if (!drag || !canvas.hasPointerCapture(e.pointerId)) return;
  const k = (window.devicePixelRatio || 1) / scale;
  state.dx = drag[2] + (drag[0] - e.clientX) * k;
  state.dy = drag[3] + (drag[1] - e.clientY) * k;
  draw();
};
canvas.onlostpointercapture = () => {
  drag = null;
  canvas.dispatchEvent(new Event('change'));
};
canvas.ondblclick = () => {
  $('reset').click();
};
new ResizeObserver(draw).observe(canvas);
