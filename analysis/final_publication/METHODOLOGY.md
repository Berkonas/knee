# Methodology

Every calculation below follows the same layout: **concept**, **purpose**, **equation**, **inputs** (measured or
assumed), **output**, **limits**, and a **worked example** with numbers from this data set. Code module names
are in brackets. Run everything with `python code/run_analysis.py` (about 2 minutes once pose tracking is
cached).

## 1. Data

- One participant (P01, 57 kg workbook mass, 63 kg on the test scale), right-side Delsys Trigno EMG
  (1926 Hz) on vastus medialis (VM), vastus lateralis (VL), biceps femoris (BF), triceps, biceps (medial and
  lateral), deltoid, upper trapezius, neck and a medial-knee sensor. Level walking on 2 Dec 2026; stairs and
  ramp on 4 Dec 2026.
- Side camera (30 fps) for all trials; front camera (60 fps) for stairs and ramp. Videos are read only for pose;
  no location metadata is read or stored.
- Conditions: no poles, standard, tall (+5 cm), short (−5 cm); 3 repetitions (4 for two conditions).
- Order: on the stairs and the ramp the no-pole trials were always recorded first; on level ground standard
  poles came first (`data/trial_order_check.csv`).

## 2. Video: pose, scale, events (video_analysis, knee_model.Window)

- **Concept.** 2D landmark positions from RTMPose (MediaPipe 33-point layout), tracked from a seed on the
  participant so that bystanders are ignored.
- **Purpose.** Joint angles, foot contacts, centre of mass and pole geometry.
- **Equation.** Scale s (m/px) = (L_thigh + L_shank) / median(|hip − knee| + |knee − ankle|) with L_thigh =
  0.405 m and L_shank = 0.30 m. Lab frame: x forward along the walking direction, y up.
- **Foot contact.** A foot is in contact while its heel or toe is stationary (speed < 0.2 × its 95th percentile,
  at least 0.12 s). On stairs a forefoot landing followed by heel lowering is merged into one contact.
- **Inputs.** Measured: video. Assumed: segment lengths for scaling.
- **Limits.** 2D sagittal projection; the far leg is partly hidden (on the stairs the camera sees the left side,
  so the left leg is the primary leg for kinematics and the model; ramp and level: right leg).
- **Worked example.** Stair descent, standard poles (IMG_1980, 24.9 s): left knee flexion 63°, left elbow
  flexion 77° (M01). Manual check of 18 foot contacts: median error 1 frame (33 ms) (T4).

### 2.1 Level-walking traverses (video_analysis.all_traverses)

Each level-walking video holds three repetitions of 3–6 room crossings. Every crossing is tracked separately and
trimmed by 0.5 s at both ends (turning). Standing and turning are excluded. A crossing counts as "poles in use"
only if the median elbow flexion exceeds 50°; the last crossing of three pole repetitions (walking back with the
poles carried, elbow 22–40°) is excluded. Only crossings with the right side towards the camera are used for the
right leg. Two crossings could not be scaled and are listed as not analysable (`data/traverses.csv`).

### 2.2 Front camera (front_view)

The front video is aligned to the side video by audio cross-correlation (all 28 front/side pairs agree with the phones'
clocks; two side videos have no front recording). It gives (1) a step count per descent, (2) pole-tip contact timing for both poles, (3) the share of time
with two, one or no poles planted, (4) lateral trunk lean (mid-hip → mid-shoulder line from the image vertical).
No 3D reconstruction or step width: the camera is not calibrated and the distance changes along the descent.
Level-walking front videos are not used: the participant walks diagonally across and away from that camera.

## 3. Knee kinematics by phase (mechanics.phase_kinematics)

Per stance of the primary leg: flexion at contact; loading-response peak (maximum in the first 40 % of stance);
peak in stance; flexion at the end of single support; peak in the following swing; peak flexion velocity in
stance (°/s); stance and double-support time. On level ground the stance maximum is reached at toe-off, so it is
reported as late-stance flexion, not as a loading peak. Trial value = median over stances.

