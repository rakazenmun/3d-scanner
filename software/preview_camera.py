"""
preview_camera.py — Live Arducam IMX219 viewfinder for aiming at the turntable,
checking focus sharpness, and dialing in manual exposure/focus before running capture.py.

Controls:
  [ / ]   Decrease / increase exposure
  - / =   Decrease / increase focus
  W       Toggle fullscreen white projector window (to check overexposure)
  S       Save snapshot to output/preview_snapshot.png
  Q / ESC Quit and print exact capture.py flags
"""
import argparse
import os
import numpy as np
import cv2
from patterns import PROJ_W, PROJ_H

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cam", type=int, default=0, help="Camera index (default 0)")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--x", type=int, default=1920, help="Projector monitor X offset for white test")
    args = p.parse_args()

    cap = cv2.VideoCapture(args.cam)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {args.cam}")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)

    exposure = cap.get(cv2.CAP_PROP_EXPOSURE)
    focus = int(cap.get(cv2.CAP_PROP_FOCUS))
    if focus < 0:
        focus = 0
    show_white = False
    proj_win = "ProjectorWhite"

    print("Controls: [ / ] exposure | - / = focus | W projector white | S snapshot | Q/ESC quit")

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        roi = gray[h//4 : 3*h//4, w//4 : 3*w//4]
        sharpness = cv2.Laplacian(roi, cv2.CV_64F).var()
        clipped_pct = 100.0 * np.mean(gray >= 250)

        vis = frame.copy()
        cv2.line(vis, (w // 2, 0), (w // 2, h), (0, 255, 0), 1)
        cv2.line(vis, (0, h // 2), (w, h // 2), (0, 255, 0), 1)
        cv2.rectangle(vis, (w // 4, h // 4), (3 * w // 4, 3 * h // 4), (0, 255, 0), 1)

        cv2.rectangle(vis, (10, 10), (540, 105), (0, 0, 0), -1)
        cv2.putText(vis, f"Sharpness (aim higher): {sharpness:7.1f}", (20, 36),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 180), 2)
        clip_col = (0, 80, 255) if clipped_pct > 2.0 else (200, 255, 200)
        cv2.putText(vis, f"Overexposed pixels: {clipped_pct:5.2f}%  (keep < 2%)", (20, 64),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, clip_col, 2)
        cv2.putText(vis, f"Exp: {exposure:.1f}  Focus: {focus}   [ / ] exp  - / = foc  W proj", (20, 92),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (230, 230, 230), 1)

        cv2.imshow("Arducam Live Preview", vis)
        key = cv2.waitKey(1) & 0xFF

        if key in (27, ord("q"), ord("Q")):
            break
        elif key == ord("["):
            exposure -= 1.0
            cap.set(cv2.CAP_PROP_EXPOSURE, exposure)
        elif key == ord("]"):
            exposure += 1.0
            cap.set(cv2.CAP_PROP_EXPOSURE, exposure)
        elif key == ord("-"):
            focus = max(0, focus - 5)
            cap.set(cv2.CAP_PROP_FOCUS, focus)
        elif key == ord("="):
            focus = min(255, focus + 5)
            cap.set(cv2.CAP_PROP_FOCUS, focus)
        elif key in (ord("w"), ord("W")):
            show_white = not show_white
            if show_white:
                cv2.namedWindow(proj_win, cv2.WINDOW_NORMAL)
                cv2.moveWindow(proj_win, args.x, 0)
                cv2.setWindowProperty(proj_win, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
                cv2.imshow(proj_win, np.full((PROJ_H, PROJ_W), 255, dtype=np.uint8))
            else:
                cv2.destroyWindow(proj_win)
        elif key in (ord("s"), ord("S")):
            os.makedirs("output", exist_ok=True)
            cv2.imwrite("output/preview_snapshot.png", frame)
            print("Saved output/preview_snapshot.png")

    cap.release()
    cv2.destroyAllWindows()
    print("\nUse these locked settings in capture.py:")
    print(f"  python capture.py --cam {args.cam} --x {args.x} --exposure {exposure:.1f} --focus {focus}")

if __name__ == "__main__":
    main()
