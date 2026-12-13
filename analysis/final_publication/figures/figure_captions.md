# Figure captions

Captions are kept outside the images. Every figure shows one participant (P01). Markers are trials: three per condition, four for two conditions. Horizontal bars are condition means and vertical lines show the trial range. Colours and markers are the same in every figure:

- no poles: grey circle;
- standard poles: blue square;
- tall poles (+5 cm): orange triangle;
- short poles (−5 cm): green inverted triangle.

"Change vs no poles" is relative to the mean of the no-pole trials on the same terrain. The statistics are descriptive. Nothing here is a hypothesis test.

## Results (figures/results/)

**Fig01_pole_force_calibration.png.** How much force the participant could put through the poles, measured on a bathroom scale while standing.

- (A) One pole, one hand, self-selected push. The drop in the scale reading was 77 N on average (62–93 N), which is 12.5 % of the standing scale weight (63.0 kg) or 13.8 % of the workbook mass (57 kg).
- (B) Two poles pressed onto the scale at three cued levels.
  - Grey circles: gross reading.
  - Blue squares: net push, after subtracting the 2.47 kg resting reading of the poles.
  - Black lines: targets.
  - She reached 37–48 % of each target: 9.4, 24.2 and 35.3 % BW net.

These are static pushes. Pole force during walking was not measured.

**Fig02_movement_strategy.png.** With poles the participant descended more slowly. Video measures, one value per trial.

- (A) Cadence: stairs −39 to −43 %, ramp −26 to −29 %, level −14 %.
- (B) Time from the first to the last step down: stairs +46 to +49 %, ramp +28 to +35 %. Level walking has no descent.
- (C) Peak knee flexion velocity in stance of the analysed leg: −14 to −48 % on every terrain.
- (D) Double-support time per stance: stairs about three times longer.

**Fig03_knee_kinematics.png.** Knee flexion of the leg nearest the side camera.

- (A–C) Mean curves over the stride, from foot contact to the next foot contact.
  - Grey band: range of the no-pole trials.
  - Short vertical ticks: mean toe-off.
  - Line styles separate the pole lengths (solid standard, dashed tall, dotted short).
- (D) Knee flexion in three phases:
  - loading response (the peak in the first 40 % of stance);
  - peak in stance;
  - peak in swing.
- Results by terrain:
  - On the stairs, peak flexion (about 100°) did not change with poles, but it was reached later in the stride.
  - On the ramp, stance and swing peaks fell by 5–16 %.

**Fig04_quadriceps_activity.png.** Vastus medialis (VM) amplitude.

- (A) RMS of the band-passed EMG over the task window, in µV. Each trial was compared only with trials of the same session and terrain. No MVC normalisation was used, because no MVC was reliable (T6).
- (B) Change vs no poles in the nominal task window (filled marker). The line shows the change when the window is shifted by ± the synchronisation uncertainty. Open markers show six alternative windows and filters (whole recording, movement only, whole cycles, middle 50 %, task with 10 or 30 Hz high-pass).
  - Stairs: every window gives a reduction (−7 to −24 %).
  - Ramp: the result depends on the window.

**Fig05_average_vs_cumulative_quadriceps.png.** Average versus cumulative quadriceps activity, as the change vs no poles for each pole trial (markers) and condition mean (bars).

- On the stairs, VM RMS fell (−11 to −17 %) but each stride lasted 63–75 % longer. VM activity summed over a stride (iEMG per stride) therefore rose by about 40 %, and summed over the whole descent by 20–31 %.
- The ramp shows the same pattern: RMS about unchanged, iEMG per stride +29 to +42 %.
- On level ground, iEMG per stride did not change.

So poles lowered the intensity but lengthened the time the quadriceps worked.

**Fig06_upper_extremity_activity.png.** Arm and shoulder muscles.

- (A–D) Task-window RMS in µV.
  - Dotted line: EMG noise floor, the 1st percentile of the 250 ms moving RMS.
  - Without poles, triceps, biceps and deltoid were close to the noise floor.
- (E–H) Ratio to the no-pole mean of the same terrain, on a log scale.
  - Triceps ×5–14.
  - Biceps (medial head) ×2–9.
  - Deltoid ×2–6.
  - Upper trapezius ×1.6–3.1.
  - (Trial ratios; condition-mean ratios are ×1.8–12, RESULTS Finding 4.)

