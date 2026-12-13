# Results: trekking poles in level walking, stair descent and ramp descent (P01)

One participant (P01), right-side EMG, side and front video, no force plates and no instrumented poles. Three
terrains (level walking, stair descent, ramp descent) × four conditions (no poles; standard poles; tall, +5 cm;
short, −5 cm), three repetitions each (four for stairs-short and ramp-tall): 41 trials, 29 with poles.

## How to read the numbers

- **Value** = mean of the trials in a condition (trial value = median over that trial's analysed stances).
  Variability is the SD across trials and, where useful, the min–max of the trials.
- **Baseline** = the no-pole mean of the same terrain. **Change** = (pole mean / no-pole mean − 1) × 100 %.
  Ranges such as "−15 to −30 %" are the range over the three pole lengths.
- **k/n (separation).** For one outcome on one terrain, each pole trial is compared with the min–max range of
  the three no-pole trials. It counts (k) if it lies beyond that range on the side of the mean change (below the
  lowest no-pole trial for a reduction, above the highest for an increase). n is the number of pole trials (9 on
  level ground, 10 on the stairs and ramp). Example: stair peak knee moment, no-pole trials 1.300–1.636 N·m/kg;
  all ten pole trials are ≤ 1.300 N·m/kg → 10/10. k/n is a description of overlap, not a statistical test.
- **Evidence class.** *Measured*: read directly from video or EMG. *Calculated*: measured quantities combined
  (e.g. EMG × video time). *Model*: depends on assumed forces (quasi-static knee model; METHODOLOGY §6).
  *Interpretation*: our reading of the numbers. Model outputs are estimates, never measured knee forces.
- Sources: `data/condition_summary.csv` (every value below), `data/trial_results.csv` (per trial),
  `data/model_sensitivity.csv`, `data/verification_checks.csv`, Table T1, workbook `TrailBuddy_Final_Results.xlsx`.
- All statistics are descriptive. One person and three trials per condition do not allow inference to other
  people, and no p-values are given for condition effects.

## Summary for the report

With poles, P01 descended stairs and the ramp much more slowly, with longer double support and slower knee
flexion (Finding 1). On the stairs, a quasi-static knee model estimates a lower peak knee extensor demand with
every pole length (−15 to −30 %); the direction holds under ten alternative assumptions but the size does not
(−5 to −67 %) (Finding 2). Vastus medialis amplitude was lower on the stairs, but because each step took longer,
the cumulative activity per step and per descent rose (Finding 3). Arm and shoulder muscle amplitudes were 1.8–12 times
the no-pole level (condition means; Finding 4). On the ramp and on level ground no change in modelled peak knee demand can be claimed
(Finding 5), and no optimal pole length can be identified (Finding 6). Slower movement and pole support cannot
be separated in this data set, because no slow no-pole trials were recorded.

## Finding 1. The movement strategy changed: slower, more supported descent

Evidence class: **measured** (side video; front video for pole timing). Figures: **Fig02**, **Fig03**.

| Outcome | Terrain | No poles (mean ± SD) | With poles (range of condition means) | Change | k/n |
|---|---|---|---|---|---|
| Cadence (steps/min) | Level | 103.7 ± 7.9 | 89.3–89.7 | −13.6 to −13.9 % | 9/9 |
| | Stairs | 94.2 ± 6.1 | 53.9–57.9 | −38.6 to −42.8 % | 10/10 |
| | Ramp | 92.1 ± 4.8 | 65.4–68.3 | −25.8 to −29.0 % | 10/10 |
| Time to descend (s) | Stairs | 5.94 ± 0.39 | 8.66–8.87 | +45.7 to +49.2 % | 10/10 |
| | Ramp | 4.19 ± 0.04 | 5.38–5.64 | +28.4 to +34.7 % | 10/10 |
| Double support per stance (s) | Level | 0.36 ± 0.02 | 0.38 | +6 to +8 % | 5/9 |
| | Stairs | 0.31 ± 0.04 | 0.91–1.17 | +198 to +282 % | 10/10 |
| | Ramp | 0.32 ± 0.02 | 0.41–0.50 | +27 to +55 % | 10/10 |
| Peak knee flexion velocity in stance (°/s) | Level | 326 ± 11 | 275–282 | −13.5 to −15.7 % | 9/9 |
| | Stairs | 284 ± 27 | 203–217 | −23.5 to −28.3 % | 10/10 |
| | Ramp | 249 ± 49 | 129–153 | −38.5 to −48.2 % | 10/10 |
| Peak knee flexion in stance (°) | Stairs | 101.0 ± 1.1 | 99.3–100.0 | −1.0 to −1.6 % | 6/10 |
| | Ramp | 67.6 ± 6.2 | 56.8–64.3 | −4.8 to −16.0 % | 7/10 |
| Late-stance knee flexion (°) | Level | 44.7 ± 3.3 | 38.8–40.0 | −10.6 to −13.3 % | 7/9 |

Trial variability: coefficient of variation 1–10 % for cadence and descent time, up to 20 % for ramp no-pole
knee flexion velocity (one slow no-pole trial, 204 °/s). Front camera: both poles were on the ground together
for 8–21 % of the stair descent and 26–35 % of the ramp descent; lateral trunk sway was larger with poles
(stairs 5.0° → 6.5–7.6°, ramp 4.0° → 5.5–5.9°).

Assumptions: 2D sagittal video; foot contacts from landmark speed (median error 1 frame, Table T4); the stair
kinematics are from the left (near-camera) leg, the ramp and level kinematics from the right leg.

Interpretation: with poles P01 adopted a slower, more supported way of stepping down. On the stairs the knee
reached the same depth (about 100°) but more slowly; on the ramp it also bent less. This is the clearest result
of the study: every pole trial lies outside the no-pole range for cadence, descent time and knee flexion velocity
on every terrain.

*Report paragraph.* With poles, cadence fell by 39–43 % on the stairs and 26–29 % on the ramp, descent time rose
by 46–49 % and 28–35 %, and double support per step roughly tripled on the stairs. Peak knee flexion velocity fell
by 23–28 % on the stairs and 39–48 % on the ramp. Peak stair knee flexion did not change (about 100°). Every pole
trial lay outside the range of the no-pole trials for these measures.

## Finding 2. Stairs show the clearest potential reduction in peak knee extensor demand

Evidence class: **model** (inputs measured from video; pole force, load sharing, COP, GRF direction and
quasi-static support assumed). Figures: **Fig07** (nominal model), **Fig10** (all assumptions).

Nominal model: quasi-static, ground force directed through the centre of mass, double-support load shared by the
equilibrium rule, 10 % BW along each planted pole, 57 kg (METHODOLOGY §6).

| Stair descent outcome (per stance, model) | No poles (mean ± SD; trial range) | Standard | Tall | Short | k/n |
|---|---|---|---|---|---|
| Peak knee extensor moment (N·m/kg) | 1.445 ± 0.172 (1.300–1.636) | 1.223 (−15.3 %) | 1.096 (−24.2 %) | 1.006 (−30.4 %) | 10/10* |
| Same, pole force set to zero (posture and timing only) | 1.445 | 1.277 (−11.6 %) | 1.152 (−20.2 %) | 1.084 (−25.0 %) | 9/10 |
| Equivalent patellar-tendon force (× BW) | 3.27 ± 0.39 | 2.77 | 2.48 | 2.28 | 10/10* |
| Energy absorbed at the knee (J/kg) | 1.314 ± 0.063 | 1.041 (−20.8 %) | 1.026 (−21.9 %) | 0.893 (−32.1 %) | 10/10 |

\* The margin is very small: the highest pole trial (Stairs_STD_R2, 1.3001 N·m/kg) lies 0.0004 N·m/kg below the
lowest no-pole trial (Stairs_NP_R3, 1.3005 N·m/kg). Read this as "10/10, with one trial effectively tied".

Robustness (all from `data/model_sensitivity.csv` and `data/verification_checks.csv`):
- Across the ten modelling assumptions (Fig10) every one of the 30 stair condition × assumption values is a
  reduction: −4.6 % (COP at 70 % of foot length, standard poles) to −67.2 % (cosine hand-over, short poles).
- The most defensible subset for stair descent (equilibrium share; COP mid-foot or forefoot; static or dynamic
  support; either GRF direction; either body mass; untracked poles absent or planted) gives −4.6 to −38.6 %.
- Including vertical COM acceleration (W = m(g + a_y)) raises every moment by 18–28 % but leaves the reduction at
  −13 to −27 %. Leaving out any one no-pole trial gives −9 to −34 %. Body mass (57 or 63 kg) changes N·m values
  by 10.6 % and the % change by 0.0 points.
- The pole force itself adds only 3.7–5.4 percentage points (−15.3 vs −11.6 % etc.); most of the modelled
  reduction comes from posture and timing.

Assumptions that matter most: COP position (moves the result between −5 and −61 %), and the double-support load
share (time-based hand-over rules exaggerate the reduction in long pole double-support phases; full-stance
loading gives the smallest reduction, −5 to −12 %).

Supporting but independent measurement: stair VM amplitude was 11–17 % lower with poles (Finding 3). This points
the same way but is not a validation of the model (VERIFICATION §13.10).

Interpretation: on the stairs, with these assumptions, the peak knee extensor demand per step was lower with
poles. The direction is robust to every assumption tested; the size is not, and a value such as "15–30 %" must
always be quoted with its model range. Because pole support and slower movement occurred together (Finding 1),
the reduction cannot be attributed to the poles' force alone (VERIFICATION §13.8).

*Report paragraph.* A quasi-static knee model driven by the video kinematics estimated a 15–30 % lower peak knee
extensor moment and 21–32 % less energy absorbed at the knee per stair step with poles. With zero pole force the
reduction was still 12–25 %, so most of it came from the slower, more supported stepping pattern. All ten
alternative modelling assumptions gave a reduction, from 5 to 67 %; the model therefore supports a lower peak
demand on the stairs without fixing its size. These are model estimates, not measured knee forces.

## Finding 3. Average vastus medialis activity fell, but cumulative activity per descent rose

Evidence class: **measured** (RMS) and **calculated** (iEMG = EMG × video time). Figures: **Fig04**, **Fig05**.

| VM outcome | Terrain | No poles (mean ± SD) | With poles | Change | k/n |
|---|---|---|---|---|---|
| RMS amplitude, task window (µV) | Stairs | 17.4 ± 2.3 | 14.4–15.5 | −10.6 to −17.3 % | 7/10 |
| | Ramp | 16.2 ± 2.4 | 15.0–16.2 | −7.0 to +0.3 % | 1/10 |
| | Level | 4.79 ± 0.33 | 4.07–4.46 | −6.9 to −15.1 % | 8/9 |
| iEMG per stride (µV·s) | Stairs | 12.2 ± 2.6 | 17.0–17.4 | +39.1 to +42.3 % | 9/10 |
| | Ramp | 12.7 ± 1.6 | 16.4–18.0 | +28.9 to +41.5 % | 9/10 |
| | Level | 3.56 ± 0.20 | 3.52–3.78 | −1.2 to +6.1 % | 2/9 |
| iEMG per descent (µV·s) | Stairs | 56.6 ± 10.8 | 68.0–74.3 | +20.0 to +31.3 % | 5/10 |
| | Ramp | 41.1 ± 7.1 | 50.3–55.0 | +22.3 to +33.7 % | 8/10 |

Model counterpart (Fig07C): knee extensor angular impulse per stair stance 0.318 → 0.417–0.515 N·m·s/kg
(+31 to +62 %, 9/10), because stance lasted longer.

Window sensitivity (Fig04B): on the stairs every one of seven EMG analysis windows gives a reduction in RMS
(−7 to −24 %); on the ramp the sign depends on the window, so no ramp claim is made. %MVC is not reported: no MVC
is valid for the locomotion sessions (Table T6).

Assumptions: the task window covers the same physical task in every condition (sync ±0.05–0.5 s); amplitudes are
compared only within a session (electrodes re-applied between days).

Interpretation: poles lowered the *intensity* of quadriceps activity on the stairs (and on level ground), but
the muscle was active for longer, so the *total* activity per step and per descent rose. This is not the same as
more mechanical work: the model estimates less energy absorbed per stair stance while iEMG per stance rose
(VERIFICATION §13.11). "Less intense, for longer" is the accurate summary.

*Report paragraph.* On the stairs, vastus medialis amplitude was 11–17 % lower with poles (7 of 10 pole trials
below the lowest no-pole trial), and the direction held in every analysis window. Because each step took longer,
integrated activity was 39–42 % higher per step and 20–31 % higher per descent.

## Finding 4. Arm and shoulder recruitment rose substantially

Evidence class: **measured** (EMG, video elbow angle); arm moments are **model**. Figures: **Fig06**, **Fig08**.

| RMS (µV), condition means | Terrain | No poles | With poles | Ratio to no poles | k/n |
|---|---|---|---|---|---|
| Triceps brachii | Level | 3.1 ± 0.2 | 31.7–38.0 | ×10.1–12.1 | 9/9 |
| | Stairs | 4.2 ± 1.0 | 23.3–27.9 | ×5.6–6.7 | 10/10 |
| | Ramp | 2.8 ± 1.0 | 24.0–32.8 | ×8.5–11.7 | 10/10 |
| Biceps brachii (medial) | Level / Stairs / Ramp | 1.9 / 4.9 / 7.6 | 14.1–16.5 / 12.6–16.9 / 20.8–24.7 | ×7.3–8.5 / ×2.6–3.5 / ×2.7–3.2 | 29/29 |
| Deltoid | Level / Stairs / Ramp | 3.1 / 3.9 / 2.9 | 12.2–14.4 / 10.8–14.0 / 11.2–14.5 | ×3.9–4.6 / ×2.8–3.6 / ×3.9–5.0 | 29/29 |
| Upper trapezius | Level / Stairs / Ramp | 8.3 / 9.1 / 7.2 | 14.7–19.4 / 18.1–20.5 / 16.7–19.6 | ×1.8–2.3 / ×2.0–2.3 / ×2.3–2.7 | 29/29 |

Ratios of individual trials to the no-pole mean span ×1.6–14. Without poles the arm muscles were near their noise
floor (1–2 µV for triceps), so ratios are large partly by construction; Fig06 shows absolute µV with the noise
floor. Mean elbow flexion during stance rose from 17–26° to 81–104°. At a standard 10 % BW pole force, the pole
produces 8–12 N·m at the elbow and 7–14 N·m at the shoulder, against 1–2 N·m from the arm's own weight (Fig08,
M04).

