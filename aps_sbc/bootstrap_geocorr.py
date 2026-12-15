#!/usr/bin/env python3
"""Bootstrap the X-/Y-GEO_CORR tables (GX.cbf, GY.cbf) of a raw APS SBC ("APS1") CCD data set from its frames.

usage:  python3 bootstrap_geocorr.py [XDS.INP] [--cycles N] [--keep]

Starts from XDS.INP (geometry, cell, space group, masks, frame template, as given for each data set) and the frames,
and needs nothing else. Writes GX.cbf and GY.cbf next to XDS.INP and stops; then run xds_par with that XDS.INP.
All work is done in a subdirectory geocorr_work/ (removed at the end unless --keep); XDS.INP itself is not changed.

The detector is 3x3 fibre-optic-taper modules; each module image is warped (taper pincushion) and misplaced by up to
~10 % of the detector width. Steps:
 1. COLSPOT on all frames with zero tables: raw spot positions (x, y, frame).
 2. IDXREF on the spots of the central module only (least distorted), with cell, space group and geometry of XDS.INP.
 3. Predict all reflections (x, y, frame) from that orientation. Per module, from coarse to fine tiles, find the shift
    between observed and predicted spots by voting over pairs that agree in rotation angle (this avoids locking onto
    neighbouring lattice spots); then a per-spot table on a fine grid. corrected = raw + table.
 4. XDS with the table (all steps), then the table is re-estimated with the refined geometry (GXPARM.XDS).
 5. Guarded fine updates from CORRECT's DX-/DY-CORRECTIONS.cbf (kept only while ISa and CC1/2 do not drop).
Units of GX/GY: 1/100 pixel; XDS reads them only with DETECTOR=PILATUS (as in the given XDS.INP).
Needs python3 with numpy, scipy, fabio, and xds_par in PATH.
"""
import os, re, sys, shutil, subprocess, argparse, warnings
import numpy as np
import fabio
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates, uniform_filter

warnings.simplefilter('ignore')


# ------------------------------------------------------------------ XDS.INP and XDS
def strip(t):
    return '\n'.join(l.split('!')[0] for l in t.split('\n'))


def getv(t, key):
    m = re.search(r'(?:^|\s)' + re.escape(key) + r'=\s*(.*?)(?=\s+[A-Z][A-Z0-9_()\-/\']*=|$)', strip(t), re.M)
    return m.group(1).strip() if m else None


def setk(t, key, val):
    """Remove every KEY=value (also when it shares a line with other keys), then append KEY=val (val None: remove)."""
    pat = re.compile(r'(^|\s)' + re.escape(key) + r'=.*?(?=\s+[A-Z][A-Z0-9_()\-/\']*=|\s*!|$)', re.M)
    out = []
    for line in t.split('\n'):
        code, _, com = line.partition('!')
        code = pat.sub(r'\1', code)
        out.append(code.rstrip() + ('!' + com if com else '') if code.strip() or com else '')
    t = '\n'.join(l for l in out if l.strip()) + '\n'
    return t + f'{key}={val}\n' if val is not None else t


def xds(d, job, log='xds.log'):
    p = os.path.join(d, 'XDS.INP')
    t = setk(open(p).read(), 'JOB', ' ' + job)
    open(p, 'w').write(t)
    subprocess.run('nice xds_par', cwd=d, shell=True, stdout=open(os.path.join(d, log), 'w'), stderr=subprocess.STDOUT)


def xds_full(d, log_name):
    """All steps; if IDXREF stops (too few spots indexed), continue with its XPARM.XDS."""
    xds(d, 'XYCORR INIT COLSPOT IDXREF DEFPIX INTEGRATE CORRECT', log_name)
    if not os.path.exists(os.path.join(d, 'GXPARM.XDS')) and os.path.exists(os.path.join(d, 'XPARM.XDS')):
        xds(d, 'DEFPIX INTEGRATE CORRECT', log_name.replace('.log', '_cont.log'))


