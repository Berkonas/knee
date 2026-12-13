# Review of the draft report material

No draft report was supplied. The only report text in the repository is the report guide,
`study/docs/report/README.md`. It sets out the planned structure, research questions, claims and literature
values. This review checks the guide against the final analysis in this folder. Each item gives the statement,
what the data show, and the change recommended for the written report.

## 1. Statements that the final data contradict or overtake

1. **"Achieved 4 / 14 / 29 / 40 % BW against targets 0 / 25 / 50 / 75 %"** (guide §2, §5, §8).
   - These are raw scale readings divided by 57 kg. They include the 2.47 kg the poles put on the scale when
     resting.
   - Net of rest, the cued pushes were **9.4 / 24.2 / 35.3 % BW**, i.e. 37–48 % of target (T3, Fig 1B,
     METHODOLOGY §8).
   - Report the net values and give the definition. The conclusion that she could not reach the targets still
     holds.
2. **Body mass.**
   - The guide uses 57 kg. The same bathroom scale read 63.0 kg (139 lb) when she stood on it, and the
     10.6 % difference is unresolved.
   - Results here use 57 kg. The 63 kg variant (Fig10) leaves every % change unchanged; N·m values rise by 10.6 %.
   - The one-pole push is 12.5 % (63 kg) or 13.8 % (57 kg) of body weight.
   - State which mass was used, and why.
3. **"VM and BF not collected"** (guide §2).
   - VM, BF and upper-trapezius MVCs were recorded on 2 December.
   - No MVC is reliable (T6). The VM MVC is 25 µV, which puts the stair VM envelope at 129 % of "MVC".
   - Report EMG in µV within each session and as a ratio to the no-pole trials, not as %MVC.
4. **%MVC as the main EMG unit** (guide §4 RQ7–RQ8, §5).
   - Not usable, for the reason in item 3.
   - RQ7 ("Does VL %MVC follow the modelled quadriceps force?") cannot be answered: VL has no signal in most
     stair and ramp files. Answer it with VM instead. VM ranks the stair trials like the posture-only modelled moment
     (ρ = 0.70, M05C); this is a consistency check, not validation of the model (VERIFICATION §13.13).
5. **Clap synchronisation** (guide §5).
   - The recordings contain no usable clap.
   - Camera–camera synchronisation uses audio cross-correlation; all 28 front/side pairs agree with the phone clocks.
   - Video–EMG synchronisation uses movement onset, thigh rotation and foot impacts on stairs and ramp, and a
     whole-repetition alignment for level walking (T5).
   - Most trials are good to about ±0.5 s, so the EMG results use whole-task windows. Fig 4B shows that the
     stair VM result survives the window shift.
6. **Pressure-cue ramp block** (guide §5, §6.4, claim C5, H4).
   - No half-strength or full-strength ramp EMG files exist.
   - Only the static calibration (Fig 1) and the level calibration walk (no / medium / high, ordinal) remain.
     State this.
7. **"Pilot knee moment 1.4–1.8 N·m/kg vs published 1.0–1.6"** (guide §5).
   - Replace it with the final model. Stair no-pole peak moment is 1.44 N·m/kg (1.30–1.64), nominal
     assumptions.
   - The pole change is −15 to −30 %, and −5 to −67 % across all assumptions (Fig 7, Fig 10).
   - The "published 1.0–1.6" range comes from an unverified review (§3). For a verified downhill comparison use
     Kuster 1993: 2.6 N·m/kg on a 19 % ramp.
8. **Scenario pole force 10 % BW per planted pole** (guide §5, §8).
   - Keep 10 % BW. It lies between the ISBS walking values (about 5–6 % BW, integrated force) and the static
     one-pole push (13.8 %).
   - The report should also give the posture-only result (0 % BW). On the stairs that alone gives −12 to −25 %,
     so the conclusion does not rest on the assumed force.
9. **Pilot range "1.42 N·m/kg (range 1.04–3.27)"** (guide §5). This came from the earlier pipeline. Do not
   reuse it.
