# Report guide: TrailBuddy trekking-pole study

This is **not the report**. It is the reference sheet for writing it: for each section, what to cover, which of our
data, figures and files support it, the method details to quote, and the traps to avoid. Everything links to the
file in this repository that holds the detail.

**Deadline: sections 1–5 by Friday 12/4.**

| Short outline (owner) | Detailed outline sections | Guide section |
|---|---|---|
| 1 Executive Summary (**Richard**) | 1 | [§1](#1-executive-summary--richard) |
| 2 Problem Statement (**Richard**): design goals, what we want to prove | 2.1–2.4 | [§2](#2-problem-statement--introduction--richard) |
| 3 Background & Prior Work: biomechanical rationale, each muscle group | 3.1–3.5 | [§3](#3-background-and-prior-work) |
| 4 Research Question & Motivation (**Berk**) | 2.3–2.4 | [§4](#4-research-question-and-motivation--berk) |
| 5 Methodology (**Berk**): protocol, data analysis | 4.1–4.6 and 5.1–5.7 | [§5](#5-methodology--berk) |
| 6 Results | 6.1–6.6 | [§6](#6-results) |
| 7 Discussion | 7.1–7.6 | [§7](#7-discussion) |
| 8 Assumptions | 5.6, 7.5 | [§8](#8-assumptions) |
| 9 Marketing Claims / R&D recs | 8.1–8.5, 9.1–9.4 | [§9](#9-marketing-claims-and-rd-recommendations) |
| 10 Conclusion | 10 | [§10](#10-conclusion) |
| 11 Appendix: GitHub, full data, terminology, concept map | 12.1–12.4 | [§11](#11-appendix) |
| 12 References | 11 | [§12](#12-references) |

The short outline is the one we write to; the detailed outline lists what the grader expects inside each part.

---

## 0. Before you write: what data we actually have (as of 12/1)

Write the methods as planned **and** say plainly what was collected. Do not describe results we do not have.

| Data | Status | Where |
|---|---|---|
| **Pilot video session**, CREATE Lab, 2026-11-16 | 23 recordings → 13 trials, 3 people (P01–P03), **stairs only**. Conditions were never assigned (`UNSET`) and body mass/height were not entered, so no loads were computed. Used to build and validate the app. | `study/videos/` and `study/app_studies/CREATE_2026-11-16` (local); [validation report](../../../app/docs/validation-report.md) |
| **EMG MVC tests, P01** (19–20 Nov) | 14 Delsys files, 11 with signal. MVCs for VL, gastrocnemius, triceps, anterior deltoid (+ 7 extra sites). **No upper-trapezius MVC** (empty exports). VM and BF not collected, LD skipped. | `analysis/results/emg/P01/` (local, not in Git); [emg-muscles.md §9](../protocol/emg-muscles.md#9-p01-mvc-results-and-data-quality-notes) |
| **Pole-push calibration, P01** | 12 holds (Rest, Light, Medium, Strong × 3), scale readings only. **Achieved 4 / 14 / 29 / 40 % BW** against targets 0 / 25 / 50 / 75 %. No EMG during holds entered yet. | Workbook §3; [protocol §4](../protocol/README.md#4-pole-push-calibration-bathroom-scale) |
| **Main study, P01: 45 walking trials** (3 terrains × 4 pole conditions × 3 reps + 9 pressure-cue) | Planned. Trial log rows exist with conditions and run order; **no walking-trial videos, EMG or app outputs are entered yet.** | Workbook §4; [protocol §6](../protocol/README.md#6-run-order-for-p01) |
| Body measurements P01 | Entered (mass, height, segment lengths). Measured standard pole length still blank. | Workbook §1 |

Design changes to state in Methods: the study went from 3 participants to **one (P01)**, and the baseline
countermovement jumps were **dropped**. With n = 1 every comparison is **within-participant across repeated
trials**; no population statistics.

**Golden rules for every section** (these come from the assignment brief, see
[assignment-summary.md](../project/assignment-summary.md)):
1. We act as TrailBuddy's internal R&D team. Our job is to check whether marketing claims are supported, not to sell.
2. The brief requires **at least one internal musculoskeletal estimate** (ours: quadriceps / patellar-tendon force
   from the knee extensor moment) and **at least one secondary effect elsewhere in the body** (ours: shoulder and
   elbow moments, arm and shoulder EMG).
3. Label every number by its source: *measured* (EMG, scale), *video estimate* (angles, timing), *model / scenario
   estimate* (moments and forces under a stated pole-force assumption).
4. Don't overclaim. "Lower estimated knee extensor moment under these conditions" is fine; "reduces knee pain",
   "prevents injury", "reduces fatigue" are not supported by anything we measure.

---

## 1. Executive Summary  (Richard)

**Purpose.** One page for a busy product manager: question, what we did, what we found, what it means for the
product and the claims, and how sure we are.

**Cover, in this order**
1. The business question: can TrailBuddy claim that its poles reduce knee load on descents, and at what arm/shoulder cost?
2. What we did in one or two sentences: one participant, flat / ramp / stairs, no poles vs three pole lengths, plus a
   pole-pressure cue block; two-phone video + biomechanical model for knee and shoulder loading; surface EMG of leg
   and arm muscles; bathroom-scale pole-force calibration.
3. Headline results with numbers and their uncertainty (fill in from §6 when available): % change in peak knee
   extensor moment and quadriceps force with poles per terrain; best pole length; change in shoulder moment and arm
   %MVC; the calibration finding (participant reached only ~40 % BW at the "strong" cue).
4. Claim verdicts in one line each (supported / partly supported / not supported / needs more testing), from §9.
5. Top limitations (n = 1, modelled not measured forces, 2D video) and the next test we recommend.

**Tips.** Write it last. No new information that is not in the body. No jargon without a gloss ("knee extensor
moment, the turning effort the thigh muscles must produce at the knee").

---

## 2. Problem Statement / Introduction  (Richard)

### 2.1 Product overview
* TrailBuddy trekking poles (fictional company for the class scenario). Adjustable length; we tested the
  participant's standard length (tip on the floor, elbow ≈ 90°) and ±5 cm. Rubber tips indoors.
* What a trekking pole does mechanically: a second and third point of contact. Force pushed down through the
  pole is force the legs no longer have to supply, and the pole lets the user lean or brace differently.
* Design goals to frame: reduce lower-limb (knee) loading on descents; keep arm and shoulder demand acceptable;
  be easy to set to the right length; work on stairs and slopes.

### 2.2 Problem statement and business motivation
* Downhill walking and stair descent load the knee more than level walking: the quadriceps must work
  eccentrically to stop the knee collapsing, so knee extensor moments and patellofemoral loads are high
  (stair descent ≈ 1.0–1.6 N·m/kg vs ≈ 0.6 N·m/kg in level walking; see [reference-ranges.md](../research/reference-ranges.md)).
* Knee discomfort on descents is a common hiker complaint and a selling point for poles. The company wants
  customer-facing claims ("reduces knee load by X %") that it can defend.
* The risk for the company: claims that the evidence does not support, or a hidden cost (shoulder/neck load).

### 2.3 Research objectives (what we want to prove / test)
1. Quantify the change in knee loading (peak knee extensor moment, quadriceps force, knee negative work) with
   poles vs without, on flat, ramp and stairs.
2. Find which pole length (standard, −5 cm, +5 cm) offloads the knee most.
3. Quantify the secondary effect on the arm and shoulder (shoulder and elbow moments; triceps, deltoid,
   trapezius %MVC).
4. Test whether pushing harder on the poles (light / medium / strong cue) gives more knee offloading and at what
   arm cost.

### 2.4 Research questions and hypotheses
Use the list in [§4](#4-research-question-and-motivation--berk). Hypotheses with literature backing:
* **H1:** poles reduce peak knee extensor moment on the ramp and stairs (expected 10–25 %, Schwameder 1999;
  Bohne & Abendroth-Smith 2007). Smaller effect on flat ground (Willson 2001: −7 to −10 % extensor impulse;
  Jensen 2011: no change in compression).
* **H2:** a longer pole (+5 cm) gives more support on descents (the pole reaches the lower ground sooner).
  This is our hypothesis to test, not an established finding; say so.
* **H3:** knee offloading comes with higher shoulder moment and arm EMG.
* **H4:** more pole pressure → lower knee moment, with diminishing returns as arm effort rises.

---

## 3. Background and Prior Work

Main sources: [docs/research/literature.md](../research/literature.md) (annotated bibliography with verified
numbers), [docs/research/reference-ranges.md](../research/reference-ranges.md) (normative values), and
[docs/protocol/emg-muscles.md §3](../protocol/emg-muscles.md#3-anatomy-and-role-of-each-muscle) (anatomy of each
muscle). Anything marked **VERIFY** there must be checked in the full text before you cite it.

### 3.1 Biomechanics of downhill walking / stair descent (biomechanical rationale)
* Descent is a **controlled fall**: each step lowers the body's centre of mass, and the stance leg absorbs
  energy. Muscles work **eccentrically** (active while lengthening), mainly the knee extensors.
* Stair descent: **forefoot contact first** (Riener 2002), ankle plantar flexors absorb energy at contact, then the
  knee flexes under load (peak knee flexion ≈ 83–105° depending on stair geometry: Lewis 2015; Riener 2002;
  Protopapadaki 2007).
* Peak knee extensor moment in stair descent ≈ **1.0–1.6 N·m/kg** (Zhang 2020 review; Lewis 2015 6.73 %BW·H ≈
  1.19 N·m/kg). Peak knee power absorption −2.1 to −5.5 W/kg (Zhang 2020).
* Steeper stairs or slopes raise joint power demands strongly and moments weakly (Riener 2002).

### 3.2 Knee joint loading
* The **knee extensor moment** is what the quadriceps must produce. Quadriceps (patellar-tendon) force ≈ moment ÷
  patellar-tendon moment arm (4.8–6 cm across 0–90° flexion: Krevolin 2004; Tsaopoulos 2009). Example: 1.2 N·m/kg
  × 60 kg ÷ 0.05 m = 1440 N ≈ 2.4 × body weight.
* That quadriceps force compresses the patella onto the femur (patellofemoral load) and adds to tibiofemoral
  compression. Co-contraction of hamstrings and gastrocnemius raises joint compression further.
* Cumulative load matters as well as the peak: report per-step angular impulse and load per metre descended
  (Miller 2014; Thorp 2006 for impulse).

### 3.3 Upper-extremity and shoulder loading
* Pole force acts at the hand. Holding a planted pole ahead of the body creates a **shoulder flexion moment**
  (anterior deltoid) and pushing down creates an **elbow extension** demand (triceps). Shrugging adds upper
  trapezius activity.
* Literature on shoulder cost of poles is thin; Hawke & Jensen (2020) review notes higher cardiovascular demand
  and upper-body muscle use. Say that the upper-body cost is less studied than the knee benefit.

### 3.4 Biomechanical effects of trekking poles (prior work)
| Study | Task | Main finding | Use it for |
|---|---|---|---|
| Schwameder et al. 1999, *J Sports Sci* 17:969 | 25° downhill ramp, 8 men | GRF, knee moment, tibiofemoral forces −12 to −25 %; VL EMG and quadriceps force fell but not significantly | Closest precedent; same 2D quasi-static approach |
| Bohne & Abendroth-Smith 2007, *MSSE* 39:177 | Downhill with 0–30 % BW packs, 15 men | Poles lowered ankle, knee, hip moments and knee power absorption at every load | Effect holds with a backpack |
| Willson et al. 2001, *MSSE* 33:142 | Level walking, 13 adults | Knee extensor impulse −7.3 % to −10.4 %; slower, longer stance | Small effect on flat |
| Jensen et al. 2011, *Scand J Med Sci Sports* 21:e195 | Level walking, measured pole force | No drop in knee compression even at 2.4× pole force | Counter-evidence; poles may help mainly on descents |
| Hawke & Jensen 2020, *Wilderness Environ Med* 31:482 | Review | Poles reduce lower-limb loading, raise cardiovascular demand | Intro framing |
| Bohne et al. 2010 (see reference-ranges) | Downhill pole forces | ≈ 0.5–0.6 N/kg (≈ 5–6 % BW) per pole | Typical pole force (our scenario default is 10 % BW) |

### 3.5 Influence of pole length and technique
* Little controlled evidence on length; most guidance is the elbow-90° rule (≈ 0.68 × height). Our ±5 cm test fills
  this gap; say so.
* Technique: alternating vs double-plant; plant timing relative to foot strike. The app classifies technique and
  times each plant (early / within ±0.1 s / late).

### "Introduction to each muscle group we are testing"
Copy-ready material for every muscle (origin, insertion, nerve, action, role in descent, expected change with
poles): [emg-muscles.md §3](../protocol/emg-muscles.md#3-anatomy-and-role-of-each-muscle). Organise it as:
1. Knee extensors (vastus lateralis, vastus medialis): the primary outcome.
2. Knee co-contractors (gastrocnemius, biceps femoris): why the model underestimates true knee load.
3. Arm and shoulder (triceps, anterior deltoid, upper trapezius, latissimus dorsi; extra: posterior deltoid,
   biceps): the secondary effect.
State which ones were actually recorded on P01 (table in emg-muscles.md §8).

---

## 4. Research Question and Motivation  (Berk)

**Main question.** Do TrailBuddy poles reduce knee loading during downhill and stair descent, which length is
best, and what does it cost the arm and shoulder?

The ten study questions ([research-questions.md](../research/research-questions.md)):

| # | Question | Main measure | Needs |
|---|---|---|---|
| RQ1 | Do poles reduce knee extensor demand? | Peak knee extensor moment (N·m/kg), quadriceps force | Body mass + pole-force assumption |
| RQ2 | Which pole length offloads most? | Same, by condition | Conditions C1–C3 |
| RQ3 | Does less knee demand mean more arm load? | Paired change: knee % vs shoulder N·m/kg; arm %MVC | Measured pole load for real evidence |
| RQ4 | On which terrain are poles most useful? | RQ1 per terrain | Flat / ramp / stairs |
| RQ5 | More pole force → less knee demand? | Correlation: pole load (EMG/scale) vs knee moment | Measured pole force; scenario force is circular |
| RQ6 | Does plant timing matter? | Correlation: plant timing vs knee moment | Pole tracking |
| RQ7 | Does quadriceps EMG follow the modelled load? | VL %MVC vs quadriceps force | EMG + MVC |
| RQ8 | Does shoulder demand raise arm EMG? | Triceps/deltoid %MVC vs shoulder moment | EMG + MVC |
| RQ9 | Does trunk lean change joint demands? | Trunk lean vs knee / shoulder moment | Video |
| RQ10 | Are changes repeatable? | Within-condition SD, CV, noise threshold | ≥ 2 reps per cell |

**Motivation points.** Knee load on descents is a real user problem and the main selling point; existing studies
are mostly ramps, few on stairs, almost none on length; the shoulder cost is under-reported; the company needs
evidence-graded claims. Pick 3–4 RQs as primary (RQ1, RQ2, RQ3, RQ4) and call the rest exploratory.

---

## 5. Methodology  (Berk)

Full step-by-step protocol: [docs/protocol/README.md](../protocol/README.md). App methods with every equation:
[docs/app/methods.md](../../../app/docs/methods.md), [docs/app/research-pipeline.md](../../../app/docs/research-pipeline.md) (written as
a methods section, reuse freely) and [docs/app/calculation-audit.md](../../../app/docs/calculation-audit.md).

### 4.1 Participants
* One healthy young adult (P01), no knee or shoulder injury, informed consent. Report sex, age, height, mass, BMI,
  dominance and pole experience from workbook §1 (**the age cell still says "19–20", fill in the exact age**).
  Keep body measurements out of the public repo.
* Earlier pilot (2026-11-16): three team members, stairs only, used for app development and validation.

### 4.2 Equipment and experimental setup
* Two smartphones on tripods: side view perpendicular to the walking line at hip height, front view at the bottom
  of the descent; 1080p, 59.94 fps. Pilot: iPhone 15 Pro Max (side), iPhone 11 Pro (front).
* Delsys Trigno wireless surface EMG, 1925.9 Hz.
* Digital bathroom scale with a board for pole-push calibration; tape, inclinometer, stopwatch, 1 m scale stick.
* Terrains: flat walkway, downhill ramp, stairs (fill the geometry: ramp angle, step rise/run, number of steps;
  [protocol §3](../protocol/README.md#3-equipment-and-setup)).
* TrailBuddy poles (same pair throughout), rubber tips.

### 4.3 Experimental conditions
* 4 pole conditions × 3 terrains × 3 reps = 36 trials, plus a 9-trial pressure-cue block on the ramp (light /
  medium / strong). Randomised block order ([protocol §6](../protocol/README.md#6-run-order-for-p01)).
* Pole lengths: standard (elbow 90°), −5 cm, +5 cm.

### 4.4 Experimental protocol
Consent and screening → body measurements → pole length → EMG sensor placement → resting EMG → MVCs (3 × 5 s,
60 s rest) → scale calibration (Rest, 25, 50, 75 % BW × 3) → familiarisation → trials (clap sync, trial ID spoken,
self-selected speed, no handrail) → rest 1–2 min between conditions, 5 min between terrains.

### 4.5 Data collection
* Video: front + side per trial; one clap seen and heard by both cameras and marked on the EMG.
* EMG: 8 planned channels (see [emg-muscles.md §2](../protocol/emg-muscles.md#2-the-eight-planned-channels));
  sensor map actually used in §8 there.
* Scale readings (kg) for the calibration; stopwatch descent time; trial log in the workbook.

### 4.6 Data processing
* **Video → kinematics** (TrailBuddy Analyzer, [research-pipeline.md](../../../app/docs/research-pipeline.md)): audio-based
  pairing and clap sync; YOLOX + RTMPose-x 2D keypoints (Halpe-26, incl. heels and toes); markerless pole
  detection; spike removal, gap fill ≤ 0.1 s, 6 Hz zero-lag Butterworth; joint angles; foot contacts (velocity
  threshold); pole plant timing.
* **EMG** ([analysis/final_publication/code/emg_processing.py](../../../analysis/final_publication/code/emg_processing.py)): DC removal, 20–450 Hz 4th-order
  zero-phase Butterworth, 500 ms moving RMS for MVC peaks, 100 ms RMS mean over the descent for trials, %MVC.
* **Calibration** ([analysis/final_publication/code/calibration.py](../../../analysis/final_publication/code/calibration.py)): linear fit
  %MVC vs pole force per muscle; inverse gives pole force from walking EMG.
* **Statistics:** n = 1, so mean ± SD of 3 reps per condition; change vs no poles; a change counts as "larger
  than noise" if |Δ| > 1.96·√(SD₁²/n₁ + SD₂²/n₂) (Hopkins 2000); Spearman ρ for correlations; no p-values.

### 5.1 Free-body diagrams
Draw two (the app's Biomechanics page shows the live version):
1. **Lower limb in stance**: foot force F at the centre of pressure (COP = heel + 0.5·(toe − heel)), directed toward
   the whole-body centre of mass; knee joint centre; quadriceps force through the patellar tendon with moment arm
   r = 5 cm; segment weights neglected below the knee (quasi-static).
2. **Arm on a planted pole**: pole force along the pole axis at the grip (between wrist and knuckles); forearm and
   upper-arm weights; elbow and shoulder joint reactions and net moments.
Show sign conventions (+ = extensor) and which forces are measured, modelled or assumed.

### 5.2 External force estimation
* Video cannot measure force. Support force F_s = m·g (quasi-static) or m·(g + a_COM).
* Pole vertical force F_pole,y is subtracted: F_foot = share·max(F_s − F_pole,y, 0); share ramps between legs in
  double support.
* Pole force: **scenario** (default 10 % BW per planted pole) or **participant-specific** from the scale / EMG
  calibration. Our calibration shows achieved loads of 14 / 29 / 40 % BW for light / medium / strong when pushing
  statically; walking values are likely lower (literature ≈ 5–6 % BW per pole).

### 5.3 Knee joint moment estimation
M_knee = (x_knee − x_COP)·F_y + (y_COP − y_knee)·F_x, reported as peak per stance, N·m/kg. With a measured ground
reaction force the app runs full 2D Newton–Euler inverse dynamics (foot, shank, thigh; Winter 2009).

### 5.4 Internal musculoskeletal loading estimation  ← the brief's required internal estimate
Quadriceps (patellar-tendon) force F_quad = max(M_knee, 0) / r, r = 5 cm (range 4–6 cm). It is a
net-moment-equivalent force: ignores co-contraction (so it underestimates), and it is **not** joint contact force.
Also: knee power P = M·ω, negative work (J/kg), extensor angular impulse (N·m·s/kg, per step and per metre descended).

### 5.5 Upper-extremity loading estimation  ← the brief's secondary effect
Quasi-static elbow and shoulder moments from the pole force at the grip plus segment weights (Winter anthropometry);
the same pole force drives the knee and arm models, so the load transfer is consistent. Arm EMG (%MVC) gives the
measured side.

### 5.6 Model assumptions and validation
List from [§8](#8-assumptions). Validation we have: automated tests vs hand calculations and a pendulum;
pole-tip error median 13 px (≈ 4 cm) vs 16 hand labels; keypoint jitter reduced 22–70 % with the tracked-crop
RTMPose; pilot knee moment 1.4–1.8 N·m/kg vs published 1.0–1.6 N·m/kg (at or above the top of the range). See
[validation-report.md](../../../app/docs/validation-report.md) and [known-issues.md](../../../app/docs/known-issues.md).

### 5.7 Sensitivity and uncertainty analysis
The app recomputes every scenario trial over a grid: support model (static, dynamic) × force direction (toward
COM, vertical) × COP position c ∈ {0.25, 0.5, 0.75} × pole force (0.5, 1, 1.5 ×) × moment arm r ∈ {4, 5, 6} cm, and
reports min–max. Example from the pilot: 1.42 N·m/kg (range 1.04–3.27). Also report: trial-to-trial SD and CV,
EMG MVC reliability (best-two difference), calibration rep spread (a few % BW).

---

## 6. Results

Planned figures (final versions in [analysis/final_publication/figures](../../../analysis/final_publication/figures)) and the
existing EMG outputs:

| Section | What to show | Figure / table | Source |
|---|---|---|---|
| 6.1 With vs without poles | Knee moment, quadriceps force, knee flexion, speed per terrain | Fig 3 | App Compare → *By condition*; `analysis/final_publication/data/` (local) |
| 6.2 Knee loading | Δ % vs no poles with the noise threshold | Fig 3 | same |
| 6.3 Pole length | Standard vs −5 vs +5 cm | Fig 3 | App Compare → *Pole length* |
| 6.4 Technique / pressure | Pressure-cue block: leg vs arm vs total %MVC, est. pole load; plant timing | Fig 5, Fig 8 | `B_pressure_cue_tradeoff.csv`, `D_correlations.csv` |
| 6.5 Arms and shoulders | Shoulder and elbow moments; triceps / deltoid %MVC; knee–shoulder trade-off | Fig 4 | App Compare → *Trade-off* |
| 6.6 Repeatability | SD and CV across 3 reps; MVC reliability | Table A col. SD; EMG Table 1 | |
| Methods results | EMG baselines | Table 1, Fig 1, Fig 2 | `analysis/results/emg/P01/` |
| Methods results | Scale calibration achieved vs target | Fig 6 / protocol §4 table | Workbook §3 |

Always give units, n per cell, mean ± SD, and the evidence label (measured / video / scenario).

## 7. Discussion

* **7.1 Interpretation:** did the knee moment fall, on which terrain, by how much relative to trial noise?
* **7.2 Literature:** compare your % change to Schwameder (−12 to −25 %), Bohne, Willson (−7 to −10 %), Jensen (no
  change on level ground). Compare absolute knee moments to 1.0–1.6 N·m/kg.
* **7.3 Trade-off:** knee benefit vs shoulder cost; total %MVC and the force-weighted index; is there a "sweet
  spot" cue level? Remember that in scenario mode the trade-off is built in by the assumed pole force; only EMG or a
  measured pole force is independent evidence.
* **7.4 Practical implications:** length setting advice, when poles help most (likely ramps/stairs), how hard to push.
* **7.5 Limitations:** n = 1; one session; modelled not measured forces; 2D projection (camera alignment); no force
  plate; COP and force direction assumed; quadriceps-only model ignores co-contraction; isometric MVCs; empty EMG
  exports (no trapezius MVC); MVC reliability > 10 % for VL and AD; possible AD/PD sensor swap; participant could
  not reach the 50 / 75 % BW targets; novice pole user; indoor terrain.
* **7.6 Generalisability:** one young, healthy, inexperienced female; results may differ for experienced hikers,
  older users, people with knee pain, outdoor trails, backpacks.

## 8. Assumptions

Collect them in one table (assumption · why · effect if wrong · how we checked):

1. Sagittal-plane (2D) motion; the side camera is perpendicular to the walking line.
2. Rigid segments; joint centres from pose keypoints; segment masses and COM locations from Winter (2009) / de Leva (1996).
3. Quasi-static support (inertia ignored) by default; dynamic option in the sensitivity grid.
4. Foot force acts at an assumed COP (mid-foot, c = 0.5) and points toward the whole-body COM.
5. Pole force: scenario 10 % BW per planted pole, or the participant's calibrated value; acts along the pole axis.
6. Patellar-tendon moment arm constant at 5 cm (4–6 cm range); quadriceps is the only knee extensor; no co-contraction.
7. Pole force on a static scale represents walking pole force (it does not; treat it as relative).
8. EMG amplitude is roughly linear with force over the calibration range; isometric MVC is a valid normaliser.
9. Trials within a condition are independent repeats; 1–2 min rest prevents fatigue carry-over.
10. Stopwatch distance ÷ time gives walking speed; the app speed uses a video scale (leg length or 1 m stick).
11. The scale reading with the board tared equals the summed vertical force of both pole tips.

## 9. Marketing Claims and R&D Recommendations

### 8.1 Candidate customer-facing claims (draft, preliminary)
| # | Claim | Evidence needed | Our evidence type |
|---|---|---|---|
| C1 | "TrailBuddy poles reduce knee load on downhill walking by up to X %." | Knee moment Δ on ramp/stairs larger than noise | Model (scenario) + VL EMG |
| C2 | "Correctly sized poles reduce knee load more." | Length comparison | Model |
| C3 | "Poles take load off your legs without overloading your shoulders." | Shoulder moment and arm %MVC | Model + EMG |
| C4 | "Most effective on stairs." | Terrain comparison | Model |
| C5 | "Push gently: light pressure gives most of the benefit." | Pressure-cue block | EMG + model |

### 8.2–8.4 For each claim write
Quantitative support (mean Δ ± SD, n), supporting and conflicting literature (§3.4 table), uncertainty (sensitivity
range, n = 1, scenario vs measured), and wording limits.

### 8.5 Verdict scale
**Supported** (consistent, larger than noise, agrees with literature) · **Partly supported / preliminary** ·
**Not supported** · **Needs more testing**. Words to avoid: "prevents injury", "reduces pain", "reduces fatigue",
"clinically proven", "for everyone".

### 9.1–9.4 R&D recommendations (fill from results)
* 9.1 Length and technique to recommend (and how to set it: elbow 90°).
* 9.2 Product ideas: length markings, grip that eases trapezius load, a pole-force indicator (our calibration shows
  users can't judge force well).
* 9.3 Next tests: more participants (≥ 10), instrumented poles (load cell), force plate or instrumented stair,
  outdoor trail, backpack load, experienced vs novice users.
* 9.4 Marketing readiness: which claims can go out now as "preliminary internal testing" and which wait.

## 10. Conclusion

Answer each primary RQ in one or two sentences, restate the claim verdicts, and the single most important next step.

## 11. Appendix

* **11.1 GitHub link:** https://github.com/Berkonas/knee (public; participant data are not in it).
* **11.2 Full data:** workbook `study/TrailBuddy_Testing_SOP.xlsx` (participant tab), EMG Table 1 and figures in
  `analysis/results/emg/P01/`, final analysis data in `analysis/final_publication/data/`, app exports per trial. Attach these
  as files with the report, not through GitHub.
* **11.3 Derivations:** equations in [methods.md](../../../app/docs/methods.md) and [calculation-audit.md](../../../app/docs/calculation-audit.md).
* **11.4 Code:** app (`app/src/trailbuddy`), EMG, video, model and figures
  (`analysis/final_publication/code/`). Versions are pinned in `app/uv.lock`.

### Terminology

| Term | Meaning |
|---|---|
| Knee extensor moment | Net turning effect at the knee that the knee extensors (quadriceps) must produce, N·m or N·m/kg |
| Internal vs external moment | External: from outside forces (ground, gravity); internal: the muscles' equal and opposite response |
| Quadriceps / patellar-tendon force | Knee moment ÷ moment arm; a muscle force estimate (N or × body weight) |
| Moment arm | Perpendicular distance from a joint centre to a force's line of action |
| Ground reaction force (GRF) | Force from the ground on the foot |
| Centre of pressure (COP) | Point where the GRF acts under the foot |
| Centre of mass (COM) | Mass-weighted average position of all segments |
| Inverse dynamics | Calculating joint moments from motion and external forces |
| Quasi-static | Inertia (mass × acceleration) neglected |
| Eccentric contraction | Muscle active while lengthening (braking) |
| Co-contraction | Opposing muscles active together, stiffening the joint |
| Negative work / power absorption | Energy absorbed by the joint's muscles (eccentric work) |
| Angular impulse | Moment integrated over time, a cumulative demand measure |
| Stance / swing; foot strike / toe-off | Foot on / off the ground; start / end of stance |
| Cadence | Steps per minute |
| Sagittal / frontal plane | Side view / front view plane of motion |
| %BW, ×BW | Force as a percentage / multiple of body weight |
| sEMG | Surface electromyography: electrical activity of muscle measured on the skin |
| MVC, %MVC | Maximal voluntary contraction; EMG normalised to it |
| RMS envelope | Root-mean-square of EMG in a moving window |
| Band-pass filter | Keeps a frequency band (here 20–450 Hz) |
| PCSA | Physiological cross-sectional area; proportional to a muscle's maximum force |
| SENIAM | European recommendations for EMG sensor placement |
| Pose estimation (RTMPose, YOLOX) | Neural networks that find body keypoints / people in video |
| Pole plant timing | Pole-tip contact time minus nearest foot strike |
| Scenario / video / measured | Evidence labels for every number |
| Noise threshold | Smallest change larger than trial-to-trial variation (1.96·√(SD₁²/n₁+SD₂²/n₂)) |

### Concept map

```mermaid
flowchart LR
  Q[Business question:<br/>can we claim poles reduce knee load?] --> D[Design: 1 participant,<br/>3 terrains × 4 pole conditions × 3 reps<br/>+ pressure-cue block]
  D --> V[Two-phone video]
  D --> E[Surface EMG<br/>leg + arm muscles]
  D --> S[Scale pole-push<br/>calibration]
  V --> K[App: 2D kinematics,<br/>events, pole timing]
  S --> PF[Pole force<br/>%BW]
  E --> M[%MVC]
  M --> PF
  K --> KM[Knee extensor moment]
  PF --> KM
  KM --> QF[Quadriceps force<br/>internal estimate]
  PF --> SM[Shoulder / elbow moments<br/>secondary effect]
  M --> X[EMG check of model<br/>RQ7, RQ8]
  QF --> R[Results by condition<br/>+ noise threshold]
  SM --> R
  X --> R
  R --> C[Claim verdicts +<br/>R&D recommendations]
```

## 12. References

Start from the verified list in [literature.md](../research/literature.md) (each DOI checked) and
[reference-ranges.md](../research/reference-ranges.md). Core set:

* Schwameder H. et al. (1999) *J Sports Sci* 17(12):969–978. doi:10.1080/026404199365362
* Bohne M., Abendroth-Smith J. (2007) *Med Sci Sports Exerc* 39(1):177–183. doi:10.1249/01.mss.0000240328.31276.fc
* Willson J. et al. (2001) *Med Sci Sports Exerc* 33(1):142–147. doi:10.1097/00005768-200101000-00021
* Jensen S.B. et al. (2011) *Scand J Med Sci Sports* 21(6):e195–e200. doi:10.1111/j.1600-0838.2010.01241.x
* Hawke A.L., Jensen R.L. (2020) *Wilderness Environ Med* 31(4):482–488. doi:10.1016/j.wem.2020.06.009
* Riener R. et al. (2002) *Gait Posture* 15(1):32–44. doi:10.1016/S0966-6362(01)00162-X
* Protopapadaki A. et al. (2007) *Clin Biomech* 22(2):203–210. doi:10.1016/j.clinbiomech.2006.09.010
* Krevolin J.L. et al. (2004) *J Biomech* 37(5):785–788. doi:10.1016/j.jbiomech.2003.09.010
* Tsaopoulos D.E. et al. (2009) *Eur J Appl Physiol* 105(5):809–814. doi:10.1007/s00421-008-0968-3
* Winter D.A. (2009) *Biomechanics and Motor Control of Human Movement*, 4th ed. Wiley.
* de Leva P. (1996) *J Biomech* 29(9):1223–1230.
* Hopkins W.G. (2000) *Sports Med* 30(1):1–15.
* Hermens H.J. et al. (2000) *J Electromyogr Kinesiol* 10:361–374 (SENIAM).
* Jiang T. et al. (2023) RTMPose, arXiv:2303.07399; Ge Z. et al. (2021) YOLOX, arXiv:2107.08430.
* Zhang et al. (2020) *Appl Bionics Biomech*, doi:10.1155/2020/7451683; Lewis et al. (2015) for stair-descent norms
  (full reference in reference-ranges.md).
