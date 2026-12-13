# Verification record

What was checked, how, what was found and what changed. Dates: 6 Dec 2026.

## 1. Reproduction of the earlier numbers

The earlier VM results were reproduced from the raw CSVs before anything was changed: regular-cycle windows vs
task windows gave Flat −7.9 vs +0.4 %, Stairs −16.5 vs −13.3 %, Ramp −6.4 vs +0.2 %. The level-walking
discrepancy led to item 2.

## 2. Level-walking EMG windows were misplaced (fixed)

The earlier pipeline aligned the longest traverse of each level-walking repetition with the EMG movement onset.
The EMG files start at the start of each repetition, so the task windows were 5–30 s off (e.g. Flat_STD_R3:
offset 204.05 s before, 173.07 s now). Now every traverse is tracked and the whole repetition is cross-correlated
(foot impacts and thigh rotation; `flat_sync.py`). Per-traverse offsets agree within about 0.02 s; the peaks are
ambiguous by a step period, so 11 of 12 are graded ±0.5 s. Each 30 s EMG file covers only part of its
repetition (e.g. 2 of 4 traverses for Flat_STD_R1). Corrected level VM change: −7 to −15 % (was about 0 %).

## 3. Flat_STD_R3 elbow outlier (explained)

The 25° elbow value came from the last traverse, where the participant carried the poles back. The same happened
in Flat_TALL_R2 traverse 6 (40°) and Flat_SHORT_R2 traverse 6 (22°). Traverses with median elbow flexion ≤ 50°
in pole trials are now excluded as non-task walking.

## 4. Gait events (manual)

18 foot contacts in five stair and ramp windows were checked frame by frame against the side video (T4): median
error 1 frame (33 ms); 15/18 within 2 frames. The three larger errors are a forefoot landing followed by heel
lowering (stairs) and foot-flat marked after heel contact (ramp). Front-camera step counts agree with the side
view within ±1 step in 19 of 24 descents.

## 5. Task windows (visual)

All 13 stair windows run from the top landing to the floor; all 13 ramp windows from the top of the ramp to the
same exit point; all stair descents are step-over-step. Video step height ≈ 16 cm, consistent with the
staircase, which checks the scaling.

## 6. Pole contacts

Side view alone: pole timing known for 31/64 stair and 12/58 ramp stances (far pole often lost). Front view added
(both poles visible): 95 % (stairs) and 98 % (ramp) of primary-leg stances known. Where both views tracked the
tip, side and front agreed on contact in 97 % of pole-stances. Level walking: 2 % known (not resolvable). Unknown
timing is never treated as zero force or as full support: the model runs with it absent (nominal) and planted
(variant).

## 7. Knee model checks

- Load-share rules give very different sizes (stairs no-pole peak 1.44 N·m/kg equilibrium vs about 2.8 full
  stance). The equilibrium rule is primary; others are shown in Fig10.
- The single-support peak was dropped as primary: with poles the other foot lands earlier on the stairs, so the
  rise of the moment falls in double support and the single-support window is not comparable between conditions.
- A fixed mid-foot COP on level ground gave unrealistically small moments (0.17–0.25 N·m/kg); level and ramp now
  use heel-to-toe COP progression (0.36–0.47 N·m/kg).
- Force balance from video COM acceleration: quasi-static vertical error 9–19 % BW RMS; horizontal residual
  7–15 % BW with either GRF direction (COM-directed is not better than vertical here).
- Leave-one-out: removing any no-pole stair trial (including the highest, 1.64 N·m/kg) leaves −9 to −34 %.

## 8. MVC

The VM MVC (2 Dec, sensor 2) is 21–25 µV; during that test other sensors were most active, so it is not a
maximal VM contraction. The stairs and ramp (4 Dec) have no same-day MVC. The earlier 129 % "MVC" compared a
4 Dec stair envelope with this 2 Dec value. No MVC passes the reliability criteria (T6); %MVC is not used.

## 9. Trial order

No-pole trials were first on the stairs and ramp (level: standard poles first). No-pole cadence rose over its repetitions (stairs 88 → 95 →
100 steps/min), the opposite direction to the pole effect. Among pole trials the modelled stair moment fell
with order (ρ = −0.73), and so did the ramp moment (ρ = −0.81), so pole-length differences are not interpreted (`data/trial_order_check.csv`).

