// Euclidean distance transform by separable lower envelopes of parabolas.
// Use the composited alpha boundary so a change in paint alone never adds a seam.
export function silhouette(pixels, w, h) {
  const n = Math.max(w, h),
    input = new Float32Array(n),
    sites = new Int32Array(n),
    cut = new Float32Array(n + 1);
  const field = new Float32Array(w * h);
  for (let i = 0; i < field.length; i++) {
    const alpha = pixels[i * 4 + 3] / 255;
    field[i] = alpha > 0 ? Math.max(0, 0.5 - alpha) ** 2 : 1e8;
  }
  function sweep(start, step, count) {
    for (let i = 0; i < count; i++) input[i] = field[start + i * step];
    let top = 0;
    sites[0] = 0;
    cut[0] = -Infinity;
    cut[1] = Infinity;
    for (let q = 1; q < count; q++) {
      let x;
      for (;;) {
        const p = sites[top];
        x = ((input[q] - input[p]) / (q - p) + q + p) / 2;
        if (x > cut[top]) break;
        top--;
      }
      sites[++top] = q;
      cut[top] = x;
      cut[top + 1] = Infinity;
    }
    let k = 0;
    for (let q = 0; q < count; q++) {
      while (cut[k + 1] < q) k++;
      const p = sites[k];
      field[start + q * step] = (q - p) ** 2 + input[p];
    }
  }
  for (let y = 0; y < h; y++) sweep(y * w, 1, w);
  for (let x = 0; x < w; x++) sweep(x, w, h);
  for (let i = 0; i < field.length; i++) field[i] = Math.sqrt(field[i]);
  return field;
}
export function tintHalo(distance, width, hex, image) {
  const color = parseInt(hex.slice(1), 16);
  const dst = image.data;
  for (let i = 0; i < distance.length; i++) {
    const v = Math.max(0, Math.min(1, width + 0.5 - distance[i]));
    dst[i * 4] = color >> 16;
    dst[i * 4 + 1] = (color >> 8) & 255;
    dst[i * 4 + 2] = color & 255;
    dst[i * 4 + 3] = 255 * v * v * (3 - 2 * v);
  }
}
