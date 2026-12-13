"""Knee and upper-limb mechanical model (model-derived estimates, not measurements).

Sagittal-plane, quasi-static model of one leg's stance phase, written out in full here (it no longer calls the
TrailBuddy kinetics, so every assumption is visible in one place). Kinematics (landmark positions, knee angle,
foot contacts, pole geometry) come from the side video; forces are assumed.

Per video frame k of a stance phase of the analysed leg (lab frame: x forward, y up, metres):

    W            = m g                                     quasi-static whole-body support (N)
                   [alternative: m (g + a_COM,y), a_COM from the twice-differentiated video COM]
    P_v          = sum over planted poles of F_pole * u_y   vertical pole support; u = unit vector tip -> grip,
                                                            F_pole = assumed axial force per planted pole
    V            = W - P_v                                  leg-borne vertical load (both feet together)
    F_y          = s(t) V                                   analysed foot; s = load share (scenarios below)
    F_x          = F_y (x_COM - x_COP) / (y_COM - y_COP)    GRF line through the COM (Herr & Popovic, 2008)
                   [alternative: F_x = 0, vertical GRF]
    COP          = heel + c (toe - heel); stairs: c = 0.5 (fixed); level and ramp: c moves from 0.1 to 0.9 over
                   the stance (heel-to-toe roll-over)              [alternatives: fixed 0.3, 0.7]
    M_ext        = (x_knee - x_COP) F_y + (y_COP - y_knee) F_x
                                                            net internal knee extensor moment needed to balance
                                                            the foot force (segment weights/inertia omitted)
    d            = M_ext / |F|                              knee-to-GRF-line moment arm (geometry only)
    F_PT         = M_ext / r_PT                             equivalent patellar-tendon force, r_PT = 0.045 m
                                                            [0.035, 0.055 m]; not a contact force
    omega_ext    = -d(theta_flex)/dt                        knee extension velocity (rad/s)
    P            = M_ext omega_ext                          knee power (W); negative = energy absorption
    W_neg        = integral of min(P, 0) dt over the stance  negative knee work (J)
    J            = integral of max(M_ext, 0) dt over the stance  knee extensor angular impulse (N m s)

Load share s(t) of the analysed leg (single support: s = 1; swing: s = 0); in double support:
    "single support only"  outcomes taken only where one foot carries all leg-borne load (moment_ss_*); not
                           primary: with poles the other foot lands earlier on the stairs, so this window
                           covers a different part of the stance in pole and no-pole trials
    "linear"               linear hand-over from the trailing to the leading leg (TrailBuddy default)
    "smooth"               cosine hand-over, s = 0.5 (1 + cos(pi tau)) for the trailing leg, tau = 0..1
    "COM lever rule"       two vertical supports in static equilibrium about the COM:
                           s_R = |x_COM - x_COP,L| / (|x_COM - x_COP,R| + |x_COM - x_COP,L|)
    "full stance"          the analysed leg carries all leg-borne load whenever its foot is down
None of these is a physical bound; they are alternative assumptions. The primary (nominal) outcome uses the
COM lever rule over the whole stance; the other rules give the assumption range (mechanics.VARIANTS).

Pole contact timing, per pole and per stance of the analysed leg, is classified as
    "detected contact"     tip tracked in >= 50 % of the stance frames and a stationary-tip interval overlaps it
    "detected no contact"  tip tracked in >= 50 % of the stance frames and no contact overlaps it
    "... (front view)"     the same, but taken from the front camera because the side view lost that pole tip
                           (stairs and ramp; front_view.augment)
    "unknown"              tip tracked in < 50 % of the stance frames
Unknown timing is propagated: the outcome is computed with that pole absent ("unknown -> absent") and with that
pole planted throughout the stance ("unknown -> planted"); both values are kept.
"""
from __future__ import annotations

import sys
import warnings

import numpy as np
import pandas as pd

from config import APP_SRC

if str(APP_SRC) not in sys.path:
    sys.path.insert(0, str(APP_SRC))

from trailbuddy.core import dynamics as dyn  # noqa: E402
from trailbuddy.core import kinematics as kmod  # noqa: E402
from trailbuddy.core.anthropometry import WINTER, segment_mass  # noqa: E402
from trailbuddy.core.pole import pole_contacts  # noqa: E402

