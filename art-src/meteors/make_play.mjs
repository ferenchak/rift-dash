// Game copies of the meteor GLBs: geometry and the baked ambient occlusion (COLOR_0) only; the game colours rocks from code. meshopt.
// Meshy rocks (thousands of noisy triangles) are re-meshed radially: an icosphere is shrink-wrapped onto the model by casting a
// ray from the centre through each of its vertices and keeping the farthest hit, 500 clean triangles at detail 4. Blender models stay as they are.
// Run after any change to public/models/meteors/*.glb:
//   npm i @gltf-transform/core@4 @gltf-transform/functions@4 @gltf-transform/extensions@4 meshoptimizer
//   node make_play.mjs public/models/meteors public/models/meteors/play 4
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, prune, quantize, meshopt } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import fs from 'fs';
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const [src, dst, detail = 6, keepBelow = 2000] = process.argv.slice(2);
fs.mkdirSync(dst, { recursive: true });
// icosphere with (n+1)^2 * 20 triangles: subdivide each icosahedron face into a grid
function icosphere(n) {
  const t = (1 + Math.sqrt(5)) / 2, V = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]];
  const F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  const pos = [], idx = [], key = new Map();
  const vert = p => { const l = Math.hypot(...p), q = p.map(x => x / l), k = q.map(x => x.toFixed(5)).join(); if (!key.has(k)) { key.set(k, pos.length / 3); pos.push(...q) } return key.get(k) };
  const s = n + 1;
  for (const [a, b, c] of F) {
    const A = V[a], B = V[b], C = V[c], g = [];
    for (let i = 0; i <= s; i++) { g[i] = []; for (let j = 0; j <= s - i; j++) { const u = i / s, v = j / s, w = 1 - u - v; g[i][j] = vert([0, 1, 2].map(k => A[k] * w + B[k] * u + C[k] * v)) } }
    for (let i = 0; i < s; i++) for (let j = 0; j < s - i; j++) { idx.push(g[i][j], g[i + 1][j], g[i][j + 1]); if (j < s - i - 1) idx.push(g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]) }
  }
  return { pos, idx };
}
function farthestHit(o, d, T) {      // Möller-Trumbore against every triangle, keeps the largest t (and where it hit)
  let best = -1; hit.i = -1;
  for (let i = 0; i < T.length; i += 9) {
    const e1x = T[i + 3] - T[i], e1y = T[i + 4] - T[i + 1], e1z = T[i + 5] - T[i + 2], e2x = T[i + 6] - T[i], e2y = T[i + 7] - T[i + 1], e2z = T[i + 8] - T[i + 2];
    const px = d[1] * e2z - d[2] * e2y, py = d[2] * e2x - d[0] * e2z, pz = d[0] * e2y - d[1] * e2x, det = e1x * px + e1y * py + e1z * pz;
    if (Math.abs(det) < 1e-12) continue; const inv = 1 / det, tx = o[0] - T[i], ty = o[1] - T[i + 1], tz = o[2] - T[i + 2];
    const u = (tx * px + ty * py + tz * pz) * inv; if (u < 0 || u > 1) continue;
    const qx = ty * e1z - tz * e1y, qy = tz * e1x - tx * e1z, qz = tx * e1y - ty * e1x, v = (d[0] * qx + d[1] * qy + d[2] * qz) * inv; if (v < 0 || u + v > 1) continue;
    const t = (e2x * qx + e2y * qy + e2z * qz) * inv; if (t > best) { best = t; hit.i = i / 9; hit.u = u; hit.v = v }
  }
  return best;
}
const hit = { i: -1, u: 0, v: 0 };
for (const f of fs.readdirSync(src).filter(f => f.endsWith('.glb'))) {
  const doc = await io.read(src + '/' + f), root = doc.getRoot();
  for (const m of root.listMeshes()) for (const p of m.listPrimitives()) { for (const s of p.listSemantics()) if (s !== 'POSITION' && s !== 'COLOR_0') p.setAttribute(s, null); p.setMaterial(null) }
  for (const t of root.listTextures()) t.dispose(); for (const m of root.listMaterials()) m.dispose();
  for (const e of root.listExtensionsUsed()) if (!/meshopt|quantization/i.test(e.extensionName)) e.dispose();
  const node = root.listNodes().find(n => n.getMesh()), prim = node.getMesh().listPrimitives()[0], P = prim.getAttribute('POSITION'), I = prim.getIndices(), CO = prim.getAttribute('COLOR_0');
  const ao = i => CO ? CO.getElement(i, [])[0] : 1;
  const tris = I.getCount() / 3;
  if (tris > +keepBelow) {
    const M = node.getWorldMatrix(), w = a => [a[0] * M[0] + a[1] * M[4] + a[2] * M[8] + M[12], a[0] * M[1] + a[1] * M[5] + a[2] * M[9] + M[13], a[0] * M[2] + a[1] * M[6] + a[2] * M[10] + M[14]];
    const W = []; for (let i = 0; i < P.getCount(); i++) W.push(w(P.getElement(i, [])));
    const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const v of W) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], v[k]); hi[k] = Math.max(hi[k], v[k]) }
    const c = lo.map((x, k) => (x + hi[k]) / 2), h = hi.map((x, k) => (x - lo[k]) / 2);
    const T = new Float64Array(tris * 9); for (let t = 0; t < tris; t++) for (let j = 0; j < 3; j++) { const v = W[I.getScalar(t * 3 + j)]; T.set(v, t * 9 + j * 3) }
    const S = icosphere(+detail), out = new Float32Array(S.pos.length), R = [], AO = new Uint8Array(S.pos.length / 3 * 4);
    for (let i = 0; i < S.pos.length; i += 3) { const d = [S.pos[i] * h[0], S.pos[i + 1] * h[1], S.pos[i + 2] * h[2]], l = Math.hypot(...d); d[0] /= l; d[1] /= l; d[2] /= l; const t = farthestHit(c, d, T); R.push(t); out.set([d[0] * t, d[1] * t, d[2] * t], i);
      let a = 1; if (hit.i >= 0) { const tt = hit.i; a = ao(I.getScalar(tt * 3)) * (1 - hit.u - hit.v) + ao(I.getScalar(tt * 3 + 1)) * hit.u + ao(I.getScalar(tt * 3 + 2)) * hit.v }
      const q = Math.round(Math.max(0, Math.min(1, a)) * 255); AO.set([q, q, q, 255], i / 3 * 4) }
    const good = R.filter(t => t > 0).sort((a, b) => a - b), med = good[good.length >> 1] || 1;
    for (let i = 0; i < R.length; i++) if (!(R[i] > 0)) { const s = med / Math.hypot(out[i * 3], out[i * 3 + 1], out[i * 3 + 2]) || 0; out[i * 3] = S.pos[i * 3] * h[0] / Math.hypot(h[0], h[1], h[2]) * med; out[i * 3 + 1] = S.pos[i * 3 + 1] * h[1] / Math.hypot(h[0], h[1], h[2]) * med; out[i * 3 + 2] = S.pos[i * 3 + 2] * h[2] / Math.hypot(h[0], h[1], h[2]) * med }
    const buf = root.listBuffers()[0];
    prim.setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(out).setBuffer(buf));
    prim.setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint16Array(S.idx)).setBuffer(buf));
    prim.setAttribute('COLOR_0', doc.createAccessor().setType('VEC4').setArray(AO).setNormalized(true).setBuffer(buf));
    node.setTranslation([0, 0, 0]).setRotation([0, 0, 0, 1]).setScale([1, 1, 1]); let p = node.getParentNode(); while (p) { p.setTranslation([0, 0, 0]).setRotation([0, 0, 0, 1]).setScale([1, 1, 1]); p = p.getParentNode() }
  }
  await doc.transform(prune(), weld(), quantize(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
  await io.write(dst + '/' + f, doc);
  console.log(f, tris, '->', prim.getIndices().getCount() / 3, fs.statSync(dst + '/' + f).size);
}