## 10. References

Each reference in REFERENCES.md was looked up (Europe PMC / publisher pages). Status per reference is given
there; numbers quoted in RESULTS are only from references marked verified.

## 11. Figures, privacy and files

- Every figure was opened and checked for overlapping text, Times New Roman, 600 dpi PNG, the colour scheme
  and that every plotted value comes from `data/`.
- M01 shows the participant with the face blurred; the front panel is cropped so that no bystander appears.
- Video location metadata is never read; `data/video_manifest.csv` holds creation times, camera and condition
  only.
- `data/`, the workbook and the M01 image stay out of the public repository unless the owner decides
  otherwise (`.gitignore`).

## 12. Independent check

A second, independent pass (6 Dec) recomputed every number in RESULTS.md and the README findings from the CSVs
in `data/`, spot-checked the other documents, re-derived the worked examples and reviewed the code for the knee
moment sign, the posture-only scenario, the EMG filter and amplitude definitions, and the energy integral.

- **Confirmed.** All RQ1–RQ6 numbers, the calibration, the model ranges (stairs −5 to −67 %, ramp −36 to +12 %),
  leave-one-out (−9 to −34 %), the trial-order ρ and the correlation table. Knee moment sign (+ = extensor) and
  the 0 % BW scenario (pole force exactly zero) are correct. Band-pass 20–450 Hz zero phase; RMS, ARV, iEMG and
  the noise floor as documented. Worked examples: 1.28 × 57 / 0.045 = 1621 N = 2.9 BW; 56 N × 0.198 m = 11 N·m.
- **Corrected after the check.**
  - Stride lengthening on stairs: 63–75 % (was 55–75 %).
  - Moderate synchronisation: four trials (was three).
  - Camera pairs: 28 front/side pairs, all consistent (was "30"; two side videos have no front recording).
  - No-pole stair moment range: 1.30–1.64 N·m/kg.
  - Arm-muscle range: ×1.6–14 (was ×2–14). Triceps noise floor: 1–2 µV (was "about 2").
  - Recording order: ramp was no poles, short, standard, tall (not the stair order). The ramp moment also fell
    with order (ρ = −0.81). Documents now give the order per terrain.
  - k/n: the definition now says that trials are counted on the side of the change.
  - Level walking: pole timing was known in under 17 % of stances, so the model there is in effect
    posture-only (not strictly zero pole force).
  - Stair VM amplitude: now reported with its separation (7/10) in RESULTS, README and MARKETING_SUMMARY.
  - p-values removed from the RESULTS and VERIFICATION text (they stay in the correlation CSV for reference).
  - Figure captions: a section reference, and a sentence that overstated "every rule" in Fig 7D.
- **Not an error.** The `arm_*` columns in `trial_results.csv` are filled for all 29 pole trials. They are empty
  for the no-pole trials by design, because there is no pole force.
- **Privacy.** No GPS or location data anywhere. The only video frame is M01. On the owner's instruction
  (6 Dec) the participant's name was then removed from every folder and file name, the code, the documents and
  the outputs; P01 is used throughout (§14).


## 13. Final scientific verification (6 Dec, owner's questions)

No substantial scientific error was found, so the analysis was not redesigned. One interpretation was corrected
(13.11, level-walking energy). Every number below is in `data/verification_checks.csv` (written by
`code/verification_checks.py`, run by `run_analysis.py`) or `data/model_sensitivity.csv`.

### 13.1 Derivation of the equilibrium load-sharing rule

Double support in 2D has four unknown GRF components and three equilibrium equations, so it is statically
indeterminate. Requiring each GRF to pass through the COM (Herr & Popovic, 2008) satisfies moment balance about
the COM for any split and leaves vertical balance (F_y,L + F_y,R = V) and horizontal balance
(Σ F_y,i (x_COM − x_i)/h_i = 0). Their solution is F_y,L/F_y,R = (d_R/h_R)/(d_L/h_L). The model uses the
equal-height form s_L = d_R/(d_L + d_R), i.e. the lever rule for two supports (full derivation and a worked
example: METHODOLOGY §6.2). The rule needs the COM to lie between the two COPs; it did in 99.4–100 % of stair and
95–100 % of ramp double-support frames.