G = 9.81
R_PT_M = 0.045
R_PT_RANGE_M = (0.035, 0.055)
SHARES = ("linear", "smooth", "com_lever", "full")
POLE_PCT = (0.0, 5.0, 10.0, 15.0)
COP_FRACS = (0.3, 0.5, 0.7)


# --------------------------------------------------------------------------- kinematics of one window

class Window:
    """Kinematics, gait events and pole geometry of one analysed time window (both legs, both poles)."""

    def __init__(self, ps, poles, a, b, p):
        import video_analysis as va
        sub, tracks = va.sub_pose(ps, poles, a, b)
        self.scale = kmod.scale_from_height(sub, p.height_m, thigh_m=p.thigh_m, shank_m=p.shank_m)
        self.kin = kmod.compute(sub, self.scale, 6.0, 0.1, 0.5)
        self.gait = va.detect_gait_validated(self.kin, 0.2, 0.12)
        self.t = self.kin.t
        self.fs = self.kin.fs
        self.n = len(self.t)
        self.com = dyn.whole_body_com(self.kin)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            self.a_com = np.stack([np.gradient(np.gradient(self.com[:, c], 1 / self.fs), 1 / self.fs)
                                   for c in range(2)], axis=1)
        self.contact = {s: self._mask(self.gait.contacts.get(s, [])) for s in ("left", "right")}
        self.pole_tip, self.pole_dir, self.pole_contact, self.pole_cov = {}, {}, {}, {}
        for side, tr in tracks.items():
            tip = kmod.to_lab(tr.tip, sub.height, self.kin.direction, self.scale)
            grip = dyn.grip_point(self.kin, side)
            v = grip - tip
            nrm = np.linalg.norm(v, axis=1, keepdims=True)
            self.pole_tip[side] = tip
            self.pole_dir[side] = v / np.where(nrm > 0, nrm, np.nan)
            self.pole_cov[side] = np.isfinite(tr.tip[:, 0])
            ivs = pole_contacts(tr, 0.2, 0.12)
            self.pole_contact[side] = None if ivs is None else self._mask(ivs)

    def _mask(self, ivs):
        m = np.zeros(self.n, bool)
        for c in ivs:
            m[c.start_i:c.end_i + 1] = True
        return m

    def get(self, side, name):
        return self.kin.get(side, name)

    def stances(self, side):
        """Complete stance phases of ``side`` inside the window: (start index, end index)."""
        out = []
        for c in self.gait.contacts.get(side, []):
            if c.start_i > 0 and c.end_i < self.n - 1:
                out.append((c.start_i, c.end_i))
        return out


# --------------------------------------------------------------------------- centre of pressure

def cop_point(w: "Window", side: str, cop) -> np.ndarray:
    """COP on the foot (lab frame). cop = fraction heel(0) -> toe(1), or "progress": moves linearly from 10 % to
    90 % of the heel-toe distance over each stance phase of that foot (heel-to-toe roll-over, level and ramp)."""
    heel, toe = w.get(side, "heel"), w.get(side, "foot_index")
    if cop != "progress":
        return heel + float(cop) * (toe - heel)
    frac = np.full(w.n, 0.5)
    for c in w.gait.contacts.get(side, []):
        n = c.end_i - c.start_i + 1
        frac[c.start_i:c.end_i + 1] = 0.1 + 0.8 * np.linspace(0, 1, n)
    return heel + frac[:, None] * (toe - heel)


# --------------------------------------------------------------------------- load sharing

def load_share(w: Window, side: str, kind: str, cop_frac: float = 0.5) -> np.ndarray:
    other = "left" if side == "right" else "right"
    me, ot = w.contact[side], w.contact[other]
    s = np.where(me & ~ot, 1.0, np.where(ot & ~me, 0.0, np.nan))
    s[~me & ~ot] = np.nan
    both = me & ot
    if kind == "full":
        return np.where(me, 1.0, 0.0)
    if not both.any():
        return s
    if kind == "com_lever":
        cr = cop_point(w, side, cop_frac)
        cl = cop_point(w, other, cop_frac)
        dr, dl = np.abs(w.com[:, 0] - cr[:, 0]), np.abs(w.com[:, 0] - cl[:, 0])
        lev = dl / (dr + dl)
        s[both] = lev[both]
        return np.clip(s, 0, 1)
    edges = np.flatnonzero(np.diff(np.r_[0, both.astype(int), 0]))
    for a, b in zip(edges[::2], edges[1::2]):
        def start_of(ivs):
            st = [c.start_i for c in ivs if c.start_i <= a <= c.end_i]
            return st[0] if st else -1
        leading = start_of(w.gait.contacts.get(side, [])) > start_of(w.gait.contacts.get(other, []))
        tau = np.linspace(0, 1, b - a) if b - a > 1 else np.array([0.5])
        trail = 1 - tau if kind == "linear" else 0.5 * (1 + np.cos(np.pi * tau))
        s[a:b] = 1 - trail if leading else trail
    return s


