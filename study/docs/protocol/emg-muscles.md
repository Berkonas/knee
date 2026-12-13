# EMG muscles: what we record, where the sensors go, and how each muscle is normalised

This replaces the **EMG Muscles** tab of `TrailBuddy_Testing_SOP.xlsx`, and adds what was actually recorded on
P01 and the anatomy needed for the report's background section (3.2, "Introduction to each muscle group").
The general protocol is in [README.md](README.md).

**Contents**
1. [Why EMG in this study](#1-why-emg-in-this-study)
2. [The eight planned channels](#2-the-eight-planned-channels)
3. [Anatomy and role of each muscle](#3-anatomy-and-role-of-each-muscle)
4. [Optional extra muscles](#4-optional-extra-muscles)
5. [Sensor placement and skin preparation](#5-sensor-placement-and-skin-preparation)
6. [MVC protocol](#6-mvc-protocol)
7. [Signal processing](#7-signal-processing)
8. [What P01 actually recorded (Delsys sensor map)](#8-what-p01-actually-recorded-delsys-sensor-map)
9. [P01 MVC results and data-quality notes](#9-p01-mvc-results-and-data-quality-notes)
10. [Using %MVC: sums, force weighting and the pole-force estimate](#10-using-mvc-sums-force-weighting-and-the-pole-force-estimate)
11. [References](#11-references)

---

## 1. Why EMG in this study

Video gives joint angles and timing, and the TrailBuddy app turns them into **modelled** knee and shoulder
moments under a stated pole-force assumption. EMG adds a **measured** physiological signal that:

* checks whether quadriceps activity follows the modelled knee extensor demand (RQ7);
* shows whether the arm and shoulder work harder when poles take load (RQ3, RQ8);
* exposes **co-contraction** (hamstrings and gastrocnemius pulling against the quadriceps), which the app's
  quadriceps-only knee model ignores and which raises true knee joint load;
* via the bathroom-scale calibration, gives a participant-specific estimate of how hard the poles were pushed
  (RQ5), which is the main unknown in the video model.

EMG amplitude depends on electrode position, skin, fat thickness and the day. It is therefore normalised to
each muscle's **maximal voluntary contraction (MVC)** and reported as **%MVC**. %MVC is a measure of relative
activation, not of force.

## 2. The eight planned channels

Electrodes go on the side that **faces the side camera**, because that leg and arm are the ones the app
analyses. For P01 that is the **right** side. "Required" rows are the ones the
study brief needs.

| Ch | Priority | Muscle | Code | Group / function | Why we record it (research question) | Approx. PCSA (cm²) |
|---|---|---|---|---|---|---|
| 1 | Required | Vastus lateralis | VL | Knee extensor (quadriceps) | Largest quadriceps head; main eccentric knee extensor in descent. Primary EMG for knee offloading (RQ1, RQ2, RQ7). | 35.1 |
| 2 | Required | Gastrocnemius, medial head | GAS (GM) | Ankle plantar flexor, knee flexor | Controls the ankle in descent and crosses the knee, so co-contraction raises true knee load above the app's quadriceps estimate. | 21.1 |
| 3 | Recommended | Vastus medialis | VM | Knee extensor (quadriceps) | Second large quadriceps head; checks that VL represents the whole quadriceps. | 20.6 |
| 4 | Recommended | Biceps femoris, long head | BF | Knee flexor (hamstring) | Hamstring co-contraction around the knee, ignored by the quadriceps-only model (RQ7). | 11.3 |
| 5 | Required | Triceps brachii, lateral head | TRI | Elbow extensor (pushes the pole) | Main elbow extensor when pushing down on the pole; default muscle for estimating pole force from EMG (RQ3, RQ8). | 6 |
| 6 | Required | Upper trapezius | UTRAP | Shoulder girdle (elevation) | Shoulder-girdle effort and shrugging while using poles; the upper-body cost of pole use (RQ3, RQ8, RQ9). | 9 |
| 7 | Recommended | Anterior deltoid | AD | Shoulder flexor | Holds the arm forward when the pole is planted ahead on a descent; links to the app's shoulder moment (RQ3, RQ8). | 8 |
| 8 | Recommended | Latissimus dorsi | LD | Shoulder extensor / depressor | Pulls the arm down and back when the pole takes weight; the large upper-body muscle for pole push-off (RQ3). | 12 |

Placement and MVC test per channel (SENIAM-style unless noted):

| Ch | Electrode placement | Orientation | Reference electrode (gelled systems) | MVC test and position | Verbal cue | Source |
|---|---|---|---|---|---|---|
| 1 VL | 2/3 of the way along the line from the anterior superior iliac spine (ASIS) to the lateral border of the patella | Parallel to the ASIS–patella line (along the fibres) | Patella or tibial tuberosity | Seated knee extension, knee at 90° (60–90°) flexion, hip 90°, strap above the ankle fixed to the chair; push the shin forward as hard as possible | "Kick out as hard as you can… push, push, push!" | SENIAM; PubMed 22310511; MDPI Biology 11(10):1490 |
| 2 GM | Over the most prominent bulge of the medial gastrocnemius | Along the leg (towards the heel) | Tibial shaft or lateral malleolus | Standing single-leg calf raise against fixed resistance, or seated/prone plantar flexion against a fixed footplate, knee straight | "Push up onto your toes as hard as you can." | SENIAM; PubMed 32937272 |
| 3 VM | 80 % of the way along the line from the ASIS to the joint space in front of the medial ligament (just above and medial to the patella) | Almost perpendicular to that line (oblique, along the fibres) | Patella | Same as VL (seated knee extension at 90°); record both in the same trials | "Kick out as hard as you can." | SENIAM |
| 4 BF | 50 % of the way along the line from the ischial tuberosity to the lateral epicondyle of the tibia | Parallel to that line | Patella or lateral malleolus | Prone knee flexion at ≈ 45° against a fixed strap or partner at the ankle (or seated at 60°) | "Pull your heel towards your bottom as hard as you can." | SENIAM |
| 5 TRI | 50 % of the way along the line from the posterior crista of the acromion to the olecranon, 2 finger-widths lateral to that line | Along the upper arm | Olecranon or ulnar styloid | Seated or standing, shoulder at the side, elbow at 90°; push the forearm down against a fixed strap or a partner's hand (elbow extension) | "Straighten your arm against my hand as hard as you can." | SENIAM; PLOS ONE 16:e0252644 |
| 6 UTRAP | 50 % of the way along the line from the acromion to the spinous process of C7 (descending trapezius) | Along the acromion–C7 line | C7 spinous process or acromion | Seated, arms at the sides; shrug the shoulders up against a fixed strap or a partner pushing down on the acromion (neck neutral) | "Shrug up as hard as you can." | SENIAM; PubMed 15811612 |
| 7 AD | One finger-width distal and anterior to the acromion | Along the line from the acromion to the thumb (arm hanging) | Acromion or C7 | Seated, shoulder flexed to 90°, elbow straight; lift the arm against a fixed strap or a partner at the wrist | "Lift your arm up as hard as you can." | SENIAM |
| 8 LD | Not in SENIAM. Common site ≈ 4 cm below the inferior angle of the scapula, over the muscle belly | Oblique, ≈ 25° from horizontal, towards the armpit | C7 or olecranon | Prone or standing, shoulder flexed ≈ 90°; pull the arm down (extension/adduction) against a fixed strap or partner | "Pull your arm down to your side as hard as you can." | Cram's guide to EMG electrode placement (common practice) |

## 3. Anatomy and role of each muscle

Reference material for report section 3 (Background), "Introduction to each muscle group". Origins,
insertions and nerve roots are standard textbook anatomy; check wording against your anatomy text before
citing. "In descent" is the role during stair or downhill walking; "with poles" is what we expect poles to change.

### Knee extensors (quadriceps): vastus lateralis (VL) and vastus medialis (VM)

* **Origin.** VL: greater trochanter, intertrochanteric line and lateral lip of the linea aspera. VM:
  intertrochanteric line and medial lip of the linea aspera.
* **Insertion.** Via the quadriceps tendon into the patella, then the patellar ligament into the tibial tuberosity.
  VM also attaches to the medial patellar retinaculum (its distal "oblique" fibres help keep the patella centred).
* **Nerve.** Femoral nerve (L2–L4).
* **Action.** Knee extension.
* **In descent.** The stance knee bends under body weight, so the quadriceps work **eccentrically** (lengthening
  while active) to control knee flexion and absorb energy. This is when the knee extensor moment, quadriceps
  force and patellofemoral load peak, and why downhill and stair descent load the knee more than level walking.
* **With poles.** If the poles carry part of body weight, the knee extensor moment and VL activity should fall.
  Schwameder et al. (1999) saw a non-significant drop in VL activity together with a 12–25 % drop in knee moment.
* **In our model.** The app's quadriceps force = knee extensor moment ÷ patellar-tendon moment arm (5 cm). VL
  %MVC is the measured check on that number (RQ7).

### Knee flexors / co-contractors: biceps femoris long head (BF) and gastrocnemius (GM, GL)

* **Biceps femoris (long head).** Origin: ischial tuberosity. Insertion: head of the fibula. Nerve: tibial part of
  the sciatic nerve (L5–S2). Action: knee flexion, hip extension.
* **Gastrocnemius.** Medial head from the posterior medial femoral condyle, lateral head from the lateral femoral
  condyle; both insert into the calcaneus via the Achilles tendon. Nerve: tibial nerve (S1–S2). Action: ankle
  plantar flexion and knee flexion (it crosses both joints).
* **In descent.** On stairs the forefoot lands first, so the plantar flexors control the ankle as it dorsiflexes
  (eccentric work) before the heel lowers. Both muscles cross the knee, so any activity adds a **knee flexor
  moment** that the quadriceps must overcome. The net knee moment the app computes is extensor minus flexor, so
  co-contraction makes the true quadriceps force and joint compression **larger** than the app's estimate.
* **With poles.** Unclear; poles may change foot placement and ankle strategy. These channels mainly tell us how
  much the quadriceps-only model underestimates knee load.

### Elbow extensor: triceps brachii (TRI)

* **Origin.** Long head: infraglenoid tubercle of the scapula. Lateral head: posterior humerus above the radial
  groove. Medial head: posterior humerus below the radial groove.
* **Insertion.** Olecranon of the ulna. **Nerve.** Radial nerve (C6–C8). **Action.** Elbow extension (long head
  also extends the shoulder).
* **With poles.** Pushing down on the pole grip is resisted mainly by elbow extension, so triceps activity should
  rise with pole force. This is why it is the default muscle for estimating pole force from EMG.

### Shoulder girdle: upper trapezius (UTRAP)

* **Origin.** External occipital protuberance, superior nuchal line, ligamentum nuchae and the spinous process of C7.
* **Insertion.** Lateral third of the clavicle and the acromion.
* **Nerve.** Spinal accessory nerve (cranial nerve XI) with C3–C4 sensory/motor branches.
* **Action.** Elevates and upwardly rotates the scapula; extends and laterally flexes the neck.
* **With poles.** Shrugging and holding the arms up while planting poles. A rise here is a plausible "cost" of pole
  use (neck and shoulder fatigue complaints).

### Shoulder flexor and extensors: anterior deltoid (AD), posterior deltoid (PD), latissimus dorsi (LD)

* **Deltoid.** Origin: lateral third of the clavicle (anterior part), acromion (middle), spine of the scapula
  (posterior). Insertion: deltoid tuberosity of the humerus. Nerve: axillary nerve (C5–C6). Anterior part: shoulder
  flexion and medial rotation; posterior part: extension and horizontal abduction.
* **Latissimus dorsi.** Origin: spinous processes of T7–L5 via the thoracolumbar fascia, iliac crest, lower ribs
  (and often the inferior angle of the scapula). Insertion: floor of the intertubercular groove of the humerus.
  Nerve: thoracodorsal nerve (C6–C8). Action: shoulder extension, adduction and medial rotation; depresses the
  shoulder girdle.
* **With poles.** On a descent the pole is planted ahead of the body, so the arm is held forward against the pole
  reaction force (anterior deltoid; the app's shoulder moment). Pushing the body down and back past the pole uses
  shoulder extensors and depressors (latissimus dorsi, posterior deltoid, long head of triceps).

### Elbow flexor: biceps brachii (recorded as an extra site)

* **Origin.** Long head: supraglenoid tubercle; short head: coracoid process. **Insertion.** Radial tuberosity and
  the bicipital aponeurosis. **Nerve.** Musculocutaneous nerve (C5–C6). **Action.** Elbow flexion and forearm
  supination.
* **With poles.** Mostly co-contraction to stiffen the elbow at pole plant. The "medial" and "lateral" biceps sites
  on P01 roughly correspond to the short and long heads.

## 4. Optional extra muscles

Only if more EMG channels are available.

| Muscle | Group / function | Why | Electrode placement | MVC test |
|---|---|---|---|---|
| Rectus femoris | Knee extensor + hip flexor | Two-joint quadriceps; adds the hip contribution | SENIAM: 50 % on the line from the ASIS to the superior patella | Seated knee extension at 90° (same as VL) |
| Tibialis anterior | Ankle dorsiflexor | Foot placement control on stairs and ramp | SENIAM: 1/3 on the line from the tip of the fibula to the tip of the medial malleolus | Seated dorsiflexion against a fixed strap over the forefoot |
| Posterior deltoid | Shoulder extensor | Pole push-back when the pole is behind the body | SENIAM: ≈ 2 finger-widths behind the angle of the acromion | Prone horizontal abduction at 90° against resistance |
| Pectoralis major (sternal) | Shoulder adductor / depressor | Helps press the pole down in double-plant technique | ≈ 2 cm medial to the anterior axillary fold, over the belly | Horizontal adduction against resistance at 90° flexion |
| Lower trapezius | Scapular depressor | Scapular depression when leaning on poles | SENIAM: 2/3 on the line from the trigonum spinae to T8 | Prone "Y" raise against resistance |
| Biceps brachii | Elbow flexor | Co-contraction at the elbow | SENIAM: on the line from the medial acromion to the cubital fossa, 1/3 from the cubital fossa | Elbow flexion at 90° against resistance |
| Gastrocnemius, lateral head | Plantar flexor | Use if the medial head is hard to reach on the camera side | SENIAM: 1/3 on the line from the head of the fibula to the heel | Same as medial gastrocnemius |

## 5. Sensor placement and skin preparation

1. Shave, lightly abrade, wipe with alcohol and let dry.
2. Place the sensor over the muscle belly at the site above, aligned with the fibres, away from tendons and the
   edges of neighbouring muscles (crosstalk).
3. The SOP was written for bipolar Ag/AgCl electrodes (10 mm contact, 20 mm centre-to-centre) with a reference
   electrode on bone. P01 was recorded with **Delsys Trigno** wireless sensors, which carry their own electrode
   bars and need no separate reference lead. Describe the actual sensor and adhesive in the report.
4. Check at rest (flat baseline) and with a quick contraction (clear burst on the right channel) before taping
   down. Tape or wrap so the sensor and any cable do not swing.
5. Write the sensor number next to each muscle on the participant sheet (the notes column of workbook §2).

## 6. MVC protocol

Same for every muscle:

1. Warm up the muscle with 2–3 submaximal contractions (about 50 % and 75 %).
2. Record 5 s of **resting EMG** with the participant relaxed in the test position (baseline noise).
3. **3 maximal trials of 5 s:** ramp up over about 1 s, hold maximal effort about 3 s, relax. Strong, standard
   verbal encouragement (cues in section 2).
4. Rest 60 s between trials and about 2 min between muscles. Test the legs first, then the arms, so the pole
   calibration follows straight after the arm MVCs.
5. For each trial take the **peak of a 500 ms moving-RMS window** (µV). MVC = highest of the 3 trials. If the best
   two differ by more than 10 %, do a 4th trial.
6. Use exactly the same processing for MVC, calibration and walking trials (section 7).
7. %MVC = trial RMS ÷ MVC RMS.

## 7. Signal processing

Implemented in [`analysis/final_publication/code/emg_processing.py`](../../../analysis/final_publication/code/emg_processing.py):

| Step | Setting | Why |
|---|---|---|
| Read | Delsys "export to CSV"; one EMG column per sensor (volts → µV) | Raw signal |
| DC removal | subtract the mean | Remove offset |
| Band-pass | 20–450 Hz, 4th-order Butterworth, zero phase (forwards and backwards) | Removes movement artefact (< 20 Hz) and high-frequency noise; standard surface-EMG band (SENIAM / ISEK) |
| Envelope | Moving RMS: **500 ms** for MVC peaks, **100 ms** for walking-trial means | RMS reflects signal power; the window trades smoothness against time resolution |
| Trial peak | Highest 500 ms RMS value in the trial | MVC definition |
| Resting RMS | RMS of the quietest 1 s anywhere in the trial | Noise floor |
| MVC | Max of the trial peaks | Normalisation value |
| Reliability | (largest − second largest) / largest; redo if > 10 % | SOP rule |
| SNR | MVC ÷ resting RMS | Data quality |
| Walking trials (to do) | Mean 100 ms RMS from first to last foot contact of the descent, ÷ MVC → %MVC | Placeholder `trial_mean_rms()` in the script |

EMG sampling rate on P01: **1925.9 Hz**; accelerometers on each sensor: 148.1 Hz (not used yet).

## 8. What P01 actually recorded (Delsys sensor map)

The sensor numbers come from the test-day notes on the participant sheet. Each MVC test file holds every
sensor; only the ones on the tested muscles carry signal.

| MVC test (file names) | Trials | Sensors and sites |
|---|---|---|
| Knee extension (`P01_1/2/3Vastus lateralis.csv`) | 3 | **s11 = vastus lateralis.** Sensors 9, 10 and 12 also carried signal but are not in the notes; ignored. |
| Plantar flexion (`P01_Gas_T1–T3.csv`) | 3 | **s14 = gastrocnemius medial**, s9 = gastrocnemius lateral |
| Elbow extension, push-down (`P01_Bicep_Tricep_Pushdown_T1–T2.csv`) | 2 (T2 empty) | **s14 = triceps lateral**, s9 = triceps medial, s12 = biceps medial, s11 = biceps lateral |
| Elbow flexion, push-up (`P01_Bicep_Tricep_Pushup_T1–T2.csv`) | 2 | same four arm sites; used for the biceps MVCs |
| Shoulder flexion 90° (`P01_Upperbody_Deltoid_T1–T2.csv`) | 2 | **s11 = anterior deltoid**, s12 = posterior deltoid, s9 = neck, s14 = between deltoid and neck (upper-trapezius site) |
| Shoulder shrug (`P01_Upperbody_Shoulder_pushup_T1–T2.csv`) | 2 (both empty) | intended upper-trapezius MVC (s14) |
| Vastus medialis, biceps femoris | – | Not collected ("collection later") |
| Latissimus dorsi | – | Skipped |

## 9. P01 MVC results and data-quality notes

From the run of the former `analysis/emg_processing.py` (2026-12-01, SciPy filter); current values: `analysis/final_publication/tables/T2_EMG_quality_MVC.csv`. Values are 500 ms RMS in µV.
Full table and figures: `analysis/results/emg/P01/` (Table 1, Fig 1 derivation, Fig 2 overview).

| Ch | Muscle | Sensor | Rest | T1 | T2 | T3 | **MVC** | Best-two diff | SNR | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Vastus lateralis | 11 | 3.2 | 59.5 | 56.7 | 67.1 | **67.1** | 11.3 % | 21 | Valid; just over the 10 % redo rule |
| 2 | Gastrocnemius (medial) | 14 | 4.2 | 82.8 | 84.6 | 67.0 | **84.6** | 2.2 % | 20 | Valid |
| 3 | Vastus medialis | – | | | | | – | | | Not collected |
| 4 | Biceps femoris | – | | | | | – | | | Not collected |
| 5 | Triceps (lateral) | 14 | 2.3 | 123.7 | empty | – | **123.7** | – | 54 | Valid, 1 trial only |
| 6 | Upper trapezius | 14 | | empty | empty | – | – | | | No signal in export |
| 7 | Anterior deltoid | 11 | 9.5 | 245.1 | 214.3 | – | **245.1** | 12.6 % | 26 | Valid, 2 trials; > 10 % |
| 8 | Latissimus dorsi | – | | | | | – | | | Skipped |
| – | Triceps (medial) | 9 | 2.3 | 111.4 | empty | – | 111.4 | – | 48 | extra site |
| – | Biceps (medial) | 12 | 1.6 | 271.0 | 297.8 | – | 297.8 | 9.0 % | 186 | extra site |
| – | Biceps (lateral) | 11 | 2.8 | 292.1 | 317.5 | – | 317.5 | 8.0 % | 113 | extra site |
| – | Gastrocnemius (lateral) | 9 | 4.4 | 74.9 | 109.0 | 108.0 | 109.0 | 0.9 % | 25 | extra site |
| – | Posterior deltoid | 12 | 4.5 | 406.1 | 370.7 | – | 406.1 | 8.7 % | 90 | extra site |
| – | Upper trapezius (during deltoid test) | 14 | 8.3 | 101.4 | 86.6 | – | 101.4 | 14.6 % | 12 | not a shrug MVC |
| – | Neck site (during deltoid test) | 9 | 4.3 | 49.9 | 94.9 | – | 94.9 | 47.4 % | 22 | extra site |

The workbook values from the 2026-11-30 run differ by ≤ 0.6 µV because that run used the NumPy fallback filter;
rerun the script in the project environment so the sheet and the figures match.

**Open data-quality issues (mention in Limitations):**
* **Three empty exports**: `Bicep_Tricep_Pushdown_T2` and both `Upperbody_Shoulder_pushup` files contain only
  zeros. So there is **no upper-trapezius MVC** and the triceps MVC rests on one trial. Re-export from the Delsys
  PC if the recordings exist; otherwise state it.
* **Reliability**: VL (11.3 %) and anterior deltoid (12.6 %) exceed the 10 % redo rule.
* **Possible sensor swap**: in the shoulder-flexion test the posterior-deltoid site (s12, 406 µV) fired harder than
  the anterior-deltoid site (s11, 245 µV). Shoulder flexion should drive the anterior deltoid most. Confirm that
  sensors 11 and 12 were not swapped.
* **Unlisted sensors**: sensors 10 and 12 carried signal in the VL files but are not in the notes.
* **Unknown summary file**: `EMG_peak_RMS_summary.csv` in the raw folder was not made by our script; its numbers
  differ by a few % because of filtering. The script ignores it.
* MVCs from isometric tests may underestimate the activation possible in dynamic eccentric tasks, so walking
  %MVC above 100 % is possible and is not an error.

## 10. Using %MVC: sums, force weighting and the pole-force estimate

* **Leg sum** = %MVC ch1–4, **arm sum** = ch5–8, **total** = all. A simple "total effort" index: if an ideal pole
  pressure exists, total %MVC dips at that cue level and rises again (U-shape).
* **Caution:** %MVC is relative to each muscle's own maximum. 10 % of the vastus lateralis is far more force than
  10 % of the triceps, so a plain sum overweights small arm muscles. The **force-weighted index** multiplies %MVC
  by the approximate PCSA in section 2 to correct for this; report both.
* Use the same channels in every trial: a missing channel lowers the sum.
* The sum says nothing about joint loading by itself. Pair it with the app's knee and shoulder moments: the best
  combination is the lowest knee moment for an acceptable rise in arm effort.
* **Pole force from EMG.** The calibration holds give %MVC at known pole forces. A straight line
  %MVC = m·F + b per muscle is fitted; the inverse F = (%MVC − b) / m turns walking-trial EMG into an estimated
  pole force. Pick the arm muscle with the highest R² (≥ 0.8 good, 0.5–0.8 fair, below 0.5 do not use); default
  triceps. Leg muscles often have slope ≈ 0 or negative, because pushing on the poles unloads the legs. Static
  pushing on a scale is not dynamic walking, so treat the estimate as relative. Implemented in
  [`analysis/final_publication/code/calibration.py`](../../../analysis/final_publication/code/calibration.py).

## 11. References

* Hermens H.J., Freriks B., Disselhorst-Klug C., Rau G. (2000) Development of recommendations for SEMG sensors
  and sensor placement procedures. *J Electromyogr Kinesiol* 10:361–374 (SENIAM). seniam.org
* Merletti R., Di Torino P. (1999) Standards for reporting EMG data (ISEK). *J Electromyogr Kinesiol* 9(1):III–IV.
* Criswell E. (2011) *Cram's Introduction to Surface Electromyography*, 2nd ed. (latissimus dorsi site).
* Schwameder H. et al. (1999) Knee joint forces during downhill walking with hiking poles. *J Sports Sci* 17:969–978.
* Sources listed per muscle in the workbook: PubMed 22310511 and MDPI *Biology* 11(10):1490 (VL); PubMed 32937272
  (gastrocnemius); PLOS ONE doi:10.1371/journal.pone.0252644 (triceps); PubMed 15811612 (upper trapezius).
  **Check each citation's full details before using it in the report.**
