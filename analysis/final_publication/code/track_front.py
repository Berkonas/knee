"""Pose (and pole) tracking of the frontal-view recordings over each stair/ramp descent window.

The front camera (iPhone 15 Pro Max, 59.94 fps) films the participant walking down the stairs or ramp towards
the camera. Each descent window found in the side video is mapped to the front clock with the audio offset
(t_front = t_side - offset_s, see video_analysis.camera_pairs) and tracked at every second frame (~30 fps),
padded by 0.5 s. Cached in data/pose/front/<front video>.npz. Level-walking front recordings are not tracked:
the participant walks across the room diagonally, mostly away from or across the camera, so frontal-plane
measures would mix walking direction with posture.
"""
from __future__ import annotations

import sys
import time

import pandas as pd

import video_analysis as va
from config import DATA_DIR, VIDEO_DIR


def main(pad_s: float = 0.5) -> None:
    man = pd.read_csv(DATA_DIR / "trial_manifest.csv")
    vm = pd.read_csv(DATA_DIR / "video_manifest.csv").set_index("video")
    man = man[man.terrain.isin(["Stairs", "Ramp"]) & man.front_video.notna() & (man.status == "analysed")]
    for _, r in man.iterrows():
        off = vm.loc[r.video, "front_offset_s"]
        if pd.isna(off):
            continue
        a, b = r.start_s - off - pad_s, r.end_s - off + pad_s
        t0 = time.time()
        va.track_video(VIDEO_DIR / f"{r.front_video}.mov", mode="accurate", stride=2, start_s=max(0.0, a), end_s=b,
                       kind="front")
        print(f"  {r.trial_id:<16s} {r.front_video} {a:6.2f}-{b:6.2f} s  {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
