import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';

test('published label costs match native replay deltas for every non-reference frame', () => {
  const read = (path) => readFileSync(new URL(path, import.meta.url));
  const { scenes, labels } = JSON.parse(read('../docs/data/index.json'));
  const raw = gunzipSync(read('../native/measured/labels.jsonl.gz')).toString().trim().split('\n');
  const expected = {};
  for (const [scene, methods] of Object.entries(scenes)) {
    if (scene.startsWith('map-')) continue;
    expected[scene] = Object.keys(methods)
      .filter((key) => !['ref', 'check'].includes(key))
      .sort();
  }
  assert.deepEqual(Object.keys(labels).sort(), Object.keys(expected).sort());
  for (const [scene, methods] of Object.entries(expected)) {
    assert.deepEqual(Object.keys(labels[scene]).sort(), methods);
  }
  for (const line of raw) {
    const { scene, method, low, high, frames } = JSON.parse(line);
    assert.ok(expected[scene].includes(method));
    expected[scene] = expected[scene].filter((key) => key !== method);
    const published = labels[scene][method];
    assert.equal(frames.length, 20);
    assert.equal(published.frames.length, 20);
    const estimates = frames
      .map((pairs, frame) => {
        assert.equal(pairs.length, 5);
        const times = pairs.map(([a, b, fragments, vertices]) => {
          assert.ok(fragments > 0 && vertices > 0);
          return (b - a) / (high - low) / 1000;
        });
        const us = times.sort((a, b) => a - b)[2];
        assert.ok(us > 0 && Math.abs(us - published.frames[frame]) < 0.000051);
        return us;
      })
      .sort((a, b) => a - b);
    assert.ok(Math.abs((estimates[9] + estimates[10]) / 2 - published.median) < 0.000051);
  }
  assert.deepEqual(Object.values(expected).flat(), []);
});
