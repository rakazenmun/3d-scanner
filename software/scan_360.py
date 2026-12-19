"""
scan_360.py — Full automated 360-degree scan controller.
Talks to the Raspberry Pi Pico 2W over USB serial, rotates the turntable by
360 / steps degrees, captures all 22 structured-light patterns at each angle,
and runs reconstruct.py to save per-angle .ply clouds under output/scans_360/.
"""
import argparse
import os
import time
import serial
import cv2
from patterns import generate_patterns
from capture import open_locked_camera, capture_sequence
from reconstruct import run_real

def step_turntable(ser, steps):
    ser.write(f"STEP {steps}\n".encode())
    while True:
        line = ser.readline().decode(errors="ignore").strip()
        if line == "OK":
            return
        if line.startswith("ERR"):
            raise RuntimeError(f"Pico error: {line}")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", required=True, help="Pico serial port (e.g. COM3 or /dev/cu.usbmodem1101)")
    p.add_argument("--steps", type=int, default=12, help="Number of angles around 360° (default 12 = every 30°)")
    p.add_argument("--motor-steps-per-rev", type=int, default=200, help="200 for full-step, 3200 for 1/16 microstep")
    p.add_argument("--cam", type=int, default=0)
    p.add_argument("--x", type=int, default=0, help="Projector monitor X offset")
    p.add_argument("--calib", default="calibration.npz")
    args = p.parse_args()

    steps_per_angle = args.motor_steps_per_rev // args.steps
    patterns = generate_patterns()

    win = "Projector"
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.moveWindow(win, args.x, 0)
    cv2.setWindowProperty(win, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    cap = open_locked_camera(args.cam, 1280, 720, exposure=None, focus=-1)
    ser = serial.Serial(args.port, 115200, timeout=10)
    time.sleep(2.0)

    os.makedirs("output/scans_360", exist_ok=True)
    for i in range(args.steps):
        cap_dir = f"captures/angle_{i:02d}"
        out_ply = f"output/scans_360/angle_{i:02d}.ply"
        print(f"=== Angle {i+1}/{args.steps} ({i * 360 / args.steps:.1f}°) ===")
        capture_sequence(cap, win, patterns, cap_dir, settle_ms=150)
        run_real(cap_dir, args.calib, out_ply)
        if i < args.steps - 1:
            step_turntable(ser, steps_per_angle)
            time.sleep(0.3)

    ser.close()
    cap.release()
    cv2.destroyAllWindows()
    print("360° scan complete! Open output/scans_360/*.ply in Blender or CloudCompare.")

if __name__ == "__main__":
    main()