## 4. EMG processing (emg_processing, emg_windows)

- **Concept.** Amplitude of the band-passed surface EMG in a defined window.
- **Equations.** Band-pass 20–450 Hz (Butterworth designed with order 4, applied forwards and backwards, so zero phase); clipped samples (±10 ms) removed.
  RMS = √(mean x²); ARV = mean |x|; iEMG = ARV × T (µV·s). iEMG per stride = ARV_task × stride time (video);
  iEMG per descent = ARV_task × descent time (video). Noise floor = 1st percentile of the 250 ms moving RMS.
- **Windows.** whole, movement (accelerometer), regular cycles, middle 50 %, task (first to last step from the
  video, at the sync offset ± its uncertainty), task with 10 or 30 Hz high-pass, and right-foot stance phases
  (only where the sync is moderate). The task window is the primary window because it covers the same physical
  task in every condition.
- **Normalisation.** None to MVC (T6). Amplitudes in µV within a session and ratios to the same-session
  no-pole mean.
- **Worked example (one trial).** Stairs_STD_R1, VM: task-window RMS 15.93 µV. Stride time from the video
  2.367 s; iEMG per stride = ARV × stride time = 17.74 µV·s (so ARV = 7.50 µV). Condition level: VM RMS no poles
  17.38 µV, standard poles 15.07 µV → 15.07 / 17.38 − 1 = −13.3 %. iEMG per stride 12.21 → 17.38 µV·s (+42.3 %):
  amplitude fell, but stride time rose by 75 % (1.28 → 2.23 s condition means), so the product rose.
- **Limits.** One electrode placement per session; BF clipped and VL silent in most 4 Dec files; no gastrocnemius
  channel in the walking exports; cross-talk not assessed. Co-activation (VM–BF) was not computed: BF is
  saturated in every stair and ramp file and there is no same-session BF reference for level walking.

## 5. Synchronisation (synchronization, flat_sync)

- **Stairs and ramp:** EMG movement onset, refined by thigh-rotation and foot-impact cross-correlation. Moderate
  (±0.05–0.1 s) where the methods agree (4 trials), otherwise low (±0.5 s).
- **Level walking:** the EMG file covers about 30 s of one repetition. The whole repetition's foot-impact train
  and thigh rotation are cross-correlated (masked to the tracked traverses). Per-traverse offsets agree within
  about 0.02 s, but the correlation peaks are ambiguous by one step period, so 11 of 12 are graded low (±0.5 s).
- **Use.** Whole-task EMG windows tolerate ±0.5 s (Fig 4B shows the effect); stance-phase EMG does not and is
  only shown for the moderate trials (M06).

## 6. Knee model (knee_model, mechanics)

- **Concept.** Quasi-static sagittal-plane estimate of the net knee extensor moment needed to hold the ground
  reaction force (GRF) under the stance foot. A **model estimate**, not a measured knee force.
- **Purpose.** Compare peak knee extensor demand, energy absorbed and angular impulse between conditions.
- **Inputs.** Measured from video: landmark geometry, foot-contact timing, pole direction and pole timing.
  Assumed: axial pole force (0, 5, 10, 15 % BW per planted pole; nominal 10 %), double-support load share, GRF
  direction, centre of pressure (COP), quasi-static support, body mass (57 kg), patellar-tendon moment arm
  (0.045 m) (Table T7).