def stats(d):
    r = {'isa': 0.0, 'cc': 0.0, 'indexed': None, 'spot_sd': None}
    p = os.path.join(d, 'IDXREF.LP')
    if os.path.exists(p):
        m = re.findall(r'(\d+) OUT OF\s+(\d+) SPOTS INDEXED', open(p).read())
        if m:
            r['indexed'] = int(m[-1][0]) / max(1, int(m[-1][1]))
    p = os.path.join(d, 'CORRECT.LP')
    if os.path.exists(p):
        t = open(p).read()
        m = re.findall(r'\n\s+a\s+b\s+ISa\n\s*\S+\s+\S+\s+([\d.]+)', t)
        r['isa'] = float(m[-1]) if m else 0.0
        m = re.findall(r'STANDARD DEVIATION OF SPOT\s+POSITION \(PIXELS\)\s+([\d.]+)', t)
        r['spot_sd'] = float(m[-1]) if m else None
        blk = t.split('SUBSET OF INTENSITY DATA WITH SIGNAL/NOISE >= -3.0 AS FUNCTION OF RESOLUTION')[-1]
        m = re.search(r'^\s+total(?:\s+\S+){9}\s+(-?[\d.]+)', blk, re.M)
        r['cc'] = float(m.group(1)) if m else 0.0
    return r


def fmt(r):
    s = f"indexed {100 * r['indexed']:.0f}% " if r.get('indexed') is not None else ''
    return s + f"ISa {r['isa']:.2f} CC1/2 {r['cc']:.1f}% spot SD {r['spot_sd']} px"


def write_cbf(fn, G):
    fabio.cbfimage.CbfImage(data=np.rint(100 * G).astype(np.int32)).write(fn)


# ------------------------------------------------------------------ geometry and prediction
def read_xparm(p):
    L = open(p).read().split('\n')
    f0, phi0, osc = int(L[1].split()[0]), float(L[1].split()[1]), float(L[1].split()[2])
    m = np.array(L[1].split()[3:6], float); m /= np.linalg.norm(m)
    lam = float(L[2].split()[0]); s0 = np.array(L[2].split()[1:4], float); s0 = s0 / np.linalg.norm(s0) / lam
    A = np.array([L[k].split() for k in (4, 5, 6)], float)
    q = float(L[7].split()[3]); ox, oy, D = map(float, L[8].split()[:3])
    ex, ey, en = (np.array(L[k].split(), float) for k in (9, 10, 11))
    return dict(f0=f0, phi0=phi0, osc=osc, m=m, s0=s0, lam=lam, A=A, q=q, ox=ox, oy=oy, D=D, ex=ex, ey=ey, en=en)


def rotation_onto(src, dst):
    """Rotation R with R @ src[i] ~ dst[i] for two pairs of unit vectors (Kabsch, with their cross product)."""
    P = np.array([src[0], src[1], np.cross(src[0], src[1])]); Q = np.array([dst[0], dst[1], np.cross(dst[0], dst[1])])
    U, _, Vt = np.linalg.svd(Q.T @ P)
    S = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    return U @ S @ Vt


