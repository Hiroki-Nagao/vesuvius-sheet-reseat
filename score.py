#!/usr/bin/env python3
"""Score reseated patches against ATLAS-15k (https://huggingface.co/datasets/Qualzz20/ATLAS-15k).

    python score.py --atlas ATLAS/data --scroll PHerc0826 --input PATCHES --out before=OUT_A after=OUT_B

The truth points are chosen once per patch, from the input, and are the same for every version: all points near the input that belong to
an ATLAS sheet the input follows (at least 30 points near it, at least 20 % of them within 3 voxels of it along its normal).
  on       the surface is within 3 voxels of the point, along the surface normal
  other    it is more than 5 and at most 40 voxels away
  missing  no surface was matched to the point
The rest is 3 to 5 or more than 40 voxels away. vertices counts the valid vertices, and is 0 if there is no output.
Wrong sheet = other / (on + other), covered = on / truth_points.

Matching: every fifth row and column of the ATLAS grids is used. The distance is taken to the tangent planes of the four nearest vertices
that have neighbours on all four sides, if they are less than 16 voxels away sideways. A point next to a hole or the rim can therefore
count as missing although there is a vertex, which costs a surface with many holes more than one without.
"""
import argparse, glob
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import tifffile
from scipy.spatial import cKDTree


def atlas(folder, scroll, step=5):
    pts, own = [], []
    for f in sorted(glob.glob(f"{folder}/*.parquet")):
        for b in pq.ParquetFile(f).iter_batches(64, columns=["scroll", "x", "y", "z"]):
            if scroll not in b.column("scroll").to_pylist():
                continue
            for r in b.to_pylist():
                if r["scroll"] == scroll:
                    p = np.stack([np.asarray(r[c], np.float32)[::step, ::step] for c in "xyz"], -1).reshape(-1, 3)
                    p = p[p[:, 0] >= 0]
                    own.append(np.full(len(p), len(pts)))
                    pts.append(p)
    return np.concatenate(pts), np.concatenate(own)


def surface(d):
    """Number of valid vertices, and position and normal of those that have neighbours on all four sides."""
    if not (Path(d) / "x.tif").exists():
        return 0, np.zeros((0, 3)), np.zeros((0, 3))
    p = np.stack([tifffile.imread(f"{d}/{c}.tif").astype(np.float32) for c in "xyz"], -1)
    v = (p[..., 0] > 0) & np.isfinite(p).all(-1)
    p[~v] = np.nan
    du, dv = np.full_like(p, np.nan), np.full_like(p, np.nan)
    du[:, 1:-1], dv[1:-1] = p[:, 2:] - p[:, :-2], p[2:] - p[:-2]
    n = np.cross(du, dv)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    k = np.isfinite(n).all(-1) & v
    return int(v.sum()), p[k], n[k]


def distance(P, N, T, tree):
    """Distance of every truth point to the tangent plane of a nearby vertex, NaN where there is no surface."""
    out = np.full(len(T), np.nan)
    near = np.unique(np.concatenate([np.zeros(0, int)] + [np.asarray(a, int) for a in tree.query_ball_point(P, 45)])) if len(P) else []
    if not len(near):
        return out
    D, I = cKDTree(P).query(T[near], k=4, distance_upper_bound=48)
    best = np.full(len(near), np.inf)
    for j in range(4):
        i = np.where(np.isfinite(D[:, j]), I[:, j], 0)
        v = T[near] - P[i]
        dn = (v * N[i]).sum(1)
        t = np.linalg.norm(v - dn[:, None] * N[i], axis=1)
        best = np.where(np.isfinite(D[:, j]) & (t < 16), np.minimum(best, np.abs(dn)), best)
    out[near] = np.where(np.isfinite(best), best, np.nan)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--atlas", required=True)
    ap.add_argument("--scroll", required=True)
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--out", nargs="+", required=True, metavar="NAME=FOLDER")
    a = ap.parse_args()
    T, own = atlas(a.atlas, a.scroll)
    tree = cKDTree(T)
    print("scroll,patch,version,vertices,on,other,missing,truth_points")
    for d in sorted(p for p in a.input.iterdir() if (p / "x.tif").exists()):
        n, P, N = surface(d)
        b = distance(P, N, T, tree)
        there = np.isfinite(b)
        follows = [o for o in np.unique(own[there]) if (own[there] == o).sum() >= 30 and (b[there & (own == o)] <= 3).mean() >= 0.2]
        use = there & np.isin(own, follows)
        for k, q in [("input", d)] + [(k, Path(o) / d.name / f"{d.name}_reseated") for k, o in (x.split("=") for x in a.out)]:
            n, P, N = surface(q)
            b = distance(P, N, T, tree)[use]
            print(a.scroll, d.name, k, n, (b <= 3).sum(), ((b > 5) & (b <= 40)).sum(), np.isnan(b).sum(), len(b), sep=",", flush=True)
