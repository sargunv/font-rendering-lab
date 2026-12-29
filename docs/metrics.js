import { methods, devices, scenes } from './catalog.js';
const $ = (id) => document.getElementById(id);
const badge = (m, i) =>
  '<span class="name"><b class="badge ' +
  (i ? 'b' : 'a') +
  '">' +
  (i ? 'B' : 'A') +
  '</b>' +
  methods[m][0] +
  '</span>';
function bar(value, limit, i, unit = '', budget = 0) {
  if (value == null || value === '') return '<div class="bar">Unavailable</div>';
  const line = budget ? '<em style="left:' + (100 * budget) / limit + '%"></em>' : '';
  return (
    '<div class="bar"><span><i class="' +
    (i ? 'right' : '') +
    '" style="width:' +
    (100 * value) / limit +
    '%"></i>' +
    line +
    '</span><b>' +
    Number(value).toFixed(unit === ' fps' ? 1 : 2) +
    unit +
    '</b></div>'
  );
}
function quality(data, s, keys) {
  const cols = ['mae', 'temporal_mae'];
  const rows = keys.map((m) =>
    m === 'ref'
      ? { mae: 0, temporal_mae: 0 }
      : data.quality.find((r) => r.scenario === s.scene && r.method === m),
  );
  if (!rows.every(Boolean)) return;
  const max = Math.max(...rows.flatMap((r) => cols.map((k) => Number(r[k]))), 0.01);
  const chart = keys
    .map((m, i) => badge(m, i) + cols.map((k) => bar(rows[i][k], max, i)).join(''))
    .join('');
  $('quality').innerHTML =
    '<div class="metrics"><strong>Renderer</strong><strong>Still error</strong><strong>Motion error</strong>' +
    chart +
    '</div><p class="note">Lower is closer to the 6× Slug reference. Both scores use the full 20-frame sequence, independent of the current crop and frame. <a href="#method" id="read">How is this measured?</a></p>';
  $('read').onclick = (e) => {
    e.preventDefault();
    $('about').click();
  };
  const alt = keys.map((m) =>
    data.crosscheck.find((r) => r.scenario === s.scene && r.method === m),
  );
  if (alt.every(Boolean))
    $('quality').insertAdjacentHTML(
      'beforeend',
      '<p class="note">Against 6× CPU coverage, still error is ' +
        (+alt[0].mae_vs_sixfold_cpu_coverage).toFixed(2) +
        ' for A and ' +
        (+alt[1].mae_vs_sixfold_cpu_coverage).toFixed(2) +
        ' for B.</p>',
    );
}
function labelCost(data, s, keys) {
  const rows = keys.map((m) => data.labels[s.scene]?.[m]);
  const costs = rows.map((r) => [r?.frames[s.frame], r?.median]);
  const max = Math.max(0.01, ...rows.flatMap((r) => r?.frames ?? []));
  const chart = keys
    .map((m, i) => badge(m, i) + costs[i].map((v) => bar(v, max, i, ' µs')).join(''))
    .join('');
  const scope = s.color
    ? 'The browser silhouette halo is excluded.'
    : 'Any native halo is included.';
  $('label').innerHTML =
    '<p class="scope">Estimated GPU time per full label · Radeon 780M · 2× density</p>' +
    '<div class="metrics"><strong>Renderer</strong><strong>Frame ' +
    (s.frame + 1) +
    '</strong><strong>20-frame median</strong>' +
    chart +
    '</div>' +
    '<p class="note">Warm, repeated draws of this label at the captured size. ' +
    scope +
    ' CPU work, glyph preparation and viewer zoom are excluded. GPU clocks can shift timings even when the label barely moves. Use the median for comparisons.' +
    (rows.some((r) => !r) ? ' Supersampled references are untimed.' : '') +
    '</p>';
}
function timing(data, s, keys) {
  const scene = s.scene.slice(4);
  const supported = Object.keys(devices).filter((d) =>
    data.speed.some((r) => r.scene === scene && r.device === d),
  );
  if (!supported.includes(s.device)) s.device = supported[0];
  $('device').replaceChildren(...supported.map((d) => new Option(devices[d][0], d)));
  $('device').value = s.device;
  const [device, refresh, res] = devices[s.device];
  const metric = s.measure;
  const available = data.speed.filter((r) => r.device === s.device);
  const density = scene === 'pan' && available.some((r) => r.scene === '4x');
  $('viewport').hidden = !density;
  if (!density || s.map !== '4x') s.map = scene;
  $('map').value = s.map;
  $('scope').textContent = scenes[s.scene][0] + ' · Whole map, including all layers and labels';
  $('measure').value = metric;
  const rows = keys.map((m) => available.find((r) => r.scene === s.map && r.path === m));
  const unit = { fps: ' fps', ms_per_frame: ' ms', cold_map_ms: ' ms', glyph_bytes: ' MB' }[metric];
  const values = rows.map((r) =>
    r?.[metric] ? +r[metric] / (metric === 'glyph_bytes' ? 1e6 : 1) : null,
  );
  const budget = refresh && metric === 'ms_per_frame' ? 1000 / refresh : 0;
  const max = Math.max(0.01, ...values, budget) * 1.04;
  const bars = keys.map((m, i) => badge(m, i) + bar(values[i], max, i, unit, budget)).join('');
  let text = device + ' · ' + (s.map === '4x' ? '1440 × 3200' : res) + '. ';
  if (budget) text += 'Dashed line at ' + budget.toFixed(2) + ' ms for ' + refresh + ' Hz. ';
  text += {
    ms_per_frame: 'Mean time per frame after warmup, including CPU and GPU work.',
    fps: 'Frames per second from offscreen throughput, independent of display refresh.',
    cold_map_ms: 'Includes device setup, pipelines, layout and loading the first settled map.',
    glyph_bytes: 'Cumulative generated glyph payload. The original renderer has no byte counter.',
  }[metric];
  text += ' These runs measure the whole map on native Vulkan via wgpu.';
  if (s.device === 'SMA075M' && s.map === 'tokyo')
    text += ' Samsung had unusually slow laps. The CSV also reports medians.';
  if (rows.some((r) => +r?.not_full)) text += ' Some tilted frames were incomplete.';
  if (values.includes(null))
    text += ' Unavailable means the path or counter was not measured here.';
  $('chart').innerHTML = '<div class="chart">' + bars + '</div><p class="note">' + text + '</p>';
}
export function details(data, s) {
  const keys = [s.a, s.b],
    map = s.scene.startsWith('map-');
  const allowed = s.color
    ? ['label', 'methods']
    : map
      ? ['timing', 'methods']
      : ['quality', 'label', 'methods'];
  if (!allowed.includes(s.panel)) s.panel = allowed[0];
  for (const b of document.querySelectorAll('[data-panel]')) {
    b.hidden = !allowed.includes(b.dataset.panel);
    b.setAttribute('aria-pressed', b.dataset.panel === s.panel);
    $(b.dataset.panel).hidden = b.dataset.panel !== s.panel;
  }
  if (s.panel === 'quality') quality(data, s, keys);
  if (s.panel === 'label') labelCost(data, s, keys);
  if (s.panel === 'timing') timing(data, s, keys);
  if (s.panel === 'methods')
    $('methods').innerHTML =
      keys
        .map((m, i) => '<div class="method">' + badge(m, i) + '<p>' + methods[m][1] + '</p></div>')
        .join('') +
      (s.color
        ? '<p class="note">A single SDF can store a silhouette. The original colors still need a paint graph or a color texture. Toggle the halo to try the silhouette separately. The live halo is excluded from GPU timings.</p>'
        : '');
}
