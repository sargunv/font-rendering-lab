import test from 'node:test';
import assert from 'node:assert/strict';
import { silhouette, tintHalo } from '../docs/halo.js';
import { readFileSync, existsSync } from 'node:fs';
import { scenes, methods } from '../docs/catalog.js';

test('color boundaries disappear in a shared silhouette', () => {
  const data = new Uint8ClampedArray(5 * 5 * 4);
  data.set([204, 40, 0, 255, 0, 100, 200, 255], (5 + 1) * 4);
  const field = silhouette(data, 5, 5);
  assert.equal(field[6], 0);
  assert.equal(field[7], 0);
  assert.ok(Math.abs(field[24] - Math.sqrt(13)) < 1e-5);
  const output = { data: new Uint8ClampedArray(data.length) };
  tintHalo(field, 2, '#ff0044', output);
  assert.deepEqual([...output.data.slice(24, 28)], [255, 0, 68, 255]);
  assert.equal(output.data.at(-1), 0);
});
test('transparent frames produce no halo', () => {
  const empty = new Uint8ClampedArray(24);
  const field = silhouette(empty, 2, 3);
  tintHalo(field, 16, '#ffffff', { data: empty });
  assert.equal(empty[3], 0);
});
test('all scene, renderer and asset references resolve', () => {
  const info = JSON.parse(readFileSync(new URL('../docs/data/index.json', import.meta.url)));
  assert.deepEqual(Object.keys(info.scenes).sort(), Object.keys(scenes).sort());
  for (const [s, files] of Object.entries(info.scenes)) {
    for (const [key, file] of Object.entries(files)) {
      assert.ok(methods[key], key);
      assert.ok(existsSync(new URL('../docs/assets/' + file, import.meta.url)), file);
      if (!s.startsWith('map-') && !['shield', 'paint', 'emoji'].includes(s) && key !== 'ref') {
        assert.ok(
          info.quality.some((row) => row.scenario === s && row.method === key),
          s + ' ' + key,
        );
      }
    }
  }
});