Ratios against a near-noise baseline are large by construction. The absolute µV values in panels A–D are the safer comparison.

**Fig07_knee_mechanical_demand.png.** Knee extensor demand from the quasi-static model, nominal assumptions only (METHODOLOGY §6). These are model estimates, not measured knee forces. Nominal assumptions:

- the ground force passes through the centre of mass;
- body weight is shared between the feet by the equilibrium rule;
- each planted pole carries 10 % BW along its shaft;
- body mass is 57 kg.

Panels (one marker per trial, bar = condition mean, line = trial range):

- (A) Peak knee extensor moment per stance. The right axis gives the equivalent patellar-tendon force, using a 4.5 cm moment arm. Stairs 1.45 → 1.01–1.22 N·m/kg (−15 to −30 %).
- (B) Energy absorbed at the knee per stance (magnitude of the negative work, −∫M dθ over the flexion phases). Stairs −21 to −32 %; level −22 to −35 %; ramp mixed.
- (C) Knee extensor angular impulse per stance. It rises on the stairs (+31 to +62 %) because each stance lasts longer.

On level ground pole timing could be tracked in only 2 of 44 analysed stances, so the level results are in effect posture-only. How the stair change depends on each assumption is shown in Fig10.

**Fig08_pole_length_upper_limb.png.** Upper-limb posture and load with each pole length.

- (A) Mean right elbow flexion in stance: about 20° without poles and 81–104° with poles. Tall > standard > short on every terrain.
- (B) Mean right shoulder flexion in stance.
- (C, D) Elbow and shoulder moments produced by an assumed 10 % BW force along the right pole. Condition means are about 7–14 N·m, against 1–2 N·m from the weight of the arm segments (M04).

Each terrain was recorded in one fixed order (stairs: standard, tall, short; ramp: short, standard, tall; level: standard, tall, short). Elbow flexion follows pole length on every terrain despite the different orders; other length differences cannot be separated from practice.

**Fig09_knee_benefit_vs_arm_cost.png.** Knee benefit against arm cost, by terrain (A level, B stairs, C ramp).

- Left: change vs no poles in VM RMS, VM iEMG per stride and modelled peak knee moment.
  - Marker: condition mean.
  - Line, for EMG: range of the trials.
  - Line, for the moment: range over the four load-sharing rules at 10 % BW per pole (all ten assumptions: Fig10).
- Right: arm-muscle EMG as a ratio to no poles. Marker: mean; line: trial range.

On the stairs the knee side shows lower intensity and lower modelled peak load but more cumulative activity, while the arms work several times harder.

**Fig10_model_sensitivity.png.** Model uncertainty: change in modelled peak knee moment vs no poles under each of ten modelling assumptions, changed one at a time from the nominal model (shaded row), for each pole length and terrain (A level, B stairs, C ramp). Open markers: posture only (0 % BW). Filled markers: 10 % BW per planted pole. Rows:

- the load-sharing rule between the feet (equilibrium, linear, cosine, full stance);
- the ground-force direction (through the COM or vertical);
- the centre-of-pressure position (30 %, 50 or progressing, 70 % of foot length);
- dynamic body support m(g + a_COM);
- body mass 63 kg (does not change % values; shown for completeness);
- untracked pole timing treated as planted.

On the stairs every value is a reduction, from −5 to −67 %; the time-based hand-over rules and the heel COP give the largest reductions and are the least plausible for stair descent (VERIFICATION §13.6–13.7). On the ramp the sign depends on the assumption (−36 to +12 %). On level ground, −36 to +20 %. The direction of the stair result is robust; its size is not. Values: `data/model_sensitivity.csv`.

## Methodology (figures/methodology/)

**M01_video_measurement.png.** Video measurement: the same instant of a stair descent with standard poles, seen by both cameras.

- (A) Side camera, 30 fps.
- (B) Front camera, 60 fps, synchronised by audio cross-correlation.

What the overlays show:

- RTMPose landmarks, tracked from a seed placed on the participant. Orange marks the analysed side.
- Knee and elbow angles.
- The tracked pole shafts and tips (blue).

The participant's face is blurred. The front view is cropped to keep bystanders out of the frame. On the stairs the side camera sees the left leg; the EMG was on the right.

