# Closed-loop EEG neurofeedback for smoking-cue reactivity

A real-time neurofeedback (NFT) pipeline built with **PsychoPy**, **MATLAB** and the **Lab Streaming Layer (LSL)** for a consumer EEG headset (EMOTIV EPOC X). Participants view neutral and smoking-related images. A feedback gauge beside each image shows how close their current frontal/occipital band-power pattern is to their own neutral-image baseline, and they are rewarded for staying in a target zone while viewing smoking cues.

It was developed for an MSc thesis study (2026). This repository contains **code only**: no participant data and no stimulus images.

## Pipeline

```
EEG headset ─► EMOTIV Launcher (Cortex API)
                    │  band power + contact quality (no raw EEG, no paid licence)
                    ▼
            tools/cortex_to_lsl.py ──► LSL: Emotiv_BandPower, Emotiv_DevQuality
                                              │                  │
  PsychoPy experiment ─► LSL: markers ────────┼──────────────────┤
          ▲                                   ▼                  ▼
          │                     matlab/nft_feedback_receiver.m   tools/lsl_session_recorder.py
          │                       (baseline z-scoring, score)     (all streams ─► CSV, one clock)
          └──── LSL: NFT_Feedback ◄───────────┘
                (gauge + bell)
```

## Features

- **Personal baseline**: the log10 band power (theta, alpha, low/high beta, gamma) at F3, F4, O1 and O2 is z-scored against the mean and SD of 2-s windows during the participant's own Run-1 neutral images.
- **Live score**: d = mean |z| over the last 2 s; score = 1 − min(d, 4.5)/4.5, sent about 10 times a second. The green zone is d < 0.8 SD, and the bell rings when the marker is in the zone on a smoking image.
- **Contact-quality safeguard**: an electrode with poor contact in a window is dropped from that window, and with fewer than 2 good electrodes no score is shown.
- **Fault tolerance**: a PowerShell watchdog restarts MATLAB if it crashes and reloads the session baseline. If feedback or band power is lost, PsychoPy *freezes* the task instead of running on without feedback, then resumes or stops cleanly with a timeout. `make_resume.py` builds a resume copy that keeps the original image rotation.
- **Counterbalanced design**: 6 runs × 50 images (20 neutral, 30 smoking). Runs 2–6 rotate the smoking images using a per-participant seed, so every image is shown equally often, with no more than 3 of a category in a row.
- **Synchronised logging**: every stream is saved to CSV on one LSL clock, so markers and band power line up without further alignment.
- **Test mode without a headset**: `cortex_to_lsl.py --simulate` streams fake band power so the whole chain can be tested.

## Repository layout

| Path | Purpose |
|---|---|
| `phase2_3_NFT_08SD.psyexp` | PsychoPy Builder experiment (0.8 SD green zone) |
| `phase2_3_NFT_08SD_lastrun.py` | Python script compiled from the experiment (run by `tools/5_…bat`) |
| `matlab/nft_feedback_receiver.m` | Real-time feedback: baseline, scoring, contact safeguard, run summaries |
| `tools/cortex_to_lsl.py` | EMOTIV Cortex WebSocket API → LSL bridge (`--simulate` for testing) |
| `tools/lsl_session_recorder.py` | Records band power, quality, markers and feedback to CSV |
| `tools/matlab_feedback_watchdog.ps1` | Runs MATLAB headless and restarts it after a crash |
| `tools/check_session.py` | Data-quality report for one recorded session |
| `tools/rescore_zone.py` | Re-scores recorded sessions against other green-zone widths |
| `tools/make_resume.py` | Builds a copy of the experiment that resumes from a given run |
| `tools/test_feedback_sender.py` | Fake feedback stream for testing the gauge and bell |
| `tools/*.bat` | Windows launchers, numbered in start order |
| `sounds/` | Bell and rest-beep sounds |
| `image/` | **Not included**: see `image/README.md` |

## Requirements

- Windows, [PsychoPy](https://www.psychopy.org/) (standalone, default path `C:\Program Files\PsychoPy`)
- MATLAB (R2022b tested) with [liblsl-Matlab](https://github.com/labstreaminglayer/liblsl-Matlab) on the path
- Python packages in PsychoPy's Python: `pylsl`, `websocket-client` (`tools/1_install_packages.bat`), plus `numpy` and `pandas` for `check_session.py`
- EMOTIV EPOC X and EMOTIV Launcher, and a Cortex App created on emotiv.com **with "requires EEG access" unticked** (no licence needed)

Adjust the PsychoPy and MATLAB paths in `tools/*.bat` and `tools/matlab_feedback_watchdog.ps1` if they differ on your machine.

## Setup

1. Create a Cortex App on emotiv.com and paste its Client ID and Secret into `tools/3_run_bridge.bat`. **Never commit the real values.**
2. Put the stimulus images in `image/` (see `image/README.md`).
3. Run `tools/1_install_packages.bat` once.

## Running a session (each in its own window)

1. EMOTIV Launcher: headset connected, contact quality green.
2. `tools/3_run_bridge.bat`: wait for "streaming to LSL" (or `2_test_bridge_no_headset.bat` to test without a headset).
3. `tools/3b_start_matlab_feedback.bat`: wait for "Waiting for PsychoPy markers".
4. `tools/4_record_session.bat`: enter the participant ID and session.
5. `tools/5_run_experiment_08SD.bat`: enter the same participant ID.

The recorder and MATLAB stop by themselves at the end. Stop the bridge with Ctrl+C. Output goes to `data/`.

## LSL marker codes

`PsychoPy_MarkerCodes` (5 floats: code, run, trial, condition 1 = neutral / 2 = smoking, image number):
EXP_START 1, INTRO_END 2, FIX_START 3, FIX_END 4, RUN_START 5, IMG_START 6, IMG_END 7, RUN_END 8, REST_START 9, REST_BEEP 10, REST_END 11, BELL 12, FEEDBACK_LOST 13, EXP_END 14, FEEDBACK_BACK 15, FREEZE_START 16, FREEZE_END 17, EXP_ABORTED 18, RUN_IMAGES 19.

MATLAB reads a numeric copy of the markers because the liblsl-Matlab build used here corrupted MATLAB's heap when it read string samples (exception 0xc0000374, reproduced in a stress test).

## Data protection

No participant data is included. `data/` is listed in `.gitignore`, so recordings are never committed.

## Licence

Code: MIT (see `LICENSE`). Stimulus images and the EMOTIV software are not covered and are not distributed here.