def predict(g, nx, ny, zmin, zmax, dmin):
    """All reflections (both rotation solutions) on the detector between frames zmin..zmax: x, y (ideal px), z (frame)."""
    B = np.linalg.inv(g['A']).T                                     # rows a*, b*, c*
    hm = [int(np.ceil(np.linalg.norm(g['A'][i]) / dmin)) for i in range(3)]
    out = []
    for h in range(-hm[0], hm[0] + 1):                               # one h-plane at a time keeps memory small
        k, l = np.meshgrid(np.arange(-hm[1], hm[1] + 1), np.arange(-hm[2], hm[2] + 1), indexing='ij')
        hkl = np.stack([np.full(k.size, h), k.ravel(), l.ravel()], 1).astype(float)
        p0 = hkl @ B
        n2 = (p0 * p0).sum(1)
        keep = (n2 > 0) & (n2 <= 1 / dmin ** 2)
        p0, n2 = p0[keep], n2[keep]
        m, s0 = g['m'], g['s0']
        pp = (p0 @ m)[:, None] * m; pq = p0 - pp; mx = np.cross(m, p0)
        a = pq @ s0; b = mx @ s0; c = -n2 / 2 - pp @ s0
        r = np.hypot(a, b); ok = np.abs(c) < r
        ph = np.arctan2(b, a); dl = np.arccos(np.clip(c / np.maximum(r, 1e-12), -1, 1))
        for sg in (1, -1):
            phi = ph + sg * dl
            P = pp + np.cos(phi)[:, None] * pq + np.sin(phi)[:, None] * mx
            S = s0 + P; sn = S @ g['en']
            x = g['ox'] + g['D'] * (S @ g['ex']) / sn / g['q']
            y = g['oy'] + g['D'] * (S @ g['ey']) / sn / g['q']
            z = g['f0'] - 1 + ((np.degrees(phi) - g['phi0']) % 360) / g['osc']
            sel = ok & (sn > 0) & (x >= 0) & (x < nx) & (y >= 0) & (y < ny) & (z >= zmin) & (z <= zmax)
            out.append(np.stack([x[sel], y[sel], z[sel]], 1))
    return np.concatenate(out)


# ------------------------------------------------------------------ table from spots
def module_grid(nx, nmod=3):
    return nx // nmod


def vote(obs, tree, zs, est, W, bin_px):
    """Shift (predicted - observed) of a set of spots: histogram over all pairs within +-W (around est) that agree
    in frame (scaled z). Returns (dx, dy, significance)."""
    q = obs.copy(); q[:, 0] += est[0]; q[:, 1] += est[1]; q[:, 2] *= zs
    lists = tree.query_ball_point(q, r=W, p=np.inf)
    dv = [tree.data[j, :2] - q[i, :2] for i, js in enumerate(lists) for j in js]
    if len(dv) < 20:
        return None
    dv = np.array(dv)
    nb = int(2 * W / bin_px) + 1
    H, xe, ye = np.histogram2d(dv[:, 0], dv[:, 1], bins=nb, range=[[-W, W], [-W, W]])
    Hs = gaussian_filter(H, 1.0)
    i, j = np.unravel_index(np.argmax(Hs), Hs.shape)
    bg = np.median(Hs) + 1e-3; sig = Hs[i, j] / bg
    sel = (np.abs(dv[:, 0] - (xe[i] + bin_px / 2)) < 1.5 * bin_px) & (np.abs(dv[:, 1] - (ye[j] + bin_px / 2)) < 1.5 * bin_px)
    if sel.sum() < 5:
        return None
    return est[0] + np.median(dv[sel, 0]), est[1] + np.median(dv[sel, 1]), sig


def field_from_tiles(obs, pred, nx, ms, levels, zt, prior=None, log=print):
    """Coarse-to-fine tile shifts per module. Returns per-module grids (fx, fy) at the finest tile level."""
    zs = 1.0
    nmod = nx // ms
    res = {}
    for (ntile, W, bin_px, minsig) in levels:
        ts = ms / ntile
        zs = W / zt                                                  # Chebyshev ball: |dxy| <= W and |dz| <= zt
        tree = cKDTree(np.c_[pred[:, :2], pred[:, 2] * zs])
        nok = 0
        for mi in range(nmod):
            for mj in range(nmod):
                FX = np.full((ntile, ntile), np.nan); FY = np.full((ntile, ntile), np.nan)
                for ti in range(ntile):
                    for tj in range(ntile):
                        y0, x0 = mi * ms + ti * ts, mj * ms + tj * ts
                        sel = (obs[:, 0] >= x0) & (obs[:, 0] < x0 + ts) & (obs[:, 1] >= y0) & (obs[:, 1] < y0 + ts)
                        if sel.sum() < 10:
                            continue
                        cx, cy = x0 + ts / 2, y0 + ts / 2
                        est = (0.0, 0.0)
                        if (mi, mj) in res:
                            est = interp_module(res[(mi, mj)], ms, cx - mj * ms, cy - mi * ms)
                        elif prior is not None:
                            est = (prior[0][int(cy), int(cx)], prior[1][int(cy), int(cx)])
                        v = vote(obs[sel], tree, zs, est, W, bin_px)
                        if v and v[2] >= minsig:
                            FX[ti, tj], FY[ti, tj] = v[0], v[1]; nok += 1
                if np.isfinite(FX).any():
                    res[(mi, mj)] = (fill(FX), fill(FY))
        log(f'   tiles {ntile}x{ntile} per module, window +-{W:.0f} px: {nok} of {nmod * nmod * ntile * ntile} tiles found')
    return res