10. **"Poles reduce knee load" stated for all terrains** (guide §9 C1).
    - The data support a reduction on the stairs only.
    - On the ramp and level ground, the modelled peak moment changed by −12 to +15 %, with mixed direction.
      Level walking also matches Jensen et al. (2011).
11. **Pole-length comparison** (guide RQ on pole length).
    - Each terrain was recorded in one fixed order (stairs: standard, tall, short; ramp: short, standard, tall).
      The modelled moment fell with trial order within the pole trials (stairs ρ = −0.73, ramp ρ = −0.81).
    - Do not rank pole lengths. Report only that elbow flexion follows pole length (tall > standard > short).

## 2. Claims in the guide (§9) against the evidence

The full verdict table is in MARKETING_SUMMARY.md, and the key-findings table is T1.

| Guide claim | Verdict | Evidence |
|---|---|---|
| C1 "Poles reduce knee load" | Stairs: promising. Ramp and level: not supported | Stairs: model −15 to −30 % in 10/10 pole trials and under every assumption; VM RMS −11 to −17 % (7/10 separated). No force plate, so the size is uncertain. |
| "Poles make you descend more carefully" (implied) | Supported (measured) | Cadence −14 to −43 % and knee flexion velocity −14 to −48 % on every terrain |
| C2 "Choose the right pole length" | Not supported | Fixed recording order; length differences are within the order effect |
| C3 "Without overloading your shoulders" | Contradicted in relative terms | Triceps ×5–14, deltoid ×2–6, upper trapezius ×1.6–3.1. Absolute load is unknown without valid MVCs. |
| "Less total quadriceps work" | Contradicted | VM iEMG per descent +20 to +34 % on stairs and ramp, because each step lasts longer |
| C5 "Light pressure gives most of the benefit" | Not testable | No pressure-cue walking data |
| Fatigue, injury or soreness | Not measured | Literature only (Howatson et al. 2011) |

## 3. Literature citations to fix before submission

See REFERENCES.md for status and identifiers.

- **Bohne & Abendroth-Smith 2007:** verified. It is qualitative only; the abstract gives no percentages.
- **Bohne et al. 2010 (pole force 0.5–0.6 N/kg):** not found under that citation. Cite the ISBS paper by
  Bohne, Dixon & Abendroth instead, which gives 0.61 / 0.48 N/kg integrated force.
- **Tsaopoulos et al. 2009 (patellar-tendon moment arm):** not verified. Use Krevolin et al. 2004, and call
  4.5 cm an assumption.
- **Lewis et al. 2015 and the Zhang et al. 2020 review (stair moments and powers):** no record found. Drop them,
  or supply DOIs.
- **Riener 2002 and Protopapadaki 2007:** verified bibliographically. Do not quote absolute stair-descent values
  from them without checking the full text.

## 4. Broken links (fixed)

The guide linked to scripts and folders that the cleanup removed (`analysis/emg_processing.py`,
`analysis/legacy/workbook_analysis.py`, `analysis/make_figures.py`, `analysis/results/legacy_analysis/`,
`study/emg/`). These links now point to `analysis/final_publication/`.

## 5. Structure recommendations for the written report

- Follow the figure storyline:
  1. Calibration (Fig 1).
  2. Movement strategy (Fig 2).
  3. Knee kinematics (Fig 3).
  4. Quadriceps intensity, then cumulative activity (Fig 4–5).
  5. Arm cost (Fig 6, Fig 8).
  6. Modelled knee demand (Fig 7), then its uncertainty under ten assumptions (Fig 10).
  7. Trade-off (Fig 9).
  8. Pole length: Fig 8 and the order caveat (RESULTS Finding 6).
  The EMG–video agreement (M05) belongs in the methods as a consistency check.
- Put the methods figures (M01–M06) in the methods section, and the tables (T2–T7) in the methods or an
  appendix. Put T1 at the start of the results.
- Use "in this participant" in every result sentence. Report changes and separation counts (k/n), not p-values.
  Correlation p-values are in `data/emg_video_correlations.csv` for reference only.
- Use the captions in `figures/figure_captions.md` and `tables/table_captions.md`. The ready-made paragraphs
  in RESULTS.md can go straight into the report.