### 13.2 Do the reaction forces satisfy force balance?

- **Vertical, quasi-static:** yes, exactly, by construction (F_y,L + F_y,R + P_v = W in every frame).
- **Horizontal, quasi-static:** almost. With unequal COM heights above the two feet (stairs) the two horizontal
  components do not cancel exactly: net 1.4–2.0 % BW RMS on the stairs and 1.0–2.1 % BW on the ramp in double
  support. The horizontal component of the pole force (0.7–1.6 % BW at 10 % BW axial force) is not included.
- **Dynamic (against the measured COM acceleration):** no, and by design. The quasi-static model ignores m a_COM.
  That difference is the residual in 13.3.

### 13.3 Source and size of the 9–19 % BW residual

The residual is the vertical inertial force m a_COM,y that a quasi-static model leaves out, computed from the
twice-differentiated video COM in single support with no pole force. Medians of trials: stairs 17.5 % BW RMS
without poles and 8.7–10.3 % with poles; ramp 18.3 vs 10.2–11.9 %; level 13.5–18.4 %. Two sources: (1) the real
dynamic part of the GRF (in walking the vertical GRF oscillates by roughly ±10–30 % BW about body weight, so
these magnitudes are physiological); (2) noise from differentiating 30 fps landmarks twice. They cannot be
separated without force plates. The horizontal residual (F_x − m a_COM,x) is 8–15 % BW with the GRF through the
COM and 6–15 % with a vertical GRF. The residual is about half as large in the slower pole trials on the stairs
and the ramp.

### 13.4 Effect of the residual on the knee moment

- Vertical: adding m a_y (variant `support=dynamic`) raises the stair peak moment by 18–28 % (median of trials)
  and leaves the stair change at −13.1 / −21.8 / −26.8 % (standard / tall / short; nominal −15.3 / −24.2 /
  −30.4 %). The pole trials gain slightly more than the no-pole trials on the stairs, so the reduction shrinks by
  2–4 points; on the ramp and level the no-pole trials gain more, so the reductions there grow.
- Horizontal: the knee lies 0.38–0.42 m above the COP during stance, so 1 % BW of horizontal-force error moves
  the moment by ≈ 0.04 N·m/kg (≈ 3 % of the no-pole stair peak). Setting F_x = 0 (variant `grf=vertical`) gives
  a stair change of −26 to −39 %.
- Conclusion: the residual changes the absolute moments by up to about a quarter, but not the direction of the
  stair change.

### 13.5 Does the stair reduction hold under physically reasonable assumptions?

Yes in direction. The stair change is a reduction in all 30 condition × assumption cells (−4.6 to −67.2 %). The
most defensible subset for stair descent (equilibrium share; COP mid-foot or forefoot, because the forefoot lands
first on a stair; static or dynamic support; either GRF direction; either body mass; untracked poles absent or
planted) gives −4.6 to −38.6 %. The most conservative load-sharing rule (full stance) gives −9.3 to −12.3 %
(−4.7 to −6.5 % with zero pole force). The smallest single value is −4.6 % (COP 70 %, standard poles).

### 13.6 Are the ten variants distinct and plausible?

| Variant | What changes | Distinct? | Plausible for stair descent? |
|---|---|---|---|
| Nominal | equilibrium share, GRF through COM, COP 50 %, static, 57 kg | reference | yes |
| Linear hand-over | load moves linearly in time from trailing to leading foot | yes | weak: in long pole double support it puts the trailing knee's deepest flexion at near-zero load |
| Cosine hand-over | same, smoothed | **no** – within 1–4 points of linear | weak, as linear |
| Full stance | analysed leg carries all of V whenever its foot is down | yes | no as a physical state (double counts load), useful as a conservative case |
| GRF vertical | F_x = 0 | yes | plausible bound |
| COP 30 % | COP nearer the heel | yes | unlikely on stairs (forefoot landing, heel often over the step edge) |
| COP 70 % | COP nearer the forefoot | yes | plausible |
| Dynamic support | W = m(g + a_y) | yes | plausible (more realistic than static, but noisy) |
| Body mass 63 kg | m = 63.05 kg | **no** for % change (0.0 points); N·m values ×1.106 | plausible, but not an independent assumption for comparisons |
| Untracked pole → planted | unknown pole timing treated as planted | partly: stairs standard −18.3 vs −15.4 %; tall and short identical, because pole timing was known in almost every stair stance | plausible |