def fill(F):
    """Fill NaNs of a small grid by repeated neighbour means (then the grid median)."""
    F = F.copy()
    for _ in range(F.shape[0] * 2):
        if not np.isnan(F).any():
            break
        P = np.pad(F, 1, constant_values=np.nan)
        nb = np.stack([P[1 + di:1 + di + F.shape[0], 1 + dj:1 + dj + F.shape[1]] for di in (-1, 0, 1) for dj in (-1, 0, 1)])
        m = np.nanmean(nb, 0)
        F = np.where(np.isnan(F), m, F)
    return np.where(np.isnan(F), np.nanmedian(F) if np.isfinite(F).any() else 0.0, F)


def interp_module(FXY, ms, x, y):
    """Bilinear value of a module's tile grid at module-local position (x, y)."""
    out = []
    for F in FXY:
        n = F.shape[0]; ts = ms / n
        out.append(float(map_coordinates(F, [[y / ts - 0.5], [x / ts - 0.5]], order=1, mode='nearest')[0]))
    return tuple(out)


def dense(res, nx, ms):
    """Per-pixel table from the per-module tile grids (bilinear within each module)."""
    GX = np.zeros((nx, nx)); GY = np.zeros((nx, nx))
    yy, xx = np.mgrid[0:ms, 0:ms] + 0.5
    for (mi, mj), (FX, FY) in res.items():
        n = FX.shape[0]; ts = ms / n
        c = [yy / ts - 0.5, xx / ts - 0.5]
        GX[mi * ms:(mi + 1) * ms, mj * ms:(mj + 1) * ms] = map_coordinates(FX, c, order=1, mode='nearest')
        GY[mi * ms:(mi + 1) * ms, mj * ms:(mj + 1) * ms] = map_coordinates(FY, c, order=1, mode='nearest')
    return GX, GY


