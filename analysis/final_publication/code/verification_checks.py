"""Final verification checks of the knee model and the analysis choices (run after assemble.build).

These are checks of the existing analysis, not a new analysis version. Output: data/verification_checks.csv,
one row per (check, terrain, condition, metric). VERIFICATION.md §13 explains each check.

    force_balance      whole-body force balance of the quasi-static model in single support (no pole force):
                       vertical residual m a_COM,y and horizontal residual F_x - m a_COM,x, % BW RMS
    dynamic_support    peak knee moment with W = m (g + a_COM,y) instead of m g: change of the no-pole level and of
                       the pole effect
    com_outside_base   share of double-support frames in which the COM lies outside the span between the two
                       assumed centres of pressure (the equilibrium share then needs a clip to 0..1)
    variant_range      pole effect on the stair, ramp and level peak moment across assumption subsets
    protocol_vs_all    level walking: outcomes from the protocol-adherent traverses (poles planted, the primary
                       analysis) vs from every recorded traverse of the pole-condition trials
    speed              overlap of the no-pole and pole cadence ranges (speed-matched comparison possible?) and the
                       within-condition association of stance time with the posture-only knee moment
    separation         the exact separation count for the headline outcomes, with the no-pole range
    ds_balance         double support, equilibrium share, GRF through the COM, no pole force: net horizontal force
                       of the two feet (the model does not impose horizontal balance), the horizontal component of
                       a 10 % BW pole force that the model leaves out, and the knee height above the COP that
                       converts a horizontal-force error into a knee-moment error
    worked_example     every intermediate quantity of the knee model at one stair frame (METHODOLOGY §6)
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import knee_model as km
import mechanics as me
import video_analysis as va
from config import DATA_DIR, P01

BM = P01.body_mass_workbook_kg
POLES = ["Standard poles", "Tall poles", "Short poles"]
ROWS: list[dict] = []


def _add(check, terrain, condition, metric, value, note=""):
    ROWS.append(dict(check=check, terrain=terrain, condition=condition, metric=metric,
                     value=float(value) if value is not None and np.isfinite(value) else np.nan, note=note))


def force_balance(tr: pd.DataFrame):
    for (terr, cond), g in tr.groupby(["terrain", "condition"]):
        for col, lab in (("fb_resid_y_static_rms_pct_bw", "vertical residual m*a_y, % BW RMS"),
                         ("fb_resid_x_com_rms_pct_bw", "horizontal residual, GRF through COM, % BW RMS"),
                         ("fb_resid_x_vertical_rms_pct_bw", "horizontal residual, vertical GRF, % BW RMS"),
                         ("fb_ay_rms_g", "vertical COM acceleration, g RMS")):
            _add("force_balance", terr, cond, lab + " (median of trials)", g[col].median())


def dynamic_support(prim: pd.DataFrame):
    for terr, g in prim.groupby("terrain"):
        nom = me.trial_values(g, "nominal", pct=None)
        dyn = me.trial_values(g, "support=dynamic", pct=None)
        both = nom.merge(dyn, on=["trial_id", "condition"], suffixes=("", "_dyn"))
        both["shift_pct"] = 100 * (both.moment_peak_nm_dyn / both.moment_peak_nm - 1)
        for cond, h in both.groupby("condition"):
            _add("dynamic_support", terr, cond, "peak moment, dynamic vs static support (%, median of trials)",
                 h.shift_pct.median())
        np_n, np_d = (both[both.condition == "No poles"][c].mean() for c in ("moment_peak_nm", "moment_peak_nm_dyn"))
        for cond in POLES:
            h = both[both.condition == cond]
            if len(h):
                _add("dynamic_support", terr, cond, "pole effect on peak moment, static support (%)",
                     100 * (h.moment_peak_nm.mean() / np_n - 1))
                _add("dynamic_support", terr, cond, "pole effect on peak moment, dynamic support (%)",
                     100 * (h.moment_peak_nm_dyn.mean() / np_d - 1))


def com_outside_base():
    man = pd.read_csv(DATA_DIR / "trial_manifest.csv")
    man = man[(man.status == "analysed") & man.terrain.isin(["Stairs", "Ramp"])]
    for (terr, cond), g in man.groupby(["terrain", "condition"]):
        n_ds = n_out = 0
        for _, r in g.iterrows():
            ps, poles = va.load_pose(r.video)
            w = km.Window(ps, poles, r.start_s, r.end_s, P01)
            cop = 0.5 if terr == "Stairs" else "progress"
            both = w.contact["left"] & w.contact["right"]
            xl = km.cop_point(w, "left", cop)[:, 0]
            xr = km.cop_point(w, "right", cop)[:, 0]
            xc = w.com[:, 0]
            lo, hi = np.minimum(xl, xr), np.maximum(xl, xr)
            ok = both & np.isfinite(xc) & np.isfinite(lo)
            n_ds += ok.sum()
            n_out += (ok & ((xc < lo) | (xc > hi))).sum()
        _add("com_outside_base", terr, cond, "double-support frames with COM outside the COP span (%)",
             100 * n_out / max(n_ds, 1), f"{n_out} of {n_ds} frames")


def variant_range():
    ms = pd.read_csv(DATA_DIR / "model_sensitivity.csv")
    subsets = {
        "all 10 assumptions": None,
        "excluding time-based hand-over (linear, cosine) and full stance":
            ["nominal", "grf=vertical", "cop=0.3", "cop=0.7", "support=dynamic", "unknown=planted",
             "body_mass=63.05"],
        "load-sharing rules only": ["nominal", "share=linear", "share=smooth", "share=full"],
    }
    for terr, g in ms.groupby("terrain"):
        g = g[g.pole_pct_bw == 10]
        for name, keep in subsets.items():
            h = g if keep is None else g[g.assumption.isin(keep)]
            if not len(h):
                continue
            i_min, i_max = h.pct_vs_np.idxmin(), h.pct_vs_np.idxmax()
            _add("variant_range", terr, "all pole conditions", f"{name}: most negative change (%)",
                 h.pct_vs_np.min(), f"{h.loc[i_min, 'assumption']}, {h.loc[i_min, 'condition']}")
            _add("variant_range", terr, "all pole conditions", f"{name}: least negative / most positive change (%)",
                 h.pct_vs_np.max(), f"{h.loc[i_max, 'assumption']}, {h.loc[i_max, 'condition']}")
            _add("variant_range", terr, "all pole conditions", f"{name}: share of condition x assumption cells "
                 "showing a reduction (%)", 100 * (h.pct_vs_np < 0).mean(), f"n = {len(h)}")
        bm = g[g.assumption == "body_mass=63.05"].set_index("condition").pct_vs_np
        nom = g[g.assumption == "nominal"].set_index("condition").pct_vs_np
        _add("variant_range", terr, "all pole conditions", "63 kg vs 57 kg: largest difference in % change (pp)",
             (bm - nom.reindex(bm.index)).abs().max())


def _cadence(prim, tid):
    g = prim[(prim.trial_id == tid) & (prim.assumption == "nominal")].drop_duplicates(["traverse", "stance"])
    d = [x for _, h in g.groupby("traverse") for x in np.diff(np.sort(h.t_start_s.to_numpy()))]
    return 120 / float(np.median(d)) if d else np.nan


def protocol_vs_all(st: pd.DataFrame, tr: pd.DataFrame):
    flat = st[st.terrain == "Flat"]
    adherent = me.primary_stances(flat)
    allrec = flat[(flat.side == "right") & flat.near_side.astype(bool)]
    tv = pd.read_csv(DATA_DIR / "traverses.csv")
    tv = tv[(tv.terrain == "Flat") & (tv.condition != "No poles") & (tv.status == "analysed")]
    _add("protocol_vs_all", "Flat", "pole conditions", "traverses with poles carried, not planted (n)",
         (~tv.poles_in_use.astype(bool)).sum(), f"of {len(tv)} analysed pole-condition traverses")
    out = {}
    for name, s in (("protocol-adherent", adherent), ("all recorded traverses", allrec)):
        v = me.trial_values(s, "nominal", pct=None).set_index("trial_id")
        z = me.trial_values(s, "nominal", pct=0.0).set_index("trial_id")
        v["cadence"] = [_cadence(s, t) for t in v.index]
        v["moment_0"] = z.moment_peak_nm / BM
        v["moment_10"] = v.moment_peak_nm / BM
        v["neg_work"] = v.neg_work_j.abs() / BM
        out[name] = v
    for name, v in out.items():
        for col, lab in (("cadence", "cadence"), ("knee_flex_vel_peak_stance", "peak knee flexion velocity"),
                         ("moment_10", "peak knee moment (model, 10 % BW)"), ("moment_0", "peak knee moment (posture only)"),
                         ("neg_work", "energy absorbed at the knee"), ("right_elbow_flexion_mean", "right elbow flexion")):
            ref = v[v.condition == "No poles"][col].mean()
            for cond in POLES:
                x = v[v.condition == cond][col]
                if len(x):
                    _add("protocol_vs_all", "Flat", cond, f"{lab}: change vs no poles (%), {name}",
                         100 * (x.mean() / ref - 1))
    # EMG: task windows over all traverses vs the poles-in-use traverses (VM and triceps RMS, length-weighted)
    ew = pd.read_csv(DATA_DIR / "emg_windows.csv")
    trf = tr[tr.terrain == "Flat"]
    for name, src in (("protocol-adherent", "task"),):
        for mus in ("VM", "TRI"):
            col = f"{mus}_rms_task"
            ref = trf[trf.condition == "No poles"][col].mean()
            for cond in POLES:
                _add("protocol_vs_all", "Flat", cond, f"{mus} RMS: change vs no poles (%), {name}",
                     100 * (trf[trf.condition == cond][col].mean() / ref - 1))
    for mus in ("VM", "TRI"):
        w = ew[(ew.terrain == "Flat") & (ew.muscle == mus) & (ew.window == "whole")]
        ref = w[w.condition == "No poles"].rms_uv.mean()
        for cond in POLES:
            _add("protocol_vs_all", "Flat", cond,
                 f"{mus} RMS: change vs no poles (%), whole EMG file (all recorded walking incl. carried poles)",
                 100 * (w[w.condition == cond].rms_uv.mean() / ref - 1))


def speed(tr: pd.DataFrame):
    for terr, g in tr.groupby("terrain"):
        npc = g[g.condition == "No poles"].cadence_steps_min
        pc = g[g.condition != "No poles"].cadence_steps_min
        _add("speed", terr, "all", "no-pole cadence min (steps/min)", npc.min())
        _add("speed", terr, "all", "pole cadence max (steps/min)", pc.max())
        _add("speed", terr, "all", "trials in the overlapping cadence range (n)",
             ((g.cadence_steps_min >= npc.min()) & (g.cadence_steps_min <= pc.max())).sum())
        # within-condition association: centre each variable on its condition mean, then rank-correlate
        h = g[["condition", "stance_s", "moment_peak_0", "knee_flex_vel_peak_stance"]].dropna()
        c = h.groupby("condition").transform(lambda x: x - x.mean())
        if len(c) > 5:
            rho, _ = spearmanr(c.stance_s, c.moment_peak_0)
            _add("speed", terr, "within condition", "Spearman rho: stance time vs posture-only peak moment", rho,
                 f"n = {len(c)} trials, condition-centred")
            rho, _ = spearmanr(c.knee_flex_vel_peak_stance, c.moment_peak_0)
            _add("speed", terr, "within condition", "Spearman rho: knee flexion velocity vs posture-only peak moment",
                 rho, f"n = {len(c)} trials, condition-centred")


def separation(tr: pd.DataFrame):
    for col, lab in (("cadence_steps_min", "cadence"), ("knee_flex_vel_peak_stance", "peak knee flexion velocity"),
                     ("moment_peak_10", "peak knee moment (model)"), ("neg_work_10", "energy absorbed (model)"),
                     ("VM_rms_task", "VM RMS"), ("TRI_rms_task", "triceps RMS")):
        for terr, g in tr.groupby("terrain"):
            ref = g[g.condition == "No poles"][col].dropna()
            if not len(ref):
                continue
            pole = g[g.condition != "No poles"][col].dropna()
            down = pole.mean() < ref.mean()
            k = (pole < ref.min()).sum() if down else (pole > ref.max()).sum()
            _add("separation", terr, "pole trials", f"{lab}: pole trials beyond the no-pole range (k)", k,
                 f"k/n = {k}/{len(pole)}; no-pole range {ref.min():.4g}-{ref.max():.4g}; "
                 f"pole trials {pole.min():.4g}-{pole.max():.4g}; direction {'below' if down else 'above'}")


def _windows(terrains=("Stairs", "Ramp")):
    man = pd.read_csv(DATA_DIR / "trial_manifest.csv")
    man = man[(man.status == "analysed") & man.terrain.isin(terrains)]
    for _, r in man.iterrows():
        ps, poles = va.load_pose(r.video)
        yield r, km.Window(ps, poles, r.start_s, r.end_s, P01)


def ds_balance():
    acc: dict = {}
    for r, w in _windows():
        cop = 0.5 if r.terrain == "Stairs" else "progress"
        prim = "left" if r.terrain == "Stairs" else "right"
        both = w.contact["left"] & w.contact["right"]
        W = BM * km.G
        s_r = km.load_share(w, "right", "com_lever", cop)
        fx = np.zeros(w.n)
        for side, s in (("right", s_r), ("left", 1 - s_r)):
            c = km.cop_point(w, side, cop)
            d = w.com - c
            fx += np.where(d[:, 1] > 0.05, s * W * d[:, 0] / np.where(d[:, 1] > 0.05, d[:, 1], 1), np.nan)
        k = acc.setdefault((r.terrain, r.condition), dict(fx=[], resid=[], ux=[], h=[]))
        ok = both & np.isfinite(fx)
        k["fx"].append(fx[ok] / W)
        k["resid"].append((fx[ok] - BM * w.a_com[ok, 0]) / W)
        for side in ("left", "right"):
            u, pc = w.pole_dir.get(side), w.pole_contact.get(side)
            if u is not None and pc is not None:
                m = pc & np.isfinite(u[:, 0])
                k["ux"].append(np.abs(u[m, 0]))
        stance = w.contact[prim]
        h = w.get(prim, "knee")[:, 1] - km.cop_point(w, prim, cop)[:, 1]
        k["h"].append(h[stance & np.isfinite(h)])
    for (terr, cond), k in sorted(acc.items()):
        fx, res = np.concatenate(k["fx"]), np.concatenate(k["resid"])
        _add("ds_balance", terr, cond, "double support: net horizontal foot force, % BW RMS", 100 * np.sqrt(np.mean(fx ** 2)),
             f"{fx.size} frames")
        _add("ds_balance", terr, cond, "double support: net horizontal force minus m a_COM,x, % BW RMS",
             100 * np.sqrt(np.nanmean(res ** 2)))
        if k["ux"] and np.concatenate(k["ux"]).size:
            ux = np.concatenate(k["ux"])
            _add("ds_balance", terr, cond, "planted pole: horizontal component of a 10 % BW axial force, % BW (median)",
                 10 * np.median(ux), f"median |u_x| = {np.median(ux):.2f}")
        h = np.concatenate(k["h"])
        _add("ds_balance", terr, cond, "primary-leg stance: knee height above COP (m, median)", np.median(h),
             "knee-moment error per 1 % BW horizontal-force error = 0.01 g h (N m/kg)")


def worked_example():
    import methodology_final as mf
    w, _, _ = mf._example_window()
    i, side = mf.EX_FRAME, "left"
    st = [s for s in w.stances(side) if s[0] <= i <= s[1]][0]
    status = km.pole_status(w, *st)
    W = BM * km.G
    pv = km.pole_vertical(w, st[0], st[1], 0.10 * W, "absent", status)[i - st[0]]
    s = km.load_share(w, side, "com_lever", 0.5)[i]
    com, cop, knee = w.com[i], km.cop_point(w, side, 0.5)[i], w.get(side, "knee")[i]
    fy = s * (W - pv)
    fx = fy * (com[0] - cop[0]) / (com[1] - cop[1])
    M = (knee[0] - cop[0]) * fy + (cop[1] - knee[1]) * fx
    kf = w.kin.angles[f"{side}_knee_flexion"]
    om = -np.gradient(np.radians(kf), 1 / w.fs)[i]
    vals = dict(time_s=w.t[i], knee_flexion_deg=kf[i], W_N=W, pole_vertical_N=pv, load_share=s, Fy_N=fy, Fx_N=fx,
                com_x_m=com[0], com_y_m=com[1], cop_x_m=cop[0], cop_y_m=cop[1], knee_x_m=knee[0], knee_y_m=knee[1],
                M_Nm=M, M_Nm_kg=M / BM, F_PT_N=M / km.R_PT_M, F_PT_BW=M / km.R_PT_M / W, omega_ext_rad_s=om,
                power_W=M * om, n_planted=sum(bool(w.pole_contact[p][i]) for p in w.pole_contact
                                              if w.pole_contact[p] is not None))
    for k, v in vals.items():
        _add("worked_example", "Stairs", "Standard poles", k, v, f"Stairs_STD_R1, side video frame {i}, left leg")
    # one double-support frame of the same stance for the equilibrium share
    both = np.flatnonzero(w.contact["left"] & w.contact["right"])
    both = both[(both >= st[0]) & (both <= st[1])]
    if both.size:
        j = both[both.size // 2]
        cl, cr = km.cop_point(w, "left", 0.5)[j], km.cop_point(w, "right", 0.5)[j]
        dl, dr = abs(w.com[j, 0] - cl[0]), abs(w.com[j, 0] - cr[0])
        for k, v in dict(ds_time_s=w.t[j], ds_com_x_m=w.com[j, 0], ds_cop_left_x_m=cl[0], ds_cop_right_x_m=cr[0],
                         ds_dist_left_m=dl, ds_dist_right_m=dr, ds_share_left=dr / (dl + dr)).items():
            _add("worked_example", "Stairs", "Standard poles", k, v, f"double-support frame {j}")


def run():
    ROWS.clear()
    st = pd.read_csv(DATA_DIR / "stances.csv", low_memory=False)
    tr = pd.read_csv(DATA_DIR / "trial_results.csv")
    prim = me.primary_stances(st)
    force_balance(tr)
    dynamic_support(prim)
    com_outside_base()
    variant_range()
    protocol_vs_all(st, tr)
    speed(tr)
    separation(tr)
    ds_balance()
    worked_example()
    out = pd.DataFrame(ROWS)
    out.to_csv(DATA_DIR / "verification_checks.csv", index=False, float_format="%.4g")
    return out


if __name__ == "__main__":
    with pd.option_context("display.width", 220, "display.max_rows", 400, "display.max_colwidth", 90):
        print(run())
