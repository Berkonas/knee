<p align="center"><img src="assets/icon.png" width="120" alt="TrailBuddy Analyzer icon"></p>

# TrailBuddy trekking-pole study

Our biomechanics class project: do **trekking poles reduce knee loading during downhill and stair descent**, which
pole length works best, and does the load shift to the **arms and shoulders**?

> **Writing the report?** Start with the [report guide](docs/report/README.md) (sections 1–5 due Friday 12/4).

## Repository layout

| Part | Folder | What it is |
|---|---|---|
| **(a) Analysis app** | [`src/trailbuddy/`](src/trailbuddy/) | *TrailBuddy Analyzer*, the desktop app that turns front + side phone videos into joint angles, pole timing and knee / shoulder load estimates. Tests in `tests/`, packaging in `packaging/` and `scripts/`, icons in `assets/`. |
| **(b) EMG processing** | [`analysis/emg_processing.py`](analysis/emg_processing.py) | Emma's (P01) Delsys EMG → MVC baselines, Table 1, Figures 1–2. |
| **(c) Combine + figures** | [`analysis/make_figures.py`](analysis/make_figures.py) | Placeholder: will merge app, EMG and workbook data into publication figures. |
| Parked analysis | [`analysis/legacy/`](analysis/legacy/) | The old calibration-model and analysis tabs of the workbook, as a script. |
| Protocol | [`docs/protocol/`](docs/protocol/) | Testing SOP, equipment setup, EMG muscles and electrode sites. |
| Report guide | [`docs/report/`](docs/report/) | Section-by-section reference for writing the report. |
| App docs | [`docs/app/`](docs/app/) | User guide, methods, calculation audit, validation report, developer guide. |
| Research notes | [`docs/research/`](docs/research/) | Literature, reference ranges, research questions, tool survey. |
| Data / results | `data/`, `results/` | **Local only** (participant data; repo is public). See [data/README.md](data/README.md). |

Full documentation index: [docs/README.md](docs/README.md).

---

# Part (a): TrailBuddy Analyzer

Import your front and side phone videos. The app pairs and syncs them with the clap, then tracks the body and the poles in both views. It then computes
joint angles and estimates knee extensor moment, quadriceps force and arm moments. Every number is labelled as
*measured*, *video estimate*, *model estimate*, *scenario (assumed force)* or *unavailable*, so you always know how
much to trust it.

> **Status (v3.1).**
> * Tested on every recording of our 2026-11-16 session (see [the validation report](docs/app/validation-report.md))
>   and by automated tests on macOS, Windows and Linux.
> * Loads have three modes: **A** video only (default, no forces), **B** scenario (stated assumptions) and **C**
>   measured forces.
> * Loads need each participant's **measured body mass**. Nothing is calculated from default values.
> * Every output is traced to its equation in [the calculation audit](docs/app/calculation-audit.md).
> * How each research question maps to the app, and what to collect: [research questions](docs/research/research-questions.md).

---

## 1. Install (one time)

**Easiest: download the ready-made app.** No Python or internet is needed after the download (the pose models
are included).

* **macOS (Apple silicon, macOS 12 or newer):** download `TrailBuddy-Analyzer-macOS-arm64.dmg` from the latest
  [Build apps run](../../actions/workflows/build.yml) (open the run, then **Artifacts**). Open the disk image and
  drag **TrailBuddy Analyzer** to Applications. The app is not notarised, so the first time, right-click it,
  choose **Open**, then click **Open** again.
* **Windows 10/11 (64-bit):** download `TrailBuddy-Analyzer-Windows-x64-Setup.exe` from the same page and run it.
  It installs for your user only (no administrator rights needed) and can add a desktop shortcut. If SmartScreen
  appears, click **More info → Run anyway**. The Windows build is built and smoke-tested on GitHub's Windows
  runners; we have not yet tried it on a real PC.

**From source (for developers).** You need about 2 GB of free disk space and internet for the first install.
Get the code: on GitHub, click **Code → Download ZIP**, or run `git clone https://github.com/Berkonas/knee.git`.

### macOS from source

1. Open the folder in Finder, then open `scripts`.
2. Double-click **`install_mac.command`**. If macOS says it can't be opened, right-click it, choose **Open**,
   then click **Open** again.
3. The script asks before installing *uv*, the Python installer it uses, then puts **TrailBuddy Analyzer** on your Desktop.

### Windows from source

1. Open the folder, then open `scripts`.
2. Double-click **`install_windows.bat`**. A **TrailBuddy Analyzer** shortcut appears on your Desktop.

**Building the packages yourself:** `uv run pyinstaller packaging/trailbuddy.spec --noconfirm`, then
`scripts/make_dmg.sh` on macOS, or Inno Setup with `packaging/windows_installer.iss` on Windows. To check a build
on real recordings without the interface, run the app with `--acceptance <videos folder> <output folder>`.

## 2. Use it

1. **File → New study…** Choose an empty folder. Your results are stored there and never uploaded.
2. **Import recordings…** (button at the bottom of the experiment browser) and choose the folder with your phone
   videos. The app then:
   * reads each file's metadata: resolution, frame rate, duration, device and HDR
   * detects which recordings are **front** and **side** views from the person's posture
   * groups recordings by **participant** using clothing colour
   * **pairs** front and side recordings of the same trial by matching their sound

   Check the review table, fix anything wrong, then click **Create trials**. File names don't matter.