So the ten rows hold about seven genuinely distinct assumptions for the % change, and two of them (time-based
hand-over) produce the largest reductions for a reason that is an artefact of the rule.

### 13.7 How to read "5 to 67 %"

It is a one-at-a-time sensitivity envelope, not a confidence interval: each value changes one assumption, the
values are not equally likely, and they are not independent of each other. The extreme reductions come from the
time-based hand-over rules (−36 to −67 %) and the heel COP (−40 to −61 %), the least plausible variants for
stairs. The robust statement is the direction (every value is a reduction); the size should be quoted as the
nominal −15 to −30 % with the defensible range −5 to −39 %, and never as a single number.

### 13.8 Protocol-adherent vs all recorded pole-condition trials

The primary analysis is protocol-adherent: only walking with the poles planted. On level ground 3 of 46 analysed
pole-condition traverses were carried-pole walking (elbow 22–40°) and are excluded. All three had the left side
to the camera and were already outside the right-leg video analysis, so the video and model results are identical
in both populations. EMG cannot be split by traverse precisely; the whole-file EMG (all recorded walking) gives
level VM RMS −4.8 / −14.7 / −10.4 % instead of −6.9 / −15.1 / −11.8 %, and triceps ×12.2 / ×11.0 / ×10.1 instead
of ×12.1 / ×10.9 / ×10.1. Stair and ramp trials contained no carried-pole walking. The exclusion does not change
any conclusion.

### 13.9 Body mass (57 kg workbook vs 63 kg scale)

Every modelled force scales with m (weight and pole force are both proportional to body mass), so N·m values and
patellar-tendon force in newtons rise by 10.6 % with 63 kg, while N·m/kg, × BW and every % change are unchanged
(largest difference 0.0 points on each terrain). The calibration % BW is reported for both masses. The
discrepancy affects absolute values only.

### 13.10 Knee angular velocity is not loading rate

Peak knee flexion velocity (°/s) is a kinematic measure: how fast the joint bends. Loading rate is the rate of
rise of a force or moment (N/s, N·m/s), e.g. of the vertical GRF after foot contact. Loading rate was not measured
(no force plates) and is not reported; the 30 fps model with assumed forces cannot resolve it. Slower knee flexion
is compatible with a lower loading rate, but it is not evidence of one.

### 13.11 More EMG activity is not more mechanical work

EMG amplitude reflects neural activation, not force or work, and depends on contraction velocity (eccentric
contractions need less activation per unit force), muscle length, co-activation and electrode conditions. iEMG
per descent is activation × time. On the stairs VM iEMG per stance rose (+39 to +42 %) while the modelled energy
absorbed at the knee per stance fell (−21 to −32 %): the muscle was activated for longer but, by the model,
absorbed less energy. The two measures answer different questions and both are reported.

Correction made here: energy absorbed equals −∫ M dθ over the flexion phases, so for the same moment–angle path it
does not depend on how fast the knee flexes. The earlier explanation that level-walking energy absorbed fell
"because the knee flexed more slowly" was wrong. The lower value (model) reflects a lower moment during the
flexion phases. RESULTS and the captions now say so.

### 13.12 Slower walking and the speed confound

With poles, cadence fell on every terrain and there is no overlap between the no-pole and pole cadence ranges
(stairs: no-pole minimum 87.8, pole maximum 61.5 steps/min; ramp 86.8 vs 72.7; level 97.3 vs 91.2). In the
quasi-static model speed acts only through posture and timing (longer double support, a different load share,
the COM position); inertial forces are left out, and they are larger in faster trials (13.3), so the static
model, if anything, understates the faster no-pole trials on the ramp and level. Within conditions, stance time
and the posture-only moment are only weakly related (condition-centred Spearman ρ = 0.40 stairs, −0.25 ramp,
0.29 level; n = 12–13). **The experiment cannot separate the effect of pole support from the effect of moving
more slowly**, because no speed-matched (slow) no-pole trials and no fast pole trials were recorded. Every pole
effect in this report is a combined "poles + the slower strategy they induced" effect. The fact that the
posture-only model already gives most of the stair reduction is consistent with the strategy, not the pole
force, doing most of the work, but it does not prove it.

