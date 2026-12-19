# Structured-Light 3D Scanner — Python Kit

## Install
```bash
pip install -r requirements.txt
```

## Scripts Included
- make_board.py — Generates calibration_board.pdf (10x7 checkerboard, 20 mm squares, 100 mm scale check bar). Print at 100% scale.
- patterns.py — Generates and decodes the 22 Gray-code + 4-step phase-shifting patterns (1280x720).
- flash_patterns.py — Previews patterns fullscreen on your laptop or HY300 Pro (--x 1920).
- capture.py — Locks Arducam IMX219 focus/exposure and saves all 22 PNG frames.
- calibrate.py — Computes camera + projector calibration (calibration.npz) from tilted checkerboard captures.
- reconstruct.py — Triangulates 3D .ply point clouds (--demo runs a virtual test dome right now).
- scan_360.py — Coordinates the Pico 2W turntable + projector + camera for automated 360-degree scans.
- pico/main.py — MicroPython firmware for the Raspberry Pi Pico 2W + A4988 driver (STEP=GP15, DIR=GP14, EN=GP13).

## Quick Test (No Hardware Needed)
```bash
python make_board.py
python flash_patterns.py
python reconstruct.py --demo
```