**M02_EMG_pipeline.png.** EMG processing on one stair descent with standard poles (Stairs_STD_R1). The left column is the vastus medialis (sensor 2) and the right column the triceps (sensor 6).

- (A, E) Raw signal.
- (B, F) Band-pass filtered: 20–450 Hz Butterworth (order-4 design), applied forwards and backwards (zero phase).
- (C, G) Rectified signal (grey) with the 6 Hz envelope (orange). Dotted line: noise floor.
- (D, H) Knee flexion from the video, shifted to EMG time.

Shading:

- Blue lines: task window, from the first to the last step down, converted to EMG time.
- Blue band: ± the synchronisation uncertainty.
- Grey: excluded standing, approach and walk-off.

**M03_knee_free_body_diagram.png.** Free-body diagram of the quasi-static knee model at one frame of a stair descent with standard poles. Black lines are the segment geometry measured from the video. Coloured dashed arrows are assumed forces:

- the ground reaction force, from an assumed mid-foot centre of pressure towards the whole-body centre of mass, with magnitude equal to the leg's share of body weight minus the vertical pole force;
- the pole force, 10 % BW along the shaft while the pole is planted.

The knee extensor moment is the ground-force magnitude times its perpendicular distance d from the knee: here d = 14.3 cm and M = 1.28 N·m/kg.

**M04_upper_limb_free_body_diagram.png.** Upper-limb free-body diagram at the same instant. An assumed 10 % BW (56 N) pole force acts at the hand along the shaft.

| Joint | Pole-force lever | Moment from the pole | Moment from segment weight (Winter segment parameters) |
|---|---|---|---|
| Elbow | 19.8 cm | 11.0 N·m | 1.7 N·m |
| Shoulder | 18.8 cm | 10.5 N·m | 1.9 N·m |

Even a modest pole force dominates the static load on the arm.

**M05_emg_video_agreement.png.** Consistency check between EMG and video or model measures, across trials. Each marker is a trial:

- colour: pole condition;
- shape: terrain (circles level, squares stairs, diamonds ramp).

The text gives Spearman ρ within each terrain. Pooling across terrains would mainly reflect terrain differences (`data/emg_video_correlations.csv`).

- (A) VM RMS vs peak knee flexion velocity: weak.
- (B) VM iEMG per stride vs stride time: stairs ρ = 0.79, ramp 0.81 (iEMG per stride contains stride time, so this is partly built in).
- (C) VM RMS vs the posture-only modelled peak moment: stairs ρ = 0.70 (n = 13). Agreement shows that the two measures rank the trials alike; it does not validate the model (VERIFICATION §13.13).
- (D) Triceps RMS vs right elbow flexion: ρ = 0.66–0.81, mostly pole vs no pole.

**M06_synchronised_EMG_video.png.** Synchronised EMG and video for the two trials with the best video–EMG synchronisation.

- (A, B) Stair descent without poles (± 0.06 s).
- (C–E) Ramp descent with standard poles (± 0.05 s).

Grey bands: right-foot stance from the video. VM bursts fall at the start of stance. Triceps bursts recur once per stride, while the poles are loaded. Most other trials are synchronised only to about ± 0.5 s, which is why EMG results use whole-task windows (T5).

## Presentation (figures/presentation/, 16:9)

**P1_pole_support.png.** Static pole support on the bathroom scale: about 14 % BW with one pole pushed naturally, and 9–35 % BW net with two poles at the cued levels. The dashed lines are the targets.

**P2_descent_strategy.png.** With poles the participant took fewer steps per minute and bent the knee more slowly, on every terrain. Bars are condition means; markers are trials.

**P3_quadriceps.png.** Vastus medialis with poles, as a change vs no poles.

- Intensity (RMS) was lower on the stairs.
- Total activity per descent (iEMG) was higher on both stairs and ramp, because the descent took longer.

**P4_arm_muscles.png.** Arm muscle activity with poles, as a ratio to no poles. Markers are all pole trials on all terrains; bars are geometric means:

| Muscle | Ratio to no poles |
|---|---|
| Triceps | ×9 |
| Biceps | ×4 |
| Deltoid | ×4 |
| Upper trapezius | ×2 |

**P5_knee_model.png.** Modelled peak knee moment vs no poles. Bars are the nominal model at 10 % BW per planted pole. Lines are the range over all ten model assumptions in Fig10.

- Stairs: lower under every assumption.
- Ramp and level: no clear change.