# --------------------------------------------------------------------------- one stance

def pole_status(w: Window, i0: int, i1: int) -> dict:
    out = {}
    for side in ("left", "right"):
        if side not in w.pole_cov:
            out[side] = "not tracked"
            continue
        cov = w.pole_cov[side][i0:i1 + 1].mean()
        pc = w.pole_contact.get(side)
        src = getattr(w, "pole_source", {}).get(side)
        tag = "" if src is None or src[i0:i1 + 1].mean() < 0.5 else " (front view)"
        if cov < 0.5 or pc is None:
            out[side] = "unknown"
        elif pc[i0:i1 + 1].any():
            out[side] = "detected contact" + tag
        else:
            out[side] = "detected no contact" + tag
    return out


def pole_vertical(w: Window, i0: int, i1: int, force_n: float, unknown: str, status: dict) -> np.ndarray:
    """Vertical pole support (N) for frames i0..i1 for an assumed axial force per planted pole."""
    n = i1 - i0 + 1
    pv = np.zeros(n)
    if force_n <= 0:
        return pv
    for side, st in status.items():
        if st in ("not tracked",):
            continue
        u = w.pole_dir.get(side)
        uy = np.ones(n) if u is None else np.nan_to_num(u[i0:i1 + 1, 1], nan=np.nan)
        # where the pole direction is not tracked the median direction of this stance is used
        med = np.nanmedian(uy) if np.isfinite(uy).any() else 1.0
        uy = np.where(np.isfinite(uy), uy, med)
        uy = np.clip(uy, 0, 1)
        if st.startswith("detected contact"):
            m = w.pole_contact[side][i0:i1 + 1]
        elif st == "unknown":
            m = np.full(n, unknown == "planted")
        else:
            m = np.zeros(n, bool)
        pv += np.where(m, force_n * uy, 0.0)
    return pv


def stance_outcomes(w: Window, side: str, i0: int, i1: int, body_mass: float, pole_pct: float,
                    unknown: str = "absent", share: str = "linear", grf: str = "com", cop_frac: float = 0.5,
                    support: str = "static", r_pt: float = R_PT_M) -> dict:
    """Model outcomes for one stance phase [i0, i1] of ``side`` under one set of assumptions."""
    sl = slice(i0, i1 + 1)
    other = "left" if side == "right" else "right"
    W = body_mass * G if support == "static" else body_mass * (G + w.a_com[sl, 1])
    status = pole_status(w, i0, i1)
    pv = pole_vertical(w, i0, i1, pole_pct / 100 * body_mass * G, unknown, status)
    V = np.maximum(W - pv, 0.0)
    s = load_share(w, side, share, cop_frac)[sl]
    fy = s * V
    cop = cop_point(w, side, cop_frac)[sl]
    com = w.com[sl]
    if grf == "com":
        d = com - cop
        ok = np.isfinite(d).all(axis=1) & (d[:, 1] > 0.05)
        fx = np.where(ok, fy * d[:, 0] / np.where(ok, d[:, 1], 1.0), 0.0)
    else:
        fx = np.zeros_like(fy)
    knee = w.get(side, "knee")[sl]
    M = (knee[:, 0] - cop[:, 0]) * fy + (cop[:, 1] - knee[:, 1]) * fx
    Fmag = np.hypot(fx, fy)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        lever = np.where(Fmag > 1, M / Fmag, np.nan)
    kf = w.kin.angles[f"{side}_knee_flexion"]
    omega_ext = -np.gradient(np.radians(kf), 1 / w.fs)[sl]
    P = M * omega_ext
    t = w.t[sl]
    dt = 1 / w.fs
    ss = w.contact[side][sl] & ~w.contact[other][sl]          # single support of the analysed leg
    ds = w.contact[side][sl] & w.contact[other][sl]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        out = dict(
            stance_s=float(t[-1] - t[0] + dt), single_support_s=float(ss.sum() * dt),
            double_support_s=float(ds.sum() * dt),
            moment_peak_nm=float(np.nanmax(M)) if np.isfinite(M).any() else np.nan,
            moment_mean_nm=float(np.nanmean(M)) if np.isfinite(M).any() else np.nan,
            moment_ss_peak_nm=float(np.nanmax(M[ss])) if ss.any() and np.isfinite(M[ss]).any() else np.nan,
            moment_ss_mean_nm=float(np.nanmean(M[ss])) if ss.any() and np.isfinite(M[ss]).any() else np.nan,
            lever_ss_mean_m=float(np.nanmean(lever[ss])) if ss.any() else np.nan,
            lever_ss_at_peak_m=float(lever[ss][np.nanargmax(M[ss])]) if ss.any() and np.isfinite(M[ss]).any()
            else np.nan,
            knee_cop_dx_ss_mean_m=float(np.nanmean((knee[:, 0] - cop[:, 0])[ss])) if ss.any() else np.nan,
            impulse_nms=float(np.nansum(np.maximum(M, 0)) * dt),
            neg_work_j=float(np.nansum(np.minimum(P, 0)) * dt),
            power_abs_peak_w=float(-np.nanmin(P)) if np.isfinite(P).any() else np.nan,
            pt_force_peak_n=float(np.nanmax(M) / r_pt) if np.isfinite(M).any() else np.nan,
            pt_force_ss_peak_n=float(np.nanmax(M[ss]) / r_pt) if ss.any() and np.isfinite(M[ss]).any() else np.nan,
            pole_support_pct_bw=float(100 * np.mean(pv) / (body_mass * G)),
            pole_support_ss_pct_bw=float(100 * np.mean(pv[ss]) / (body_mass * G)) if ss.any() else np.nan,
            valid_frac=float(np.isfinite(M).mean()),
            pole_left=status["left"], pole_right=status["right"],
        )
    return out


