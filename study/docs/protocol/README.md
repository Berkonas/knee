# Testing protocol (SOP) and equipment setup

This is the standard operating procedure for the TrailBuddy trekking-pole study. It replaces the **SOP** and
**Equipment & Setup** tabs that used to be in `TrailBuddy_Testing_SOP.xlsx`. The workbook now holds only the
participant data sheet (see [`study/README.md`](../../README.md)). EMG electrode sites and MVC tests are in
[emg-muscles.md](emg-muscles.md).

**Changes on 2026-12-01**
* The study now tests **one participant, P01**. Berk (P02) and Richard (P03) were removed from the
  workbook and from the design.
* The **baseline countermovement jumps** (old step 16 / workbook section 4) are **dropped**.
* The calibration model and the analysis summary moved out of the workbook into
  [`analysis/final_publication/code/calibration.py`](../../../analysis/final_publication/code/calibration.py).

---

## 1. Goal and study design

**Primary question.** Do trekking poles reduce knee loading in downhill walking and stair descent?

**Secondary questions.** Which pole length works best (standard, −5 cm, +5 cm)? Do pole pressure, placement and
timing shift effort from the knee to the arm and shoulder? The ten numbered research questions (RQ1–RQ10) are in
[`study/docs/research/research-questions.md`](../research/research-questions.md).

| Factor | Levels |
|---|---|
| Participant | 1 (P01) |
| Terrain | Flat walkway, downhill ramp, stairs |
| Pole condition | No poles, Standard, Standard −5 cm, Standard +5 cm |
| Repetitions | 3 per terrain × condition |
| **Main block** | 3 × 4 × 3 = **36 trials** |
| **Pressure-cue block** | Ramp, standard poles, cue Light / Medium / Strong (≈ 25 / 50 / 75 % body weight, practised on the scale) × 3 reps = **9 trials** |
| **Total** | **45 trials** |

* The no-poles and "natural" (standard poles, no cue) ramp trials of the main block are the comparison for the
  pressure-cue block.
* Trial order is randomised in blocks (terrain order and pole-condition order) to spread learning and fatigue.
  P01's run order is fixed in the trial log of the workbook (see section 6).
* **Video cannot measure force.** Knee and shoulder loads come from the TrailBuddy app's model with a stated
  pole-force assumption. The EMG pole-push calibration gives the participant's estimated pole load to use as that
  assumption.

Example trial row: `P01-RAMP-STD-LIGHT-R2` · Ramp · Standard · cue Light (25 % BW) · Alternating · front
`IMG_5609` / side `IMG_7496` · clap Y · EMG Y · 4.85 s → 1.24 m/s · ch1 VL 92.4 µV (31 % MVC) … · est. pole load
21 % BW · app outputs pasted after processing · Valid Y. *(Illustrative values, not data.)*

**Trial ID format.** `P01-<TERRAIN>-<COND>[-<CUE>]-R<rep>`, where COND is `NP` (no poles), `STD`, `M5` (−5 cm)
or `P5` (+5 cm), and CUE is `LIGHT`, `MEDIUM` or `STRONG` for the pressure-cue block. The app uses the same
information as `P01_C1_RAMP_T02` (C0 = no poles, C1 = standard, C2 = −5 cm, C3 = +5 cm).

---

## 2. Step-by-step procedure

Do the steps in order. Times are approximate. "Workbook §n" means section *n* of the participant (P01) tab.

