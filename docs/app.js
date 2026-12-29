import { scenes, methods, devices, groups, paths } from './catalog.js';
import { load, draw, invalidate, zoom } from './viewer.js';
import { details } from './metrics.js';

const $ = (id) => document.getElementById(id);
const icon = (name) =>
  '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="' + paths[name] + '"/></svg>';
for (const el of document.querySelectorAll('[data-icon]'))
  el.insertAdjacentHTML('afterbegin', icon(el.dataset.icon));
$('about').onclick = () => $('dialog').showModal();
$('close').onclick = () => $('dialog').close();
$('dialog').onclick = (e) => {
  if (e.target === $('dialog') && !e.target.closest('p,h2,h3')) {
    const r = e.target.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
      e.target.close();
  }
};

let data, s, timer, copyTimer;
const has = (obj, key) => Object.hasOwn(obj, key);
function read() {
  const q = new URLSearchParams(location.hash.slice(1));
  const val = (k, options, fallback) => (options.includes(q.get(k)) ? q.get(k) : fallback);
  const num = (k, min, max, fallback) =>
    q.has(k) && Number.isFinite(+q.get(k)) ? Math.max(min, Math.min(max, +q.get(k))) : fallback;
  const scene = val('scene', Object.keys(scenes), 'curve');
  const color = groups['Color fonts'].includes(scene),
    map = scene.startsWith('map-');
  const keys = Object.keys(data.scenes[scene]);
  s = {
    scene,
    color,
    a: val('a', keys, color ? 'raster' : 'base'),
    b: val('b', keys, color ? 'direct' : 'local'),
    frame: Math.round(num('frame', 0, 19, scenes[scene][3])),
    view: val('view', ['pair', 'wipe', 'diff'], 'pair'),
    split: num('split', 0, 100, 50),
    zoom: num('zoom', 0, 16, 0),
    dx: num('dx', -500, 500, 0),
    dy: num('dy', -1600, 1600, 0),
    halo: q.get('halo') === '1',
    width: Math.round(num('width', 1, 16, 5)),
    ink: /^[0-9a-f]{6}$/i.test(q.get('ink')) ? '#' + q.get('ink') : '#ffffff',
    panel: val('panel', ['methods', 'quality', 'timing', 'label'], map ? 'timing' : 'quality'),
    device: val('device', Object.keys(devices), scene === 'map-stock' ? 'linux' : 'motogplay2024'),
    map: scene === 'map-pan' && q.get('map') === '4x' ? '4x' : scene.slice(4),
    measure: val(
      'measure',
      Array.from($('measure').options, (o) => o.value),
      'ms_per_frame',
    ),
  };
  if (!map && s.panel === 'timing') s.panel = 'label';
  if (s.zoom < 0.25) s.zoom = 0;
  show();
}
function save() {
  const q = new URLSearchParams({ scene: s.scene, a: s.a, b: s.b });
  if (!s.scene.startsWith('map-')) q.set('frame', s.frame);
  if (s.view !== 'pair') q.set('view', s.view);
  if (s.view === 'wipe') q.set('split', s.split);
  if (s.zoom) q.set('zoom', s.zoom);
  for (const k of ['dx', 'dy']) if (Math.abs(s[k]) > 0.1) q.set(k, s[k].toFixed(1));
  if (s.color && s.halo) {
    q.set('halo', '1');
    q.set('width', s.width);
    q.set('ink', s.ink.slice(1));
  }
  if (s.panel === 'timing') for (const k of ['panel', 'device', 'map', 'measure']) q.set(k, s[k]);
  else if (s.panel !== 'quality') q.set('panel', s.panel);
  history.replaceState(null, '', '#' + q);
}
function scenesNav() {
  for (const [group, keys] of Object.entries(groups)) {
    const section = document.createElement('optgroup');
    section.label = group;
    $('nav').insertAdjacentHTML('beforeend', '<h2>' + group + '</h2>');
    for (const key of keys) {
      const [name, , symbol] = scenes[key];
      section.append(new Option(name, key));
      const a = document.createElement('a');
      a.href = '#scene=' + key;
      a.dataset.scene = key;
      a.innerHTML = icon(symbol) + name;
      a.onclick = (e) => {
        if (!e.metaKey && !e.ctrlKey && !e.shiftKey) {
          e.preventDefault();
          choose(key);
        }
      };
      $('nav').append(a);
    }
    $('chooser').append(section);
  }
}
function choose(key) {
  if (s.scene === key) return;
  const q = new URLSearchParams({
    scene: key,
    view: s.view,
    device: key === 'map-stock' ? 'linux' : s.device,
  });
  if (s.panel === 'label' && !key.startsWith('map-')) q.set('panel', 'label');
  for (const k of ['a', 'b']) if (has(data.scenes[key], s[k])) q.set(k, s[k]);
  if (s.color && s.halo) {
    q.set('halo', '1');
    q.set('width', s.width);
    q.set('ink', s.ink.slice(1));
  }
  location.hash = q.toString();
}
function selectors() {
  for (const id of ['a', 'b']) {
    const el = $(id);
    el.replaceChildren();
    const extra = document.createElement('optgroup');
    extra.label = 'Additional experiments';
    let i = 0;
    for (const [k, [label]] of Object.entries(methods)) {
      if (!has(data.scenes[s.scene], k)) continue;
      const item = new Option(label, k);
      if (i++ < 8) el.append(item);
      else extra.append(item);
    }
    if (extra.children.length) el.append(extra);
    el.value = s[id];
    el.title = methods[s[id]][0];
  }
}
function show() {
  stop();
  const [name, desc] = scenes[s.scene];
  $('title').textContent = name;
  document.title = name + ' · Font rendering lab';
  $('subtitle').textContent = desc;
  $('chooser').value = s.scene;
  for (const a of $('nav').querySelectorAll('a')) {
    if (a.dataset.scene === s.scene) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  }
  selectors();
  $('colors').hidden = !s.color;
  $('halo').checked = s.halo;
  $('width').value = s.width;
  $('ink').value = s.ink;
  $('transport').hidden = s.scene.startsWith('map-');
  updateColor();
  updateView();
  details(data, s);
  load(data, s);
  position();
}
function updateView() {
  const map = s.scene.startsWith('map-');
  $('stage').className = s.view + (map ? ' map' : '');
  $('line').hidden = s.view === 'diff';
  $('split').hidden = s.view !== 'wipe';
  $('split').value = s.split;
  $('line').style.left = (s.view === 'wipe' ? s.split : 50) + '%';
  for (const button of document.querySelectorAll('[data-view]'))
    button.setAttribute('aria-pressed', s.view === button.dataset.view);
  const hint =
    s.view === 'diff'
      ? 'Absolute pixel difference ×4. Black pixels match. '
      : s.view === 'wipe'
        ? 'Slide the divider to compare A on the left with B on the right. '
        : '';
  const help = s.color
    ? 'Native color frames with an optional browser-generated halo from the composited alpha.'
    : map
      ? 'Drag to explore the same 720 × 1600 capture. Map © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · <a href="https://openfreemap.org/">OpenFreeMap</a> · <a href="https://openmaptiles.org/">OpenMapTiles</a>'
      : 'Matched native renders. Zoom to inspect pixels or press Space to play both sequences.';
  $('notes').innerHTML = hint + help;
}
function position() {
  $('frame').value = s.frame;
  const t = s.frame / 20;
  let value = s.frame + 1 + ' / 20';
  if (s.scene === 'zoom') value = 'z' + (14 + t * 2).toFixed(1);
  else if (s.scene === 'pitch') value = (20 + t * 40).toFixed(0) + '° pitch';
  else if (['tiny', 'large', 'pan'].includes(s.scene)) value = t.toFixed(2) + ' px';
  else value = +(t * (s.scene === 'curve' ? 32 : 90)).toFixed(1) + '°';
  $('position').textContent = value;
  $('frame').setAttribute('aria-valuetext', 'Frame ' + (s.frame + 1) + ' of 20, ' + value);
}
function setFrame(frame) {
  s.frame = frame;
  if (s.panel === 'label') details(data, s);
  position();
  invalidate();
}
function step(delta) {
  setFrame((s.frame + delta + 20) % 20);
}
function stop() {
  clearInterval(timer);
  timer = null;
  $('play').setAttribute('aria-label', 'Play');
  $('play').innerHTML = icon('play');
}
function play() {
  if ($('transport').hidden) return;
  if (timer) {
    stop();
    save();
    return;
  }
  $('play').setAttribute('aria-label', 'Pause');
  $('play').innerHTML = icon('pause');
  timer = setInterval(() => step(1), 175);
}
function updateColor() {
  $('width').disabled = $('ink').disabled = !s.halo;
  $('radius').textContent = s.width + ' px';
}
function events() {
  window.onhashchange = read;
  $('chooser').onchange = (e) => choose(e.target.value);
  for (const k of ['a', 'b'])
    $(k).onchange = () => {
      s[k] = $(k).value;
      show();
      save();
    };
  $('swap').onclick = () => {
    [s.a, s.b] = [s.b, s.a];
    show();
    save();
  };
  $('play').onclick = play;
  $('frame').oninput = (e) => {
    stop();
    setFrame(+e.target.value);
  };
  $('frame').onchange = save;
  $('prev').onclick = () => {
    stop();
    step(-1);
    save();
  };
  $('next').onclick = () => {
    stop();
    step(1);
    save();
  };
  $('split').oninput = (e) => {
    s.split = +e.target.value;
    $('line').style.left = s.split + '%';
    draw();
  };
  $('split').onchange = save;
  $('screen').onchange = save;
  for (const [id, dir] of [
    ['plus', 1],
    ['minus', -1],
    ['reset', 0],
  ])
    $(id).onclick = () => {
      zoom(dir);
      save();
    };
  for (const b of document.querySelectorAll('[data-view]'))
    b.onclick = () => {
      s.view = b.dataset.view;
      updateView();
      invalidate();
      save();
    };
  for (const b of document.querySelectorAll('[data-panel]'))
    b.onclick = () => {
      s.panel = b.dataset.panel;
      details(data, s);
      save();
    };
  for (const id of ['device', 'map', 'measure'])
    $(id).onchange = (e) => {
      s[id] = e.target.value;
      details(data, s);
      save();
    };
  for (const id of ['halo', 'width', 'ink']) {
    $(id).oninput = () => {
      s.halo = $('halo').checked;
      s.width = +$('width').value;
      s.ink = $('ink').value;
      updateColor();
      invalidate();
    };
    $(id).onchange = save;
  }
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) stop();
  });
  document.addEventListener('keydown', (e) => {
    if (
      e.metaKey ||
      e.ctrlKey ||
      e.altKey ||
      $('dialog').open ||
      e.target.matches('input,select,textarea')
    )
      return;
    if (e.code === 'Space' && !e.target.closest('a,button')) {
      e.preventDefault();
      play();
    }
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      if (!$('transport').hidden) {
        e.preventDefault();
        $(e.key === 'ArrowLeft' ? 'prev' : 'next').click();
      }
    }
    if (e.key === '+' || e.key === '-') $(e.key === '+' ? 'plus' : 'minus').click();
  });
  $('share').onclick = async () => {
    save();
    try {
      await navigator.clipboard.writeText(location.href);
      $('share').innerHTML = icon('link') + 'Copied';
      clearTimeout(copyTimer);
      copyTimer = setTimeout(
        () => ($('share').innerHTML = icon('link') + '<span>Copy link</span>'),
        1600,
      );
    } catch {
      window.prompt('Copy this link', location.href);
    }
  };
}
try {
  const response = await fetch('./data/index.json');
  if (!response.ok) throw new Error('Missing manifest');
  data = await response.json();
  scenesNav();
  events();
  read();
} catch (error) {
  $('status').hidden = true;
  $('error').hidden = false;
  $('error').textContent = 'Could not load the comparison. Check your connection and reload.';
  console.error(error);
}