### 6.1 Equations (per video frame of a stance of the analysed leg; x forward, y up, metres)

    W     = m g                                    whole-body weight (dynamic variant: m (g + a_COM,y))
    P_v   = Σ_planted poles F_pole u_y             vertical pole support; u = unit vector tip → grip
    V     = W − P_v                                load carried by the two feet together
    F_y   = s V                                    vertical GRF of the analysed foot; s = load share
    F_x   = F_y (x_COM − x_COP) / (y_COM − y_COP)  GRF directed through the COM (variant: F_x = 0)
    M     = (x_knee − x_COP) F_y + (y_COP − y_knee) F_x      knee extensor moment (+ = extensor)
    d     = M / |F|                                moment arm of the GRF about the knee
    F_PT  = M / r_PT,  r_PT = 0.045 m              equivalent patellar-tendon force (not a joint contact force)
    ω_ext = −dθ_flex/dt                            knee extension velocity (negative while the knee flexes)
    P     = M ω_ext                                knee power (negative = energy absorbed)
    E_abs = −∫ min(P, 0) dt  over the stance       energy absorbed at the knee (J)
    J     = ∫ max(M, 0) dt   over the stance       knee extensor angular impulse (N·m·s)

COP: stairs fixed at 50 % of the heel–toe distance; level and ramp move from 10 to 90 % over the stance
(variants: fixed 30 % and 70 %). Per stance: peak M, E_abs and J; trial value = median over the trial's stances;
values per kg body mass. Segment weights and inertia below the knee are omitted (they are small compared with
the GRF term in stance).

### 6.2 Load sharing in double support: the equilibrium (COM lever) rule

With both feet down there are four unknown GRF components (F_x, F_y under each foot) but only three
equilibrium equations in the plane, so the split is statically indeterminate. The model adds one physical
constraint: each GRF passes through the COM (Herr & Popovic, 2008). Moment balance about the COM is then
satisfied for any split, and the two remaining equations are

    vertical:     F_y,L + F_y,R = V
    horizontal:   F_y,L (x_COM − x_L)/h_L + F_y,R (x_COM − x_R)/h_R = 0      (h = height of the COM above each COP)

whose solution is F_y,L / F_y,R = (d_R / h_R) / (d_L / h_L) with d = |x_COM − x_COP|. The model uses the
equal-height form of this solution,

    s_L = d_R / (d_L + d_R),   s_R = d_L / (d_L + d_R),

which is the lever rule for two vertical supports: the foot nearer the COM carries more load, and
F_y,L d_L = F_y,R d_R. Consequences, checked in `data/verification_checks.csv`:

- Vertical balance (F_y,L + F_y,R + P_v = W) holds exactly by construction (quasi-statically).
- Horizontal balance holds exactly only when h_L = h_R. On the stairs the feet are on different steps, so the
  two horizontal components do not cancel exactly: the net horizontal foot force in double support is 1.4–2.0 %
  BW RMS (stairs) and 1.0–2.1 % BW (ramp) (check `ds_balance`).
- The COM lay between the two COPs in 99.4–100 % of stair double-support frames and 95–100 % on the ramp; outside
  that span the share is clipped to 0–1 (check `com_outside_base`).
- The pole is treated as a vertical support acting through the COM: its horizontal component (0.7–1.6 % BW at a
  10 % BW axial force; median |u_x| 0.07–0.16) and its moment about the COM are left out.
- Variants: linear and cosine hand-over in time (the TrailBuddy app default and a smoothed version) and full
  stance (the analysed leg carries all of V whenever its foot is down). None is a physical bound.

**Worked example, double support** (Stairs_STD_R1, frame 139, 24.03 s): x_COM = −2.480 m, left COP −2.408 m,
right COP −2.612 m → d_L = 0.072 m, d_R = 0.132 m → s_L = 0.132 / (0.072 + 0.132) = 0.65. The left (leading,
lower) foot carries 65 % of V. Check: 0.65 × 0.072 = 0.35 × 0.132 = 0.047.

### 6.3 Worked example, single support (M03; Stairs_STD_R1, frame 165, 24.90 s, left leg, knee flexion 63°)

All numbers are in `data/verification_checks.csv` (check `worked_example`).

1. Weight: W = 57 × 9.81 = 559.2 N. One pole planted: F_pole = 0.10 × 559.2 = 55.9 N, u_y = 0.996 →
   P_v = 55.7 N. V = 559.2 − 55.7 = 503.5 N.