| # | Phase | Step | Details / standard | Record in | Time (min) |
|---|---|---|---|---|---|
| 1 | Before test day | Check equipment | Charge both phones, the EMG system and spares; free ≥ 30 GB on each phone. Use the same pair of coloured poles throughout. Print this SOP and the trial order. | Section 3 below | 30 |
| 2 | Before test day | Camera settings | Both phones: 1080p, 60 fps, **HDR video OFF**, Formats → **Most Compatible** (H.264). Lock focus and exposure. Airplane mode. | Section 3 | 10 |
| 3 | Room setup | Measure terrains | Flat walkway length and tape marks; ramp length, drop and angle (inclinometer at 3 points); stair count, rise, run and width. | Section 3; workbook N5:P8 (distances) | 20 |
| 4 | Room setup | Place cameras | Side camera perpendicular to the walking line at hip height, whole body and poles in frame; front camera facing the descent. Film the 1 m scale stick in the walking plane. Make one test recording with a clap. | Section 3 | 20 |
| 5 | Room setup | Calibration station | Bathroom scale on a flat floor, stiff board on top, **tare with the board on**. | Section 3 | 5 |
| 6 | Participant | Consent and health screen | Explain the study and its risks. Sign consent. Screen for knee or shoulder pain or injury; if any, do not test. | Workbook §1 | 10 |
| 7 | Participant | Body measurements | Mass (no shoes), height, leg, thigh, shank, foot, upper arm, forearm, hand, shoulder and hip width. Measure each length twice and enter the mean. These are inputs the TrailBuddy app needs. | Workbook §1 | 15 |
| 8 | Participant | Set pole lengths | Standard: tip on the floor, forearm horizontal (elbow ≈ 90°). Mark −5 cm and +5 cm with tape on the pole. | Workbook §1 | 5 |
| 9 | EMG | Skin prep and electrodes | On the side that faces the side camera. Shave, abrade lightly, alcohol wipe, let dry. Place sensors per [emg-muscles.md](emg-muscles.md). Label each sensor. | Workbook §2 notes | 25 |
| 10 | EMG | Check signals | At rest: flat baseline. Quick contraction of each muscle: clear burst on the right channel. Tape and wrap so nothing swings. | Workbook §2 | 5 |
| 11 | EMG | Resting EMG | 5 s relaxed in each MVC test position. | Workbook §2 (resting RMS) | 5 |
| 12 | MVC | Leg MVCs (ch1–4) | Warm-up, then 3 × 5 s maximal per muscle, 60 s rest between trials, 2 min between muscles, verbal encouragement. Redo if the best two differ by > 10 %. | Workbook §2 | 20 |
| 13 | MVC | Arm MVCs (ch5–8) | Same protocol for triceps, upper trapezius, anterior deltoid, latissimus dorsi. | Workbook §2 | 20 |
| 14 | Calibration | Pole-push on the scale | Rest (0 %), then 25 / 50 / 75 % BW × 3 holds each, 3 s steady, 30 s rest. The participant watches the scale to learn what light / medium / strong feels like. Record the actual reading and EMG. | Workbook §3 | 15 |
| 15 | Calibration | Check the calibration fit | Run `analysis/final_publication/code/run_analysis.py`: arm muscles that rise monotonically with the cue are the (ordinal) indicators. Redo a level if a point is far off the line. | Script output | 5 |
| 16 | Trials | Familiarisation | 2–3 practice descents on each terrain, with and without poles. Not recorded. | – | 10 |
| 17 | Trials | Run each trial | 1) start EMG, 2) start both cameras, 3) one loud clap seen by both cameras and marked on the EMG, 4) say the trial ID aloud, 5) walk at a comfortable self-selected speed, no handrail, 6) stop the cameras, 7) fill the row (file names, time, valid). | Workbook §4 | – |
| 18 | Trials | Main block: 36 trials | Follow the run order: each terrain block, pole conditions in the listed order, 3 reps each. Change the pole length between conditions and check the mark. | Workbook §4 | 60 |
| 19 | Trials | Pressure-cue block: 9 trials | Straight after the ramp block, standard poles: Strong / Light / Medium × 3 reps in the listed order. Cue: "push about as hard as on the scale at light / medium / strong". | Workbook §4 | 15 |
| 20 | Trials | Rest and fatigue check | 1–2 min rest between conditions, 5 min between terrains. Ask about fatigue or pain; stop if there is pain. | Notes column | – |
| 21 | After | Remove sensors, back up | Copy all videos and EMG files to two places the same day. Rename videos to the "Rename files to" column. | Workbook §4 | 15 |
| 22 | After | EMG processing | `analysis/final_publication/code/run_analysis.py`: band-pass 20–450 Hz, RMS. Per trial, mean RMS over the descent (first to last foot contact). Enter it in the ch1–8 RMS columns. | Workbook §4 | – |
| 23 | After | TrailBuddy app | Import the session; check pairing and clap sync (flag doubtful ones). Enter body measurements and trial conditions. Use "Est. pole load (%BW)" as the scenario pole force. Copy the app outputs back into the trial log. | Workbook §4 | – |
| 24 | After | Review results | `analysis/final_publication/code/run_analysis.py` (all summaries, figures and tables). | `analysis/final_publication/` | – |

**Total per participant:** about 3 h 20 min from consent to backup (steps 6–21).

---

## 3. Equipment and setup

Fill these in once on test day, before the participant arrives. Values marked *to fill* were blank in the
workbook; please add them, because the Methods section needs them.

### Session