Interpretation: using the poles recruited the elbow extensors, elbow flexors, deltoid and upper trapezius on every
terrain, every pole length and every trial. Poles redistribute effort towards the arms.

## Finding 5. Ramp and level-walking knee benefits are inconclusive

Evidence class: **model** (moment) and **measured** (EMG). Figures: **Fig07**, **Fig10**, **Fig04**, **Fig09**.

- **Ramp.** Peak knee moment 0.665 ± 0.166 N·m/kg (no-pole range 0.493–0.824) → 0.622–0.743 (−6.4 to +11.8 %,
  1/10). Posture only: +2.6 to +24.1 %. Across assumptions −36 to +12 %, and only 43 % of the 30
  condition × assumption values are reductions. Energy absorbed: tall −45 % (4/4), standard −5 %, short +13 %.
  VM RMS −7.0 to +0.3 % (1/10) with a window-dependent sign. The ramp no-pole trials vary widely (CV 25 %).
- **Level walking.** Peak knee moment 0.404 ± 0.015 → 0.356–0.464 (−11.9 to +14.9 %; the direction differs between pole lengths). Pole timing could be
  tracked in only 2 of 44 analysed level stances, so the level model is in effect posture-only. Energy absorbed
  fell 22–35 % (9/9) and VM RMS 7–15 % (8/9), but VM iEMG per stride did not change (−1 to +6 %).

