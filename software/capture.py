"""
capture.py — Locks Arducam IMX219 focus/exposure, projects all 22 patterns
fullscreen onto the HY300 Pro, and saves PNG captures to captures/ (or a subfolder).
"""
import argparse
import os
import time
import cv2
from patterns import generate_patterns

def open_locked_camera(cam_idx, width, height, exposure, focus):
    cap = cv2.VideoCapture(cam_idx)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {cam_idx}")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    # Disable auto-focus and auto-exposure so brightness/focus never drift mid-scan
    cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
    if focus >= 0:
        cap.set(cv2.CAP_PROP_FOCUS, focus)

    # 0.25 = manual mode on DirectShow/V4L2; macOS AVFoundation may ignore this safely
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
    cap.set(cv2.CAP_PROP_AUTO_WB, 0)
    if exposure is not None:
        cap.set(cv2.CAP_PROP_EXPOSURE, exposure)

    # Flush a few initial frames so settings settle
    for _ in range(10):
        cap.read()
    return cap

def capture_sequence(cap, win_name, patterns, out_dir, settle_ms=120):
    os.makedirs(out_dir, exist_ok=True)
    for name, pat in patterns:
        cv2.imshow(win_name, pat)
        cv2.waitKey(settle_ms)
        # Flush buffer to ensure we grab the frame showing the current pattern
        for _ in range(3):
            cap.read()
        ret, frame = cap.read()
        if not ret:
            raise RuntimeError(f"Failed to grab frame for pattern: {name}")
        out_path = os.path.join(out_dir, f"{name}.png")
        cv2.imwrite(out_path, frame)
        print(f"  saved {out_path}")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cam", type=int, default=0, help="Camera index (default 0)")
    p.add_argument("--x", type=int, default=0, help="Projector monitor X offset (e.g. 1920)")
    p.add_argument("--out", default="captures", help="Output folder")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--exposure", type=float, default=None, help="Manual exposure value (optional)")
    p.add_argument("--focus", type=int, default=-1, help="Manual focus value (optional)")
    p.add_argument("--settle", type=int, default=150, help="Delay (ms) after displaying each pattern")
    args = p.parse_args()

    patterns = generate_patterns()
    win = "Projector"
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.moveWindow(win, args.x, 0)
    cv2.setWindowProperty(win, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    cv2.imshow(win, patterns[0][1])
    cv2.waitKey(200)

    cap = open_locked_camera(args.cam, args.width, args.height, args.exposure, args.focus)
    print(f"Capturing {len(patterns)} patterns into {args.out}/ ...")
    t0 = time.time()
    capture_sequence(cap, win, patterns, args.out, settle_ms=args.settle)
    print(f"Done in {time.time() - t0:.1f}s")

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
