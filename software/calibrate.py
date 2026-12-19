"""
calibrate.py — Computes camera intrinsics (K_cam, dist_cam), projector intrinsics
(K_proj), and stereo geometry (R, t) from checkerboard + projected stripe captures.

Usage:
  1. Place each checkerboard pose capture folder under calib_captures/pose_01/, pose_02/, ...
     (each folder needs the full 22 pattern PNGs from capture.py).
  2. Run: python calibrate.py --dir calib_captures --out calibration.npz
"""
import argparse
import glob
import os
import numpy as np
import cv2
from patterns import PROJ_W, PROJ_H, decode_patterns

INNER_COLS = 9   # 10x7 checkerboard -> 9x6 inner corners
INNER_ROWS = 6
SQUARE_MM = 20.0

def make_obj_points():
    objp = np.zeros((INNER_ROWS * INNER_COLS, 3), np.float32)
    objp[:, :2] = np.mgrid[0:INNER_COLS, 0:INNER_ROWS].T.reshape(-1, 2) * SQUARE_MM
    return objp

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dir", default="calib_captures", help="Folder containing pose_XX subfolders")
    p.add_argument("--out", default="calibration.npz", help="Output calibration file")
    args = p.parse_args()

    pose_dirs = sorted(d for d in glob.glob(os.path.join(args.dir, "*")) if os.path.isdir(d))
    if not pose_dirs:
        print(f"No pose subfolders found in {args.dir}/.")
        print("Capture 8-15 tilted angles of your flat checkerboard using capture.py --out calib_captures/pose_01, etc.")
        return

    objp = make_obj_points()
    obj_points, cam_points, proj_points = [], [], []
    img_size = None
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)

    for d in pose_dirs:
        white_path = os.path.join(d, "white.png")
        if not os.path.exists(white_path):
            print(f"Skipping {d} (missing white.png)")
            continue
        white = cv2.imread(white_path, cv2.IMREAD_GRAYSCALE)
        img_size = (white.shape[1], white.shape[0])

        found, corners = cv2.findChessboardCorners(white, (INNER_COLS, INNER_ROWS))
        if not found:
            print(f"Skipping {d} (checkerboard corners not detected)")
            continue

        corners = cv2.cornerSubPix(white, corners, (11, 11), (-1, -1), criteria)

        imgs = {}
        for path in glob.glob(os.path.join(d, "*.png")):
            name = os.path.splitext(os.path.basename(path))[0]
            imgs[name] = cv2.imread(path, cv2.IMREAD_GRAYSCALE).astype(np.float32)

        proj_x, valid = decode_patterns(imgs)

        px_vals = []
        ok = True
        for c in corners.reshape(-1, 2):
            u, v = int(round(c[0])), int(round(c[1]))
            if 0 <= v < valid.shape[0] and 0 <= u < valid.shape[1] and valid[v, u]:
                px_vals.append([proj_x[v, u], PROJ_H / 2.0])
            else:
                ok = False
                break

        if not ok:
            print(f"Skipping {d} (some corners lacked valid stripe decode)")
            continue

        obj_points.append(objp)
        cam_points.append(corners)
        proj_points.append(np.array(px_vals, dtype=np.float32).reshape(-1, 1, 2))
        print(f"Accepted {d}")

    if len(obj_points) < 4:
        raise RuntimeError(f"Need at least 4 good poses, got {len(obj_points)}")

    print(f"Calibrating with {len(obj_points)} poses...")
    ret_c, K_cam, dist_cam, _, _ = cv2.calibrateCamera(obj_points, cam_points, img_size, None, None)

    K_proj_init = np.array([
        [1100.0, 0.0, PROJ_W / 2.0],
        [0.0, 1100.0, PROJ_H / 2.0],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    dist_proj = np.zeros(5, dtype=np.float64)

    ret_p, K_proj, dist_proj, _, _ = cv2.calibrateCamera(
        obj_points, proj_points, (PROJ_W, PROJ_H), K_proj_init, dist_proj,
        flags=cv2.CALIB_USE_INTRINSIC_GUESS | cv2.CALIB_FIX_ASPECT_RATIO | cv2.CALIB_FIX_K3
    )

    ret_s, K_cam, dist_cam, K_proj, dist_proj, R, t, _, _ = cv2.stereoCalibrate(
        obj_points, cam_points, proj_points,
        K_cam, dist_cam, K_proj, dist_proj, img_size,
        flags=cv2.CALIB_FIX_INTRINSIC
    )

    np.savez(args.out, K_cam=K_cam, dist_cam=dist_cam, K_proj=K_proj, dist_proj=dist_proj, R=R, t=t)
    print(f"Saved {args.out}")
    print(f"  Camera RMS: {ret_c:.3f} px | Projector RMS: {ret_p:.3f} px | Stereo RMS: {ret_s:.3f} px")
    print(f"  Baseline |t|: {np.linalg.norm(t):.2f} mm")

if __name__ == "__main__":
    main()