Interpretation: no change in modelled peak knee load can be claimed on the ramp or level ground. The level
reduction in energy absorbed and VM intensity is real in these data but small in absolute terms (about
0.04–0.06 J/kg per stance) and not accompanied by a lower peak moment or lower cumulative VM activity.

## Finding 6. No optimal pole length can be established

Evidence class: **interpretation** of measured and model outcomes. Figures: **Fig08**, **Fig09**, **Fig10**.

- On the stairs the short poles show the largest modelled reduction (−30 % vs −15 % standard), but each terrain was
  recorded in one fixed order (stairs: no poles, standard, tall, short; ramp: no poles, short, standard, tall;
  level: standard, no poles, tall, short). Among the pole trials the modelled moment fell with trial order on the
  stairs (ρ = −0.73) and the ramp (ρ = −0.81) (`data/trial_order_check.csv`). Length and order are confounded.
- The pole-length ranking of the knee moment also changes with the assumption (Fig10).
- Arm EMG shows no consistent length ranking (triceps highest with standard poles on level ground, with tall poles
  on the ramp).
- One pole-length effect is consistent: elbow flexion during stance was tall > standard > short on every terrain
  (level 104 / 99 / 89°, stairs 93 / 91 / 86°, ramp 94 / 92 / 81°), although the recording order differed between
  terrains. Pole length changes arm posture.