3. Enter each participant's information: right-click the participant, then **Participant information…**.
   * Required for loads: mass (all forces and moments) and height (or a calibrated distance, for metres).
   * Optional: segment lengths, leg dominance, footwear and similar.
   * The **Study** page lists what is still missing.
4. Click a trial in the browser. The front and side videos play **in sync** from one clock. Use Space, ← and →
   (Shift for 10 frames), and the speed menu (0.1×–2×).
5. **Sync** tab: **Audio clap** aligns the views automatically. Check that both views show the hands meeting.
   **Visual clap** works without audio, and the ±1 frame buttons give frame-exact manual control.
6. **Trial** tab:
   * Set the condition (no poles, standard, −5 cm, +5 cm…), the trial number and the analysis interval.
   * Press I and O at the cursor to set the start and end, or double-click a **detected movement segment**.
   * Right-click a trial in the browser for:
     * details (task, stairs, grip, force data)
     * duplicate, re-analyse or clear its tracking cache
     * delete, or restore deleted trials
   * Deleted trials go to the study's trash. Videos are never touched.
7. **Analyse trial**, or **Analyse all trials**. The app tracks the body (RTMPose-x) and both poles in both views.
   Tracking is cached, so changing biomechanics settings later is instant.
8. **Biomechanics** (top of the window):
   * Choose mode B to estimate knee and shoulder loads from assumptions you can see and edit: pole force, centre of
     pressure, force direction, moment arm.
   * The free-body diagram shows where each force acts at any frame.
   * **Show in video** jumps to that frame.
9. Inspect the results:
   * The overlays show the skeleton, the poles, the joint trajectories and live knee angles.
   * The plots under the video are linked to it: click a plot to jump the video, or play the video to move the plot cursor.
   * The **Measures** tab lists the values at the cursor and the trial summary, with evidence labels and the camera view.
10. **Export trial…** writes the time-series CSV, the summary, events, figures, an annotated video and the processing
   settings into `<folder>/<participant>/<trial>/`.
11. **Compare** (top of the window) compares conditions within each participant across every metric. The
    **Trade-off** view shows, per participant, whether lower knee demand comes with higher shoulder demand. **Export all
    results…** writes the study-level tables, an Excel workbook and figures.

**Create demo study** (on the Study page) builds a study from synthetic data, so you can try Compare without
recordings.

## 3. What the app measures

| Quantity | How | Evidence label |
|---|---|---|
| Knee, hip, ankle, trunk, shoulder, elbow angles; angular velocity; segment orientation | RTMPose landmarks (side view), filtered, 2D | Video estimate |
| Knee frontal-plane projection angle, trunk sway, pelvic tilt, step width, pole spread | RTMPose landmarks (front view), 2D, scale-free | Video estimate |
| Step time, stance time, cadence, speed | Foot speed (velocity threshold); scale | Video estimate |
| Pole tip, axis angle, contact timing, plant timing vs foot strike | Automatic hand-anchored pole detection (or manual clicks) | Video estimate (tip error median 13 px against hand labels) |
| Pole technique: alternating, simultaneous, single; timing class; steps without a pole | Pole-tip and foot contacts | Video estimate, with a confidence value |
| Knee extensor moment | Inverse dynamics with force-plate data, **or** a quasi-static model with an assumed foot force | Model or Scenario |
| Quadriceps force | Knee moment ÷ patellar tendon moment arm (5 cm; 4–6 cm range) | Model or Scenario |
| Knee negative work, cumulative knee angular impulse | Mechanical-demand metrics (not fatigue) | Model or Scenario |
| Elbow and shoulder moments | Pole force along the pole axis at the hand | Model or Scenario |
| Tibiofemoral compression, pole force from video alone | Not estimated; the app says what extra data is needed | Unavailable |

All equations, assumptions and references are in **[docs/app/methods.md](docs/app/methods.md)**.

## 4. Documentation

See the [documentation index](docs/README.md). Most used:

* [User guide and experiment workflow](docs/app/user-guide.md) and [testing protocol](docs/protocol/README.md)
* [Scientific methods](docs/app/methods.md) and [research pipeline](docs/app/research-pipeline.md) (methods text for the report)
* [EMG muscles and electrode sites](docs/protocol/emg-muscles.md)
* [Known issues](docs/app/known-issues.md), [troubleshooting](docs/app/troubleshooting.md), [developer guide](docs/app/developer-guide.md)

## 5. Privacy

Participant videos and results are stored only in the study folder you choose. They are never uploaded, and
`.gitignore` keeps videos, study folders, `data/` (EMG exports, the testing workbook) and `results/` out of the
repository. Use participant codes in anything committed.

## 6. Credits and licences

The app's code is MIT-licensed. It builds on RTMPose and YOLOX via rtmlib (Apache-2.0; models from OpenMMLab,
Apache-2.0), ONNX Runtime (MIT), MediaPipe (Apache-2.0), pyqtgraph (MIT), OpenCV (Apache-2.0), PySide6/Qt (LGPL-3.0),
NumPy, SciPy, pandas and matplotlib (BSD-style), openpyxl (MIT) and imageio-ffmpeg (BSD; it bundles an FFmpeg binary).
Biomechanics references are listed in [docs/app/methods.md](docs/app/methods.md). This is a class project, and the
TrailBuddy scenario is fictional.
