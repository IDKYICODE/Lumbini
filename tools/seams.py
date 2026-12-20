"""Baked light maps hold black texels where a wall or ceiling runs behind another one. Filtering drags that black over the
visible edge and draws dark cracks along the corners. clean() replaces the black, plus the two texels it has bled into,
with the nearest lit texel up to REACH away. Painted surfaces only (build/seam_<zone>.f32, from tools/seam_uv.mjs): the dark
joints between cabinet doors, panels and tiles are real and stay."""
import subprocess
from pathlib import Path
import numpy as np
import cv2
from scipy import ndimage as nd

REACH = 14
OUT = Path(__file__).resolve().parents[1] / 'build'
WEB = OUT.parent / 'web' / 'assets'


def mask(zone, size):
    d = WEB / '_npy' if (WEB / '_npy').exists() else OUT; f = d / f'seam_{zone}.f32'; glb = WEB / 'zones' / f'{zone}.glb'
    if not f.exists() or f.stat().st_mtime < glb.stat().st_mtime:
        subprocess.run('npx -y -p @gltf-transform/cli@4.1.1 node tools/seam_uv.mjs "' + str(WEB) + '" "' + str(d) + '"', shell=True, check=True, cwd=OUT.parent, capture_output=True)
    t = np.fromfile(f, np.float32).reshape(-1, 3, 2).copy(); t[..., 1] = 1 - t[..., 1]          # rows of the bake run bottom up
    m = np.zeros((size, size), np.uint8)
    for q in np.round(t * size * 16 - 8).astype(np.int32): cv2.fillPoly(m, [q], 1, shift=4)
    return m.astype(bool)


def clean(L, zone=None, m=None):
    if m is None: m = mask(zone, L.shape[0])
    lum = L @ np.array([.2126, .7152, .0722], np.float32); lit = lum[m & (lum > 1e-5)]
    if not lit.size: return L
    s = L.shape[0] / 4096; inside = np.where(m, lum, 0)
    near = nd.maximum_filter(inside, size=max(3, int(round(9 * s))))
    black = m & (lum < .02 * np.median(lit)) & (lum < .12 * near) | m & (lum <= 1e-5)          # black next to something lit, not a room that is simply dark
    bad = m & nd.binary_dilation(black, iterations=max(1, int(round(2 * s)))) & (lum < .75 * near) | black
    d, (j, i) = nd.distance_transform_edt(bad | ~m, return_indices=True)
    take = (bad | nd.binary_dilation(m, iterations=3) & ~m) & (d <= max(3, REACH * s)); out = L.copy(); out[take] = L[j[take], i[take]]
    return out


if __name__ == '__main__':                                          # a lit wall with a black strip, a dim room, and a cabinet joint
    a = np.full((4096, 64, 3), .5, np.float32); a[:, 20:24] = 0; a[:, 40:] = .001; a[:, 10:12] = 0; m = np.ones(a.shape[:2], bool); m[:, 5:16] = False; b = clean(a, m=m)
    assert abs(b[100, 22, 0] - .5) < 1e-6 and abs(b[100, 60, 0] - .001) < 1e-6 and b[100, 11, 0] == 0; print('seams ok')