Interpretation: ±5 cm of pole length changed elbow posture but did not produce a knee or muscle difference that
can be separated from practice, fatigue or recording order.

## Analysis populations: protocol-adherent vs all recorded pole-condition trials

The primary analysis uses only walking in which the poles were used as instructed (planted). On level ground,
3 of 46 analysed pole-condition traverses were walked with the poles carried (median elbow flexion 22–40°; the
walk back at the end of a repetition) and are excluded. All three were walked with the left side towards the
camera, so they were already outside the right-leg video analysis: cadence, knee velocity and modelled moment are
identical in both populations (`data/verification_checks.csv`, check `protocol_vs_all`). The EMG files cannot be
split by traverse at the same precision; using the whole EMG file (all recorded walking, carried traverses
included) changes level VM RMS from −6.9 / −15.1 / −11.8 % to −4.8 / −14.7 / −10.4 % (standard / tall / short)
and triceps from ×12.1 / ×10.9 / ×10.1 to ×12.2 / ×11.0 / ×10.1. No stair or ramp trial had carried poles.
Conclusions are the same in both populations.

## Calibration (Fig01, Table T3)

Evidence class: **measured** (bathroom scale). Standing on the scale and pushing one pole, P01 offloaded 77 N on
average (62–93 N over three pushes; 12.5 % of the 63 kg scale weight, 13.8 % of 57 kg). Pressing two poles onto
the scale at cued levels gave net 9.4 / 24.2 / 35.3 % BW (57 kg) for targets of 25 / 50 / 75 %, i.e. 37–48 % of
the target. These are static pushes; walking pole forces were not measured. The model's 10 % BW per pole lies
inside this range.

## Discussion paragraph (draft)

*Poles changed the descent strategy more than the knee's range of motion. On the stairs P01 stepped down more
slowly, with long double-support phases and slower knee flexion; the knee model estimates a lower peak knee
extensor demand and the vastus medialis amplitude was lower. Schwameder et al. (1999) reported 12–25 % lower knee
moments with poles on a 25° ramp, similar to the nominal stair estimate here; we did not find a reduction on our
ramp. Most of the modelled reduction came from posture and timing rather than from the force through the poles.
Because each step lasted longer, cumulative quadriceps activity per step and per descent increased, consistent
with the longer stance with poles reported by Willson et al. (2001). Poles therefore redistribute effort: a lower
modelled peak knee demand on stairs, more time under activation, and substantial arm and shoulder work. Because
no speed-matched no-pole trials were recorded, the effect of pole support cannot be separated from the effect of
moving more slowly.*