2. Load share: single support → s = 1, F_y = 503.5 N.
3. Positions (m): COM (−2.283, 1.872), COP (−2.398, 1.117), knee (−2.205, 1.438).
   F_x = 503.5 × (−2.283 + 2.398) / (1.872 − 1.117) = 503.5 × 0.116 / 0.755 = 77.3 N; |F| = 509.4 N.
4. Moment: M = (−2.205 + 2.398) × 503.5 + (1.117 − 1.438) × 77.3 = 0.194 × 503.5 − 0.320 × 77.3
   = 97.5 − 24.7 = 72.8 N·m = 1.28 N·m/kg. Moment arm d = 72.8 / 509.4 = 0.143 m.
5. Patellar-tendon force: F_PT = 72.8 / 0.045 = 1617 N = 2.89 × BW.
6. Power: the knee was flexing at 203 °/s, ω_ext = −3.55 rad/s → P = 72.8 × (−3.55) = −258 W (absorbing).
7. Over this stance (23.37–25.40 s, 2.07 s, of which 1.37 s double support): peak M = 72.8 N·m (this frame),
   E_abs = 65.1 J (1.14 J/kg), J = 34.5 N·m·s (0.61 N·m·s/kg).
8. Trial value: median of the three stances' peaks (72.0, 72.8, 63.3 N·m) = 72.0 N·m = 1.262 N·m/kg.
9. Condition value: mean of the three standard-pole trials = 1.223 N·m/kg; no poles 1.445 N·m/kg →
   1.223 / 1.445 − 1 = −15.3 %.

Posture-only variant: the same with F_pole = 0 (P_v = 0, V = W): differences between conditions then come only
from posture and timing.

### 6.4 Force balance and the size of the residual

The quasi-static model sets the whole-body acceleration to zero. The real balance is ΣF = m a_COM. The video COM
acceleration (twice-differentiated, 30 fps) measures what is left out (single-support frames, no pole force,
`stances.csv` columns `fb_*`, medians of trials):

- **Vertical residual** m a_COM,y: 9–19 % BW RMS. Stairs: no poles 17.5 %, poles 8.7–10.3 %; ramp: 18.3 vs
  10.2–11.9 %; level 13.5–18.4 %. This is the dynamic part of the vertical GRF (in walking the vertical GRF
  normally oscillates by roughly ±10–30 % BW around body weight) plus differentiation noise. It is larger in the
  faster no-pole trials.
- **Horizontal residual** F_x − m a_COM,x: 8–15 % BW RMS with the GRF through the COM and 6–15 % with a vertical
  GRF; neither direction balances the video acceleration better.
- **Effect on the knee moment.** Vertical: including the acceleration (W = m(g + a_y), variant
  `support=dynamic`) raises the stair peak moment by 18–28 %, and the stair change becomes −13 to −27 % (nominal
  −15 to −30 %). Horizontal: the knee is 0.38–0.42 m above the COP in stance, so a horizontal-force error of
  1 % BW changes M by 0.01 × 9.81 × 0.39 ≈ 0.04 N·m/kg (about 3 % of the no-pole stair peak). The vertical-GRF
  variant (F_x = 0) bounds this: stair change −26 to −39 %.

### 6.5 Limits

No force plates and no instrumented poles; COP, load share, GRF direction and pole force are assumed; segment
inertia ignored; 2D. Absolute moments depend strongly on the assumptions (Fig10); the comparison between
conditions is the purpose of the model.

## 7. Upper-limb model (knee_model.arm_outcomes)

- **Equations.** Pole force F = F_pole u acts at the grip. Elbow moment from the pole M_el = |(r_grip − r_elbow)
  × F|; from the segment weights M_w = m_forearm+hand g × horizontal distance (Winter segment parameters). Same
  for the shoulder with the whole arm. Reported at a standard 10 % BW (56 N) per pole, so pole lengths are
  compared at equal force.