def stance_series(w: Window, side: str, i0: int, i1: int, body_mass: float, pole_pct: float = 0.0,
                  share: str = "linear", grf: str = "com", cop_frac: float = 0.5, unknown: str = "absent") -> dict:
    """Frame-by-frame knee moment (N m/kg) of one stance, for curves and figures."""
    sl = slice(i0, i1 + 1)
    status = pole_status(w, i0, i1)
    pv = pole_vertical(w, i0, i1, pole_pct / 100 * body_mass * G, unknown, status)
    V = np.maximum(body_mass * G - pv, 0.0)
    fy = load_share(w, side, share, cop_frac)[sl] * V
    cop = cop_point(w, side, cop_frac)[sl]
    d = w.com[sl] - cop
    ok = np.isfinite(d).all(axis=1) & (d[:, 1] > 0.05)
    fx = np.where(ok, fy * d[:, 0] / np.where(ok, d[:, 1], 1.0), 0.0) if grf == "com" else 0 * fy
    knee = w.get(side, "knee")[sl]
    M = (knee[:, 0] - cop[:, 0]) * fy + (cop[:, 1] - knee[:, 1]) * fx
    return dict(t=w.t[sl] - w.t[i0], moment=M / body_mass, knee=w.kin.angles[f"{side}_knee_flexion"][sl])


# --------------------------------------------------------------------------- force balance check

