"""Study configuration: paths, sensor maps, MVC sources, processing parameters.

Everything that differs between participants lives in a ``Participant``.
To add a participant, copy ``P01`` and edit its paths, sensor map, MVC
sources, run order and scale-test values. All paths are relative to the
repository root, so the analysis runs unchanged on another computer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
FINAL = REPO / "analysis" / "final_publication"
APP_SRC = REPO / "app" / "src"
VIDEO_DIR = REPO / "analysis" / "P01_Videos"
DATA_DIR = FINAL / "data"
POSE_DIR = DATA_DIR / "pose"
FIG_DIR = FINAL / "figures"
TABLE_DIR = FINAL / "tables"

# ---------------------------------------------------------------------------
# Processing parameters (one place, so the sensitivity analysis can vary them)
# ---------------------------------------------------------------------------
PROC = dict(
    bandpass_hz=(20.0, 450.0),     # SENIAM recommendation; De Luca et al. (2010)
    filter_order=4,                # Butterworth, applied forwards and backwards (zero phase)
    envelope_lp_hz=6.0,            # linear-envelope low-pass (Winter, 2009)
    sat_uv=5400.0,                 # Trigno input range is ±5.5 mV
    sat_fraction=0.001,            # >0.1 % clipped samples -> channel flagged as saturated
    dead_floor_uv=0.5,             # 5th percentile of 500 ms RMS below this -> sensor not streaming
    noise_mdf_hz=200.0,            # median frequency above this -> no EMG content
    cycle_tolerance=(0.70, 1.40),  # regular cycle = 0.70-1.40 x trial median cycle time
    min_clean_cycles=2,            # a clipped channel is kept if >=2 clean cycles ...
    min_clean_fraction=0.5,        # ... and >=50 % of the regular cycles are clean
    max_salvage_clip_pct=5.0,      # ... and <=5 % of all samples are clipped
    clip_guard_s=0.010,            # a clipped sample removes its cycle (+-10 ms guard)
    onset_min_quiet_s=0.5,         # quiet-stance reference must last >=0.5 s
    hodges_k_sd=3.0,               # activation threshold = quiet mean + 3 SD (Hodges & Bui, 1996)
    hodges_min_s=0.025,            # ... sustained for >=25 ms
    norm_points=101,               # 0-100 % of the movement cycle
    mvc_window_s=0.5,              # MVC = highest 500 ms moving RMS
)

TERRAINS = ["Flat", "Stairs", "Ramp"]
TERRAIN_LABEL = {"Flat": "Level walking", "Stairs": "Stair descent", "Ramp": "Ramp descent"}
CONDITIONS = ["No poles", "Standard poles", "Tall poles", "Short poles"]
POLE_CONDITIONS = CONDITIONS[1:]
COND_LABEL = {"No poles": "No poles", "Standard poles": "Standard poles",
              "Tall poles": "Tall poles (+5 cm)", "Short poles": "Short poles (−5 cm)"}
COND_SHORT = {"No poles": "NP", "Standard poles": "STD", "Tall poles": "TALL", "Short poles": "SHORT"}
POLE_OFFSET_CM = {"Short poles": -5, "Standard poles": 0, "Tall poles": 5}
CALIB_LEVELS = ["No force", "Medium force", "High force"]


@dataclass(frozen=True)
class Muscle:
    code: str
    name: str        # full name used in figures and tables
    sensor: int      # Delsys sensor number in the locomotion sessions (2 and 4 Dec)
    region: str      # "Lower extremity" | "Upper extremity"
    note: str = ""


@dataclass(frozen=True)
class MvcSource:
    code: str        # muscle code in the locomotion map
    pattern: str     # glob, relative to the participant data folder
    sensor: int      # sensor number *in the MVC recording*
    session: str
    test: str
    note: str = ""


@dataclass
class Participant:
    pid: str
    name: str
    data_dir: Path                       # folder with the session folders
    out_dir: Path
    workbook: Path                       # original test-day workbook (read only)
    sessions: dict                       # folder -> ISO date
    muscles: list
    mvc_sources: list
    unmapped_sensors: dict
    run_order: dict                      # (date, stem, rep) -> EMGworks recording index
    body_mass_workbook_kg: float
    scale_single_pole_lb: dict = field(default_factory=dict)
    gait_events_dir: Path | None = None  # video foot strikes in EMG time (written by run_analysis)
    task_windows: dict = field(default_factory=dict)   # EMG file -> (t0, t1) s, video task window in EMG time
    # anthropometry, workbook section 1 (tape measure, cm -> m)
    height_m: float = 1.52
    thigh_m: float = 0.405      # greater trochanter -> lateral knee joint line
    shank_m: float = 0.30       # lateral knee joint line -> lateral malleolus
    foot_m: float = 0.23
    upper_arm_m: float = 0.26
    forearm_m: float = 0.21

    @property
    def muscle_by_code(self) -> dict:
        return {m.code: m for m in self.muscles}


# Locomotion-session sensor map (confirmed by the investigator, 5 Dec 2026). Right side only.
# Sensor 4 (gastrocnemius) is on the map but absent from every locomotion export.
MUSCLES = [
    Muscle("VM", "Vastus medialis", 2, "Lower extremity"),
    Muscle("VL", "Vastus lateralis", 5, "Lower extremity"),
    Muscle("BF", "Biceps femoris", 3, "Lower extremity"),
    Muscle("MK", "Medial knee sensor", 13, "Lower extremity",
           "precise muscle under the electrode not confirmed"),
    Muscle("TRI", "Triceps brachii", 6, "Upper extremity", "head not documented"),
    Muscle("BBM", "Biceps brachii (medial)", 8, "Upper extremity"),
    Muscle("BBL", "Biceps brachii (lateral)", 9, "Upper extremity"),
    Muscle("DEL", "Deltoid", 10, "Upper extremity", "portion not documented"),
    Muscle("UT", "Upper trapezius", 11, "Upper extremity"),
    Muscle("CP", "Cervical paraspinal", 12, "Upper extremity", "recorded as 'neck'"),
]
LOWER = [m.code for m in MUSCLES if m.region == "Lower extremity"]
UPPER = [m.code for m in MUSCLES if m.region == "Upper extremity"]

_S11 = "P01_EMG_11_20_2026/CSV/"
# MVC recordings used a different sensor layout from the locomotion sessions.
MVC_SOURCES = [
    MvcSource("VM", "P01_EMG_12_2_2026/P01_Vastus_medialis_*Rep_*.csv", 2, "2026-12-02",
              "Seated knee extension"),
    MvcSource("BF", "P01_EMG_12_2_2026/P01_Biceps_Femoris_*Rep_*.csv", 3, "2026-12-02",
              "Prone knee flexion"),
    MvcSource("UT", "P01_EMG_12_2_2026/P01_upper_trapz_*Rep_*.csv", 11, "2026-12-02",
              "Shoulder shrug"),
    MvcSource("VL", _S11 + "P01_*Vastus lateralis.csv", 11, "2026-11-20", "Seated knee extension",
              "files time-stamped 19 Nov"),
    MvcSource("GAS", _S11 + "P01_Gas_T*.csv", 14, "2026-11-20", "Calf raise / plantar flexion",
              "medial head; no locomotion channel"),
    MvcSource("BBM", _S11 + "P01_Bicep_Tricep_Pushup_T*.csv", 12, "2026-11-20", "Elbow flexion"),
    MvcSource("BBL", _S11 + "P01_Bicep_Tricep_Pushup_T*.csv", 11, "2026-11-20", "Elbow flexion"),
    MvcSource("TRI", _S11 + "P01_Bicep_Tricep_Pushdown_T*.csv", 14, "2026-11-20",
              "Elbow extension (pushdown)", "lateral-head electrode in the MVC session"),
    MvcSource("DEL", _S11 + "P01_Upperbody_Deltoid_T*.csv", 11, "2026-11-20",
              "Shoulder flexion at 90 deg", "anterior deltoid electrode in the MVC session"),
]


def _order(date, stem, reps):
    return {(date, stem, r): i for r, i in reps.items()}


# EMGworks .hpf index of every export = actual recording order within a session.
RUN_ORDER = {}
for _d, _s, _r in [
    ("2026-12-02", "config_walking_noforce", {1: 7, 2: 8}),
    ("2026-12-02", "config_walking_medium", {1: 9, 2: 10}),
    ("2026-12-02", "config_walking_high", {1: 11, 2: 12}),
    ("2026-12-02", "walking_pole", {1: 13, 2: 14, 3: 15}),
    ("2026-12-02", "walking_nopole", {1: 16, 2: 17, 3: 18}),
    ("2026-12-02", "walking_plus5pole", {1: 19, 2: 20, 3: 21}),
    ("2026-12-02", "walking_minuss5pole", {1: 22, 2: 23, 3: 24}),
    ("2026-12-02", "scale_pole", {1: 25}),
    ("2026-12-04", "stairs_nopole", {1: 0, 2: 1, 3: 2}),
    ("2026-12-04", "stairs_poles", {1: 3, 2: 4, 3: 5}),
    ("2026-12-04", "stairs_plus5poles", {1: 6, 2: 7, 3: 8}),
    # CSV Rep_3 = .10 and Rep_4 = .12 (export sizes); Rep_1/Rep_2 vs .9/.11 cannot be resolved (assumed in order)
    ("2026-12-04", "stairs_minus5poles", {1: 9, 2: 11, 3: 10, 4: 12}),
    ("2026-12-04", "ramp_nopoles", {1: 13, 2: 14, 3: 15}),
    ("2026-12-04", "ramp_minus5poles", {1: 16, 2: 17, 3: 18}),
    ("2026-12-04", "ramp_poles", {1: 19, 2: 20, 3: 21}),
    ("2026-12-04", "ramp_plus5poles", {1: 22, 2: 23, 3: 24, 4: 25}),
]:
    RUN_ORDER.update(_order(_d, _s, _r))

_DATA = REPO / "analysis" / "results" / "emg" / "P01"

P01 = Participant(
    pid="P01", name="P01", data_dir=_DATA, out_dir=FINAL,
    workbook=REPO / "study" / "TrailBuddy_Testing_SOP.xlsx",
    sessions={"P01_EMG_11_20_2026/CSV": "2026-11-20", "P01_EMG_12_2_2026": "2026-12-02",
              "P01_EMG_12_4_2026": "2026-12-04"},
    muscles=MUSCLES, mvc_sources=MVC_SOURCES,
    unmapped_sensors={1: "no signal in any locomotion file", 4: "gastrocnemius; absent from exports",
                      14: "line-frequency noise or no signal"},
    run_order=RUN_ORDER,
    body_mass_workbook_kg=57.0,
    height_m=1.52, thigh_m=0.405, shank_m=0.30, foot_m=0.23, upper_arm_m=0.26, forearm_m=0.21,
    # One hand pushing one pole while standing on a bathroom scale (methods document).
    scale_single_pole_lb=dict(standing=139.0, pushes=[122.0, 118.0, 125.0]),
    gait_events_dir=FINAL / "data" / ".cache" / "video_events_emg_time",
)


# --------------------------------------------------------------------------- videos
# Side camera = iPhone 17 (sagittal view of the right side); front camera = iPhone 15 Pro Max.
# Trial assignment from the recording order (creation times) matched to the EMGworks run order;
# the 2 Dec files each contain the three level-walking repetitions of one condition.
# (side video, date, terrain, condition, EMG stem, reps covered, front partner or None)
VIDEO_TRIALS = [
    ("IMG_1936", "2026-12-02", "Flat", "STD", "walking_pole", (1, 2, 3), "IMG_7962"),
    ("IMG_1937", "2026-12-02", "Flat", "NP", "walking_nopole", (1, 2, 3), "IMG_7963"),
    ("IMG_1938", "2026-12-02", "Flat", "TALL", "walking_plus5pole", (1, 2, 3), "IMG_7964"),
    ("IMG_1939", "2026-12-02", "Flat", "SHORT", "walking_minuss5pole", (1, 2, 3), "IMG_7965"),
    ("IMG_1977", "2026-12-04", "Stairs", "NP", "stairs_nopole", (1,), "IMG_7988"),
    ("IMG_1978", "2026-12-04", "Stairs", "NP", "stairs_nopole", (2,), None),
    ("IMG_1979", "2026-12-04", "Stairs", "NP", "stairs_nopole", (3,), "IMG_7990"),
    ("IMG_1980", "2026-12-04", "Stairs", "STD", "stairs_poles", (1,), "IMG_7991"),
    ("IMG_1981", "2026-12-04", "Stairs", "STD", "stairs_poles", (2,), None),
    ("IMG_1982", "2026-12-04", "Stairs", "STD", "stairs_poles", (3,), "IMG_7993"),
    ("IMG_1984", "2026-12-04", "Stairs", "TALL", "stairs_plus5poles", (1,), "IMG_7994"),
    ("IMG_1985", "2026-12-04", "Stairs", "TALL", "stairs_plus5poles", (2,), "IMG_7995"),
    ("IMG_1986", "2026-12-04", "Stairs", "TALL", "stairs_plus5poles", (3,), "IMG_7996"),
    # four short-pole stair attempts (EMGworks .9-.12 in recording order). Export sizes tie CSV Rep_3 to .10
    # and Rep_4 to .12; Rep_1/Rep_2 vs .9/.11 is unresolved and assumed in order (flagged in the manifest)
    ("IMG_1987", "2026-12-04", "Stairs", "SHORT", "stairs_minus5poles", (1,), "IMG_7997"),
    ("IMG_1988", "2026-12-04", "Stairs", "SHORT", "stairs_minus5poles", (3,), "IMG_7998"),
    ("IMG_1989", "2026-12-04", "Stairs", "SHORT", "stairs_minus5poles", (2,), "IMG_7999"),
    ("IMG_1990", "2026-12-04", "Stairs", "SHORT", "stairs_minus5poles", (4,), "IMG_8001"),
    ("IMG_1991", "2026-12-04", "Ramp", "NP", "ramp_nopoles", (1,), "IMG_8003"),
    ("IMG_1993", "2026-12-04", "Ramp", "NP", "ramp_nopoles", (2,), "IMG_8004"),
    ("IMG_1994", "2026-12-04", "Ramp", "NP", "ramp_nopoles", (3,), "IMG_8005"),
    ("IMG_1995", "2026-12-04", "Ramp", "SHORT", "ramp_minus5poles", (1,), "IMG_8006"),
    ("IMG_1996", "2026-12-04", "Ramp", "SHORT", "ramp_minus5poles", (2,), "IMG_8007"),
    ("IMG_1997", "2026-12-04", "Ramp", "SHORT", "ramp_minus5poles", (3,), "IMG_8008"),
    ("IMG_1998", "2026-12-04", "Ramp", "STD", "ramp_poles", (1,), "IMG_8009"),
    ("IMG_1999", "2026-12-04", "Ramp", "STD", "ramp_poles", (2,), "IMG_8010"),
    ("IMG_2001", "2026-12-04", "Ramp", "STD", "ramp_poles", (3,), "IMG_8011"),
    ("IMG_2002", "2026-12-04", "Ramp", "TALL", "ramp_plus5poles", (1,), "IMG_8012"),
    ("IMG_2003", "2026-12-04", "Ramp", "TALL", "ramp_plus5poles", (2,), "IMG_8013"),
    ("IMG_2004", "2026-12-04", "Ramp", "TALL", "ramp_plus5poles", (3,), "IMG_8014"),
    ("IMG_2005", "2026-12-04", "Ramp", "TALL", "ramp_plus5poles", (4,), "IMG_8015"),
]
AMBIGUOUS_EMG_MATCH = {"IMG_1987", "IMG_1989"}
DUPLICATE_VIDEOS = {"IMG_1985 (1)": "IMG_1985"}   # second export of the same clip (same metadata, audio
# and duration; container 28 bytes larger); listed in the manifest, not analysed twice