- **Worked example (M04, Stairs_STD_R1 frame 165).** Perpendicular distance from the elbow to the pole line
  0.198 m → 55.9 N × 0.198 m = 11.0 N·m, against 1.7 N·m from the forearm-and-hand weight; shoulder 0.188 m →
  10.5 N·m vs 1.9 N·m. Stance means over the pole-contact frames of this trial (right arm): elbow 7.9–8.6 N·m,
  shoulder 6.4–7.9 N·m.
- **Limits.** Assumed force; 2D; grip position estimated from the wrist.

## 8. Calibration (calibration, Fig01, Table T3)

- **One pole:** F = (standing reading − pushing reading) × 4.448 N/lb. Push 1: (139 − 122) lb × 4.448 = 75.6 N
  = 12.2 % of the 63.05 kg scale weight (618.5 N) or 13.5 % of 57 kg. Mean of three pushes 77 N (12.5 % / 13.8 %).
- **Two poles on the scale:** gross = reading × g; net = (reading − resting 2.47 kg) × g. Light 1: 7.00 kg →
  gross 68.7 N, net (7.00 − 2.47) × 9.81 = 44.4 N = 8.0 % BW (57 kg).
- Static pushes only; used to bracket the model's pole force (0–15 % BW per pole), not to estimate walking
  forces.

## 9. Statistics (summary)

- Per terrain and condition: n, mean, SD, coefficient of variation; difference and percentage difference from
  the no-pole mean; noise ratio (|difference| / pooled SD).
- **Separation k/n.** For each pole trial i of a terrain and an outcome y: if the mean change is negative,
  trial i counts when y_i < min(no-pole trials); if positive, when y_i > max(no-pole trials). k = number that
  count, n = number of pole trials. Per condition (e.g. 3/3) and pooled over the three lengths (e.g. 10/10).
  **Worked example:** stair peak moment, no-pole trials 1.398, 1.636, 1.300 N·m/kg → min 1.300. Pole trials:
  standard 1.262, 1.300 (1.3001 < 1.3005), 1.107; tall 1.185, 0.916, 1.186; short 1.168, 0.931, 1.044, 0.880 →
  all ten below → 10/10, with one effectively tied. As intuition only: if pole and no-pole trials came from the
  same distribution, any one pole trial would fall below all three no-pole trials with probability 1/4; trials
  here are not independent (same day, fixed order), so this is not a test.
- Key-finding classes (T1): clear, consistent, no change, mixed (definitions in the T1 caption).
- Within-terrain Spearman correlations between EMG and video or model outcomes (M05), leave-one-out over the
  no-pole trials, a trial-order check, the assumption sensitivity (Fig10) and the verification checks
  (`data/verification_checks.csv`). No p-values for condition effects, no minimal detectable change (three trials
  cannot estimate it), no trial excluded for being extreme.

## 10. What each number is: measurement, calculation, model, interpretation, claim

| Class | Definition | Examples in this study | How to word it |
|---|---|---|---|
| Direct experimental measurement | Read from one instrument without assumed forces | Cadence, descent time, double support, knee and elbow angles, knee flexion velocity (video); EMG RMS in µV (EMG); scale readings | "was", "fell", "rose" |
| Calculated experimental outcome | Measured quantities combined by a fixed formula | iEMG per stride and per descent (EMG × video time); ratios to no poles; k/n separation; % change; pole-force % BW from the scale | "was", with the formula stated once |
| Model-derived estimate | Needs assumed forces or distributions | Peak knee extensor moment, patellar-tendon force, knee power, energy absorbed, angular impulse, elbow and shoulder moments | "the model estimates", always with the assumption range (Fig10); never "measured knee force" |
| Scientific interpretation | Our explanation of the pattern | "Poles led to a slower, more supported descent"; "most of the modelled reduction comes from posture and timing"; "effort is redistributed to the arms" | "suggests", "is consistent with" |
| Potential marketing claim | A product statement derived from the above | See MARKETING_SUMMARY.md (supported / promising / inconclusive / not supported) | Only for this participant; no injury or population claims |