def force_balance(w: Window, side: str, i0: int, i1: int, body_mass: float, cop_frac=0.5) -> dict:
    """Horizontal and vertical whole-body force balance in the single-support frames of one stance, with
    no pole force: compares the GRF implied by each direction assumption with m a_COM (video)."""
    sl = slice(i0, i1 + 1)
    other = "left" if side == "right" else "right"
    ss = (w.contact[side] & ~w.contact[other])[sl]
    if ss.sum() < 3:
        return {}
    bw = body_mass * G
    cop = cop_point(w, side, cop_frac)[sl][ss]
    com = w.com[sl][ss]
    ax, ay = w.a_com[sl][ss, 0], w.a_com[sl][ss, 1]
    fy = bw * np.ones(ss.sum())
    d = com - cop
    fx_com = fy * d[:, 0] / np.where(d[:, 1] > 0.05, d[:, 1], np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return dict(
            ss_frames=int(ss.sum()),
            ay_rms_g=float(np.sqrt(np.nanmean(ay ** 2)) / G),
            ay_peak_abs_g=float(np.nanmax(np.abs(ay)) / G),
            ax_rms_g=float(np.sqrt(np.nanmean(ax ** 2)) / G),
            fx_com_mean_pct_bw=float(100 * np.nanmean(fx_com) / bw),
            fx_com_rms_pct_bw=float(100 * np.sqrt(np.nanmean(fx_com ** 2)) / bw),
            resid_x_com_rms_pct_bw=float(100 * np.sqrt(np.nanmean((fx_com - body_mass * ax) ** 2)) / bw),
            resid_x_vertical_rms_pct_bw=float(100 * np.sqrt(np.nanmean((body_mass * ax) ** 2)) / bw),
            resid_y_static_rms_pct_bw=float(100 * np.sqrt(np.nanmean((body_mass * ay) ** 2)) / bw),
        )


# --------------------------------------------------------------------------- upper limb

def arm_outcomes(w: Window, arm: str, i0: int, i1: int, body_mass: float, force_n: float) -> dict:
    """Quasi-static elbow and shoulder moments of one arm while its pole is planted (or over the stance when the
    contact is unknown), split into the part due to the assumed pole force and the part due to the arm's own
    segment weights (Winter, 2009). Moments in N m; + = elbow extensor / shoulder flexor (internal)."""
    sl = slice(i0, i1 + 1)
    sh, el, wr = w.get(arm, "shoulder")[sl], w.get(arm, "elbow")[sl], w.get(arm, "wrist")[sl]
    grip = dyn.grip_point(w.kin, arm)[sl]
    u = w.pole_dir.get(arm)
    if u is None:
        return {}
    u = u[sl]
    med = np.nanmedian(u, axis=0) if np.isfinite(u).any() else np.array([0.0, 1.0])
    u = np.where(np.isfinite(u), u, med)
    pc = w.pole_contact.get(arm)
    cov = w.pole_cov[arm][sl].mean()
    planted = pc[sl] if (pc is not None and cov >= 0.5) else np.ones(i1 - i0 + 1, bool)
    f_hand = force_n * u                       # pole pushes the hand along the pole, from tip to grip
    cr = dyn.cross2
    m_el_pole = -cr(grip - el, f_hand)
    m_sh_pole = -cr(grip - sh, f_hand)
    w_fh = np.array([0.0, -segment_mass("forearm_hand", body_mass) * G])
    w_ua = np.array([0.0, -segment_mass("upper_arm", body_mass) * G])
    com_fh = el + WINTER["forearm_hand"].com_frac * (wr - el)
    com_ua = sh + WINTER["upper_arm"].com_frac * (el - sh)
    m_el_w = -cr(com_fh - el, np.broadcast_to(w_fh, com_fh.shape))
    m_sh_w = -(cr(com_fh - sh, np.broadcast_to(w_fh, com_fh.shape)) + cr(com_ua - sh, np.broadcast_to(w_ua, com_ua.shape)))
    open_sign = np.sign(cr(sh - el, wr - el))
    m_el_pole, m_el_w = m_el_pole * open_sign, m_el_w * open_sign
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        lever_el = np.abs(cr(grip - el, u))
        lever_sh = np.abs(cr(grip - sh, u))
        sel = planted & np.isfinite(m_el_pole)
        if not sel.any():
            return {}
        tot_el = np.abs(m_el_pole + m_el_w)[sel]
        tot_sh = np.abs(m_sh_pole + m_sh_w)[sel]
        return dict(arm=arm, pole_contact_basis="detected" if (pc is not None and cov >= 0.5) else "whole stance",
                    elbow_pole_lever_m=float(np.nanmedian(lever_el[sel])),
                    shoulder_pole_lever_m=float(np.nanmedian(lever_sh[sel])),
                    elbow_moment_pole_nm=float(np.nanmedian(np.abs(m_el_pole[sel]))),
                    elbow_moment_weight_nm=float(np.nanmedian(np.abs(m_el_w[sel]))),
                    elbow_moment_total_peak_nm=float(np.nanmax(tot_el)),
                    shoulder_moment_pole_nm=float(np.nanmedian(np.abs(m_sh_pole[sel]))),
                    shoulder_moment_weight_nm=float(np.nanmedian(np.abs(m_sh_w[sel]))),
                    shoulder_moment_total_peak_nm=float(np.nanmax(tot_sh)))