### 13.13 Model–EMG agreement is not validation

Across stair trials VM RMS rises with the posture-only modelled moment (Spearman ρ = 0.70, n = 13; M05). This
shows that two different measures rank the trials similarly. It does not show that the model's moments are
correct: both depend on the same movement (slower descent, deeper support), which drives both without the
model's force assumptions being tested. A model with a wrong absolute scale, or a wrong COP, would show the same
correlation. M05 is therefore a methodology figure (a consistency check), not a result.

### 13.14 What "10/10" means

For one outcome on one terrain, each of the ten pole trials (3 standard, 3 tall, 4 short on the stairs) is
compared with the range of the three no-pole trials. It counts if it lies beyond that range on the side of the
mean change. For the stair peak moment the no-pole trials are 1.398, 1.636 and 1.300 N·m/kg and all ten pole
trials are at or below 1.300 N·m/kg, so 10/10. The margin of the closest trial (Stairs_STD_R2, 1.3001 vs 1.3005)
is 0.0004 N·m/kg, far below the model's precision, so 9/10 would be an equally fair reading. The same count for
energy absorbed is 10/10 with a clear margin (highest pole trial 1.118 vs lowest no-pole 1.268 J/kg). k/n is a
description of overlap for three reference trials, not a significance test (METHODOLOGY §9).

## 14. Repository cleanup and privacy (6 Dec)

- **Participant name → P01.** Raw-data folders and files renamed (renames only, contents untouched):
  the video folder and the EMG folder named after the participant are now `analysis/P01_Videos/` and
  `analysis/results/emg/P01/`, with session folders `P01_EMG_<date>` and EMG files `P01_<test>.csv` (138 renames). Code, documents, outputs and the
  tracked repository documents (README, CHANGELOG, analysis/, study/ READMEs, protocol, report guide) now use P01;
  section-author tags carrying the name were removed from the report guide. Every result CSV is byte-identical to
  the refined 6 Dec run apart from file names inside path columns.
- **Raw data intact.** All 196 remaining raw files were checked before and after the renames (SHA-256 for EMG, text
  and EMGworks files; size and modification time for the 58 videos): no change. The workbook tab that carries the
  participant's name is inside the original workbook (`study/TrailBuddy_Testing_SOP.xlsx`, not tracked); it was
  not modified, and the code selects the participant tab by position.
- **Duplicate video.** `IMG_1985 (1).mov` had decoded video and audio streams identical to `IMG_1985.mov` (MD5 of
  the decoded video and of the audio packets; same duration 41.56 s; 28 bytes of container metadata differ). The
  copy was deleted; the original is intact.
- **`study/archive`** held one superseded file (136 KB) and no unique data; deleted. No other archive folder exists.
- **Superseded outputs.** The previous `final_publication` (old scripts `figures.py`, `tables.py`,
  `methodology_figures.py`, `biomechanical_model.py` etc., old CSVs and figures, `.ruff_cache`) was replaced by
  this version; pose caches were replaced by the complete set (adds front-camera and per-traverse tracks).
- **Git history (not rewritten).** 28 commits. The participant's first name appears in earlier versions of 16
  tracked text files (READMEs, the protocol and report guide, CHANGELOG, and the docstrings and folder constants
  of the deleted scripts `analysis/emg_processing.py`, `analysis/make_figures.py`,
  `analysis/legacy/workbook_analysis.py`), first in commits 82822e4 and 93382a0, both already on `origin/main`
  (public). No raw EMG, video, workbook or pose data were ever committed; the only binary files in history are the
  app icon and the protocol PDF/DOCX. No birth date, contact details or location data were found. Removing the
  name from history would need a history rewrite and a force-push, which needs the owner's approval.