| Item | Value | Notes |
|---|---|---|
| Test date | MVC and calibration on 19–20 Nov 2026 (VL files 19 Nov, other EMG files 20 Nov); walking trials *to fill* | |
| Location | CREATE Lab (Vanderbilt) | |
| Roles | *to fill* | Lead / cue giver, EMG operator, camera + clap, recorder. Same people every session. |
| Room temperature | *to fill* °C | EMG amplitude is temperature sensitive; note it. |

### Terrains

| Item | Unit | How to measure |
|---|---|---|
| Flat: walkway length used for timing | m | Tape marks at start and end. Start walking 2 m before the first mark so speed is steady. |
| Flat: surface | – | |
| Ramp: length along the slope | m | Tape along the surface, top edge to bottom edge. |
| Ramp: height drop | m | Vertical distance top to bottom. |
| Ramp: angle (inclinometer / phone level) | ° | Measure at 3 points, enter the mean. |
| Ramp: angle from length and drop | ° | asin(drop / length). Should match the inclinometer within about 1°. |
| Ramp: surface | – | |
| Stairs: number of steps descended | steps | |
| Stairs: step rise | cm | Measure 3 steps, enter the mean. |
| Stairs: step run (tread depth) | cm | Measure 3 steps, enter the mean. |
| Stairs: width | cm | Is there room for the poles on either side? |
| Stairs: handrail | – | Participants must **not** use the handrail during trials. |
| Stairs: slope angle | ° | atan(rise / run). |

**Distances used for walking speed** (enter in workbook cells O6:O8): flat = walkway length; ramp = ramp length;
stairs = number of steps × run (horizontal distance). Speed = distance ÷ stopwatch descent time.

### Cameras (the app needs synchronised side and front video)

| Item | Value / rule |
|---|---|
| Side camera | iPhone 15 Pro Max in the 2026-11-16 pilot. Perpendicular to the walking direction; whole body and poles in frame for the full descent. Record distance from the walking line and lens height (about hip height). |
| Front camera | iPhone 11 Pro in the pilot. Facing the participant at the bottom of the descent, centred on the walking line. Record distance and lens height. |
| Frame rate | 60 fps (59.94) on both phones. Lock exposure and focus. |
| Resolution / format | 1080p on both. HDR video **off**, "Most Compatible" (H.264), so both files decode the same way. (The pilot side videos were 10-bit HEVC HDR; the app handles them, but H.264 is safer.) |
| Scale object | A 1 m stick or tape in the walking plane, filmed at the start. The app uses a measured scene distance to convert pixels to metres (best option). |
| Sync | One loud clap visible to both cameras at the start of every recording, then say the trial ID aloud. |

### Trekking poles

| Item | Rule |
|---|---|
| Model | Same pair for every trial (*model to fill*). |
| Colour | The app finds the poles by colour (default blue hue range). Avoid similar-coloured clothing or background. |
| Tips | Rubber tips indoors. |
| Standard length | Tip on the floor, forearm horizontal (elbow ≈ 90°). Rule-of-thumb check: ≈ 0.68 × height. −5 cm and +5 cm are set from the measured standard length. |

### EMG system

| Item | Value | Notes |
|---|---|---|
| System | Delsys Trigno (exports list "Trigno Mini sensor" channels) | Confirm the exact sensor model for the report. |
| EMG sampling rate | 1925.9 Hz (from the export header) | ≥ 1000 Hz required. |
| Accelerometer sampling rate | 148.1 Hz | Recorded on each sensor, not used yet. |
| Band-pass filter | 20–450 Hz | 4th-order zero-phase Butterworth in `analysis/final_publication/code/emg_processing.py`. |
| RMS window, trial means | 100 ms | Walking trials. |
| RMS window, MVC peak | 500 ms | MVC and resting values. |
| Electrodes | The SOP was written for gelled Ag/AgCl pairs (20 mm spacing) plus a reference electrode. Trigno sensors have built-in electrode bars and no separate reference lead. **Describe what was actually used** in the report. | |
| EMG ↔ video sync | Start EMG first, then the cameras, then clap. Mark an EMG event at the clap (trigger, or a sharp tap on a sensor, which shows on its accelerometer). | |

### Calibration and other equipment

| Item | Notes |
|---|---|
| Bathroom scale | Digital, 0.1 kg resolution preferred (*model to fill*). |
| Board on the scale | A stiff board spreads the pole-tip load and protects the scale. Tare (zero) the scale with the board on. |
| Body-mass scale | Can be the same scale, without the board. |
| Measuring tape / stadiometer, inclinometer or phone level app | |
| Consumables | Razor, abrasive gel or paper, alcohol wipes, electrode adhesive interfaces, tape / wrap, marker pen, stopwatch, trial cards, spare batteries. |