def per_spot(obs, pred, GX, GY, nx, ms, cell, rad, zt, log=print):
    """Final table: match every spot to the nearest prediction (given the current table), median residual per cell
    of `cell` px within each module, holes filled, smoothed lightly, added to the table."""
    zs = rad / zt
    tree = cKDTree(np.c_[pred[:, :2], pred[:, 2] * zs])
    ix = np.clip(obs[:, 0].astype(int), 0, nx - 1); iy = np.clip(obs[:, 1].astype(int), 0, nx - 1)
    q = np.c_[obs[:, 0] + GX[iy, ix], obs[:, 1] + GY[iy, ix], obs[:, 2] * zs]
    d, j = tree.query(q, distance_upper_bound=rad, p=np.inf)
    ok = np.isfinite(d)
    rx = pred[j[ok], 0] - q[ok, 0]; ry = pred[j[ok], 1] - q[ok, 1]
    log(f'   per spot: {ok.mean() * 100:.0f}% of {len(obs)} spots matched within {rad:.1f} px, '
        f'median |residual| {np.median(np.hypot(rx, ry)):.2f} px')
    nc = ms // cell
    UX = np.zeros((nx, nx)); UY = np.zeros((nx, nx))
    xo, yo = obs[ok, 0], obs[ok, 1]
    for mi in range(nx // ms):
        for mj in range(nx // ms):
            s = (xo >= mj * ms) & (xo < (mj + 1) * ms) & (yo >= mi * ms) & (yo < (mi + 1) * ms)
            if s.sum() < 20:
                continue
            ci = ((yo[s] - mi * ms) // cell).astype(int); cj = ((xo[s] - mj * ms) // cell).astype(int)
            FX = np.full((nc, nc), np.nan); FY = np.full((nc, nc), np.nan)
            key = ci * nc + cj
            for k in np.unique(key):
                w = key == k
                if w.sum() >= 3:
                    FX[k // nc, k % nc] = np.median(rx[s][w]); FY[k // nc, k % nc] = np.median(ry[s][w])
            FX, FY = fill(FX), fill(FY)
            FX, FY = gaussian_filter(FX, 0.7, mode='nearest'), gaussian_filter(FY, 0.7, mode='nearest')
            yy, xx = np.mgrid[0:ms, 0:ms] + 0.5
            c = [yy / cell - 0.5, xx / cell - 0.5]
            UX[mi * ms:(mi + 1) * ms, mj * ms:(mj + 1) * ms] = map_coordinates(FX, c, order=1, mode='nearest')
            UY[mi * ms:(mi + 1) * ms, mj * ms:(mj + 1) * ms] = map_coordinates(FY, c, order=1, mode='nearest')
    return GX + UX, GY + UY


def spots(path):
    a = np.loadtxt(path, usecols=(0, 1, 2, 3), ndmin=2)
    return a[:, :3]


# ------------------------------------------------------------------ DX/DY fine updates
def dxdy_update(run, damp=0.7, lim=6.0):
    """Add CORRECT's DX-/DY-CORRECTIONS (calc-obs, 1/10 px, binned over corrected coordinates) to the table."""
    GX = fabio.open(f'{run}/GX.cbf').data.astype(float) / 100; GY = fabio.open(f'{run}/GY.cbf').data.astype(float) / 100
    N = GX.shape[0]; S = N // 3; sm = max(8, N // 192)
    maps = []
    for f in ('DX', 'DY'):
        D = fabio.open(f'{run}/{f}-CORRECTIONS.cbf').data.astype(float)
        have = D != 0; cov = uniform_filter(have.astype(float), 5)
        pad = np.pad(np.where(have, D, np.nan), 2, constant_values=np.nan)
        stack = np.stack([pad[i:i + D.shape[0], j:j + D.shape[1]] for i in range(5) for j in range(5)])
        Dm = np.nanmedian(stack, 0) / 10
        ok = (cov >= 0.5) & np.isfinite(Dm) & (np.abs(Dm) <= lim)
        maps.append((np.where(ok, Dm, 0.0), ok.astype(float)))
    B = N // maps[0][0].shape[0]
    yy, xx = np.mgrid[0:N, 0:N]
    cx = np.clip(((xx + GX) / B).astype(int), 0, N // B - 1); cy = np.clip(((yy + GY) / B).astype(int), 0, N // B - 1)
    out = []
    for (Dm, w), G in zip(maps, (GX, GY)):
        u = Dm[cy, cx]; wt = w[cy, cx]; up = np.zeros((N, N))
        for r in range(N // S):
            for c in range(N // S):
                sl = (slice(r * S, (r + 1) * S), slice(c * S, (c + 1) * S))
                num = uniform_filter(u[sl] * wt[sl], sm); den = uniform_filter(wt[sl], sm)
                up[sl] = np.where(den > 0.3, num / np.maximum(den, 1e-6), 0.0)
        out.append(G + damp * up)
    return out


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('inp', nargs='?', default='XDS.INP')
    ap.add_argument('--cycles', type=int, default=6, help='DX/DY fine-update cycles (default 6)')
    ap.add_argument('--keep', action='store_true', help='keep geocorr_work/')
    a = ap.parse_args()
    top = os.path.dirname(os.path.abspath(a.inp))
    t0 = open(a.inp).read()
    work = os.path.join(top, 'geocorr_work')
    os.makedirs(work, exist_ok=True)
    log = lambda s: print(s, flush=True)

    tmpl = getv(t0, 'NAME_TEMPLATE_OF_DATA_FRAMES').split()
    tmpl[0] = os.path.normpath(os.path.join(top, tmpl[0]))
    nx, ny = int(getv(t0, 'NX')), int(getv(t0, 'NY'))
    if nx != ny or nx % 3:
        sys.exit('expects a square detector of 3x3 modules')
    ms = module_grid(nx)
    f1, f2 = map(int, getv(t0, 'DATA_RANGE').split()[:2])
    sc = nx / 1536                                                    # pixel scale: 1 for 2x2-binned, 2 for full frames

    t = t0
    for k, v in (('NAME_TEMPLATE_OF_DATA_FRAMES', ' '.join(tmpl)), ('SPOT_RANGE', f'{f1} {f2}'),
                 ('INCLUDE_RESOLUTION_RANGE', '50 0'), ('REFERENCE_DATA_SET', None),
                 ('X-GEO_CORR', 'GX.cbf'), ('Y-GEO_CORR', 'GY.cbf')):
        t = setk(t, k, v)
    open(os.path.join(work, 'XDS.INP'), 'w').write(t)
    write_cbf(os.path.join(work, 'GX.cbf'), np.zeros((ny, nx))); write_cbf(os.path.join(work, 'GY.cbf'), np.zeros((ny, nx)))

    log('1. COLSPOT on all frames, no table')
    xds(work, 'XYCORR INIT COLSPOT', 'xds_colspot.log')
    obs = spots(os.path.join(work, 'SPOT.XDS')); shutil.copy(os.path.join(work, 'SPOT.XDS'), os.path.join(work, 'SPOT_all.XDS'))
    log(f'   {len(obs)} spots')

    log('2. IDXREF on the central module')
    mg = 10 * sc
    c = (obs[:, 0] > ms + mg) & (obs[:, 0] < 2 * ms - mg) & (obs[:, 1] > ms + mg) & (obs[:, 1] < 2 * ms - mg)
    full = open(os.path.join(work, 'SPOT_all.XDS')).read().split('\n')
    open(os.path.join(work, 'SPOT.XDS'), 'w').write('\n'.join(l for l, k in zip([l for l in full if l.strip()], c) if k) + '\n')
    best_c = None                                     # try all, keep the one that indexes most central spots
    for refine in ('ORIENTATION', 'BEAM ORIENTATION AXIS', 'BEAM ORIENTATION AXIS POSITION'):
        t = setk(open(os.path.join(work, 'XDS.INP')).read(), 'REFINE(IDXREF)', refine)
        open(os.path.join(work, 'XDS.INP'), 'w').write(t)
        xds(work, 'IDXREF', 'xds_idxref_central.log')
        r = stats(work)
        log(f'   REFINE(IDXREF)={refine}: indexed {100 * (r["indexed"] or 0):.0f}% of {c.sum()} central spots')
        if os.path.exists(os.path.join(work, 'XPARM.XDS')) and (best_c is None or (r['indexed'] or 0) > best_c[0]):
            best_c = (r['indexed'] or 0, refine)
            shutil.copy(os.path.join(work, 'XPARM.XDS'), os.path.join(work, 'XPARM_central.XDS'))
    if best_c is None or best_c[0] < 0.3:
        sys.exit('central-module indexing failed: check cell, space group and geometry in XDS.INP')
    log(f'   using REFINE(IDXREF)={best_c[1]} ({100 * best_c[0]:.0f}%)')
    shutil.copy(os.path.join(work, 'XPARM_central.XDS'), os.path.join(work, 'XPARM.XDS'))
    shutil.copy(os.path.join(work, 'SPOT_all.XDS'), os.path.join(work, 'SPOT.XDS'))
    t = setk(open(os.path.join(work, 'XDS.INP')).read(), 'REFINE(IDXREF)', getv(t0, 'REFINE(IDXREF)') or 'BEAM ORIENTATION CELL AXIS POSITION')
    open(os.path.join(work, 'XDS.INP'), 'w').write(t)

    def table_from(xparm, prior=None, coarse=True):
        g = read_xparm(xparm)                                        # self-consistent: orientation and geometry
        dmin = g['lam'] / (2 * np.sin(np.arctan(np.hypot(nx, ny) * g['q'] / g['D']) / 2))
        pred = predict(g, nx, ny, f1 - 1.5, f2 + 0.5, dmin)
        log(f'   {len(pred)} predicted reflections (to {dmin:.2f} A)')
        if coarse:
            # (tiles per module, search half-width px, histogram bin px, min significance)
            levels = [(2, 0.13 * nx, 2 * sc, 4.0), (4, 24 * sc, 1 * sc, 3.0), (8, 8 * sc, 0.5 * sc, 3.0)]
            res = field_from_tiles(obs, pred, nx, ms, levels, zt=1.0, prior=prior, log=log)
            GX, GY = dense(res, nx, ms)
        else:
            GX, GY = prior
        for rad in (4 * sc, 2 * sc):
            GX, GY = per_spot(obs, pred, GX, GY, nx, ms, int(16 * sc), rad, zt=1.0, log=log)
        return GX, GY

    log('3. table from spots vs predictions (orientation and geometry from the central-module indexing)')
    GX, GY = table_from(os.path.join(work, 'XPARM.XDS'))
    write_cbf(os.path.join(work, 'GX.cbf'), GX); write_cbf(os.path.join(work, 'GY.cbf'), GY)

    log('4. XDS with the table (all steps), then the table again with the refined geometry')
    xds_full(work, 'xds_full1.log')
    r = stats(work); log('   ' + fmt(r))
    if os.path.exists(os.path.join(work, 'GXPARM.XDS')):
        GX, GY = table_from(os.path.join(work, 'GXPARM.XDS'), prior=(GX, GY), coarse=(r['indexed'] or 0) < 0.5)
        d2 = os.path.join(work, 'pass2'); os.makedirs(d2, exist_ok=True)
        shutil.copy(os.path.join(work, 'XDS.INP'), d2)
        write_cbf(os.path.join(d2, 'GX.cbf'), GX); write_cbf(os.path.join(d2, 'GY.cbf'), GY)
        xds_full(d2, 'xds_full2.log')
        r2 = stats(d2); log('   pass 2: ' + fmt(r2))
        best = (r2, d2) if r2['isa'] >= r['isa'] - 0.3 and r2['cc'] >= r['cc'] - 0.5 else (r, work)
    else:
        best = (r, work)

    log(f'5. DX/DY fine updates (at most {a.cycles} cycles, kept while ISa and CC1/2 do not drop)')
    prev = best[1]
    for i in range(1, a.cycles + 1):
        if not os.path.exists(os.path.join(prev, 'DX-CORRECTIONS.cbf')):
            break
        d = os.path.join(work, f'dxdy{i}'); os.makedirs(d, exist_ok=True)
        for f in ('XDS.INP', 'BKGINIT.cbf', 'BLANK.cbf', 'GAIN.cbf'):
            shutil.copy(os.path.join(best[1] if os.path.exists(os.path.join(best[1], f)) else work, f), d)
        shutil.copy(os.path.join(prev, 'GXPARM.XDS' if os.path.exists(os.path.join(prev, 'GXPARM.XDS')) else 'XPARM.XDS'), os.path.join(d, 'XPARM.XDS'))
        GX, GY = dxdy_update(prev)
        write_cbf(os.path.join(d, 'GX.cbf'), GX); write_cbf(os.path.join(d, 'GY.cbf'), GY)
        xds(d, 'XYCORR DEFPIX INTEGRATE CORRECT', 'xds_dxdy.log')
        ri = stats(d); log(f'   cycle {i}: ' + fmt(ri))
        if ri['isa'] < best[0]['isa'] - 0.5 or ri['cc'] < best[0]['cc'] - 0.5:
            log('   worse: stop'); break
        if ri['isa'] >= best[0]['isa'] - 0.2 and ri['cc'] >= best[0]['cc'] - 0.2:
            best = (ri, d)
        prev = d

    # Distance, origin and detector tilt are partly interchangeable with the table: the table fits the geometry it
    # was refined with. Re-express it in the geometry of the given XDS.INP: take the direction of each corrected
    # position, rotate it by the global rotation R that takes beam and spindle axis of the refined geometry onto those
    # of XDS.INP (a rotation of beam, axis and crystal together changes no spot position), and intersect it with the
    # detector of XDS.INP.
    log('6. table in the geometry of the given XDS.INP, and a check run with it')
    gx = fabio.open(os.path.join(best[1], 'GX.cbf')).data / 100.0; gy = fabio.open(os.path.join(best[1], 'GY.cbf')).data / 100.0
    xp = next(os.path.join(dd, f) for dd in (best[1], work) for f in ('GXPARM.XDS', 'XPARM.XDS') if os.path.exists(os.path.join(dd, f)))
    g = read_xparm(xp)
    D0 = float(getv(t0, 'DETECTOR_DISTANCE')); ox0, oy0 = float(getv(t0, 'ORGX')), float(getv(t0, 'ORGY'))
    ex0 = np.array((getv(t0, 'DIRECTION_OF_DETECTOR_X-AXIS') or '1 0 0').split(), float); ex0 /= np.linalg.norm(ex0)
    ey0 = np.array((getv(t0, 'DIRECTION_OF_DETECTOR_Y-AXIS') or '0 1 0').split(), float); ey0 /= np.linalg.norm(ey0)
    en0 = np.cross(ex0, ey0)
    b0 = np.array(getv(t0, 'INCIDENT_BEAM_DIRECTION').split(), float); b0 /= np.linalg.norm(b0)
    m0 = np.array(getv(t0, 'ROTATION_AXIS').split(), float); m0 /= np.linalg.norm(m0)
    R = rotation_onto((g['s0'] / np.linalg.norm(g['s0']), g['m']), (b0, m0))
    yy, xx = np.mgrid[0:ny, 0:nx].astype(float)
    cx, cy = xx + gx, yy + gy
    out = []
    for r0 in range(0, ny, 256):                                      # in row blocks, to keep memory small
        sl = slice(r0, r0 + 256)
        v = (g['D'] * g['en'][None, None, :] + g['q'] * ((cx[sl] - g['ox'])[..., None] * g['ex'] + (cy[sl] - g['oy'])[..., None] * g['ey']))
        v = v @ R.T
        vn = v @ en0
        out.append((ox0 + D0 * (v @ ex0) / vn / g['q'] - xx[sl], oy0 + D0 * (v @ ey0) / vn / g['q'] - yy[sl]))
    GX = np.concatenate([o[0] for o in out]); GY = np.concatenate([o[1] for o in out])
    ang = np.degrees(np.arccos(np.clip(np.trace(R) / 2 - 0.5, -1, 1)))
    log(f'   refined distance {g["D"]:.2f} mm, origin {g["ox"]:.1f} {g["oy"]:.1f} -> XDS.INP {D0:.2f} mm, {ox0:.1f} {oy0:.1f}; rotation {ang:.2f} deg')
    for f, G in (('GX.cbf', GX), ('GY.cbf', GY)):
        write_cbf(os.path.join(top, f), G)
    chk = os.path.join(work, 'check'); os.makedirs(chk, exist_ok=True)
    tc = setk(t0, 'NAME_TEMPLATE_OF_DATA_FRAMES', ' '.join(tmpl))
    tc = setk(tc, 'REFERENCE_DATA_SET', None)
    open(os.path.join(chk, 'XDS.INP'), 'w').write(tc)
    for f in ('GX.cbf', 'GY.cbf'):
        shutil.copy(os.path.join(top, f), chk)
    subprocess.run('nice xds_par', cwd=chk, shell=True, stdout=open(os.path.join(chk, 'xds.log'), 'w'), stderr=subprocess.STDOUT)
    rc = stats(chk); log('   given XDS.INP with the table: ' + fmt(rc))
    log(f'done: GX.cbf, GY.cbf written to {top}')
    log('now run xds_par with the given XDS.INP')
    if not a.keep:
        shutil.rmtree(work)


if __name__ == '__main__':
    main()