---

## 4. Pole-push calibration (bathroom scale)

**Purpose.** Teach the participant what "light", "medium" and "strong" pole pushes feel like, and relate arm EMG
to a known pole force so walking-trial EMG can be turned into an estimated pole load.

**Procedure.** Stand beside the scale in a descent-like posture, poles slightly ahead at standard length. The
scale is tared with the board on. Target reading (kg) = target %BW × body mass. Push both pole tips onto the
board, hold the target steady for 3 s while EMG records, and use the mean RMS of the steady middle 2 s. Rest 30 s
between holds. 25 / 50 / 75 % BW are the light / medium / strong cues used on the ramp.

**P01 results (entered 2026-12-01).** Raw kg and N readings are in the workbook (§3). Achieved load as % body weight:

| Level | Target (%BW) | Rep 1 | Rep 2 | Rep 3 | Mean achieved |
|---|---|---|---|---|---|
| Rest (hold poles, no push) | 0 % | 4 % | 5 % | 4 % | 4 % |
| Light | 25 % | 12 % | 15 % | 14 % | 14 % |
| Medium | 50 % | 32 % | 26 % | 28 % | 29 % |
| Strong | 75 % | 34 % | 42 % | 42 % | 40 % |

What this tells you for the report:
* The participant **could not reach the targets** above Light: Strong reached about 40 % BW instead of 75 %, and
  Medium about 29 % instead of 50 %. Report achieved, not target, loads.
* The ordering is consistent (Rest < Light < Medium < Strong in every rep), so the three cue levels are still
  distinct.
* Rest is not zero (≈ 4 % BW): holding the poles with the tips on the board transfers some arm weight.
* Rep-to-rep spread is a few % BW, which bounds how precisely a verbal cue can set pole force.
* The EMG RMS during the holds is not entered yet, so the EMG ↔ force fit (calibration model) cannot be computed.

---

## 5. Trial procedure details

* Walk at a comfortable, self-selected speed. No handrail.
* Familiarisation descents are not recorded.
* Change pole length between conditions and check the tape mark every time.
* Pressure-cue instruction: "Push about as hard as on the scale at light / medium / strong."
* Mark a trial **Valid = N** for a trip, a missed pole plant, a stop or a lost clap; note why in the Notes column,
  and redo it at the end of the block if time allows.

## 6. Run order for P01

| Runs | Block | Terrain | Pole condition (cue) |
|---|---|---|---|
| 1–3 | Main | Flat | Standard |
| 4–6 | Main | Flat | No poles |
| 7–9 | Main | Flat | Standard −5 cm |
| 10–12 | Main | Flat | Standard +5 cm |
| 13–15 | Main | Stairs | No poles |
| 16–18 | Main | Stairs | Standard +5 cm |
| 19–21 | Main | Stairs | Standard −5 cm |
| 22–24 | Main | Stairs | Standard |
| 25–27 | Main | Ramp | Standard −5 cm |
| 28–30 | Main | Ramp | Standard +5 cm |
| 31–33 | Main | Ramp | No poles |
| 34–36 | Main | Ramp | Standard |
| 37–39 | Pressure cue | Ramp | Standard (Strong) |
| 40–42 | Pressure cue | Ramp | Standard (Light) |
| 43–45 | Pressure cue | Ramp | Standard (Medium) |

## 7. After the session

1. Back up all videos and EMG files to two places the same day.
2. EMG: put the Delsys CSV exports in `analysis/results/emg/P01/P01_EMG_<date>/` and run `analysis/final_publication/code/run_analysis.py`.
3. Video: import the session into the TrailBuddy app (see [`app/docs/user-guide.md`](../../../app/docs/user-guide.md)),
   check pairing and sync, enter the body measurements and conditions, analyse, and copy the app outputs into the
   trial log.
4. The condition summaries come from the same run (`analysis/final_publication/tables/`).

## 8. Files

| What | Where |
|---|---|
| Participant data sheet (body measures, MVC, calibration, trial log) | `study/TrailBuddy_Testing_SOP.xlsx` (local only) |
| Original workbook before the 2026-12-01 cleanup | `study/archive/` (local only) |
| Raw EMG exports | `analysis/results/emg/P01/` (local only) |
| Videos | `study/videos/` (local only; contain GPS metadata) |
| Original protocol documents | [`study/docs/project/`](../project/) |
