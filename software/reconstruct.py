import argparse
import glob
import os
import numpy as np
import cv2
from patterns import PROJ_W, PROJ_H, PERIOD, N_BITS, decode_patterns


def triangulate(proj_x, valid, K_cam, dist_cam, K_proj, R, t):
    """Intersects each camera pixel ray with the matching projector stripe plane."""
    ys, xs = np.where(valid)
    pts_2d = np.stack([xs, ys], axis=-1).astype(np.float32).reshape(-1, 1, 2)
    undist = cv2.undistortPoints(pts_2d, K_cam, dist_cam).reshape(-1, 2)
    rays = np.column_stack([undist, np.ones(len(undist))])  # (N, 3)

    # Normalized projector stripe x -> plane normal n_p = [1, 0, -x_pn]
    x_pn = (proj_x[ys, xs] - K_proj[0, 2]) / K_proj[0, 0]
    n_p = np.column_stack([np.ones_like(x_pn), np.zeros_like(x_pn), -x_pn])

    # Transform plane into camera space and solve ray-plane intersection
    n_c = n_p @ R                                # (N, 3)
    num = -(n_p @ t.reshape(3))                  # (N,)
    den = np.sum(n_c * rays, axis=1)             # (N,)
    depth = num / np.where(np.abs(den) < 1e-9, 1e-9, den)

    keep = (depth > 100) & (depth < 2000)        # Keep points 10 cm – 2 m away
    return rays[keep] * depth[keep, None]


def save_ply(path, points):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(points)}\n")
        f.write("property float x\nproperty float y\nproperty float z\nend_header\n")
        for x, y, z in points:
            f.write(f"{x:.4f} {y:.4f} {z:.4f}\n")
    print(f"Saved {len(points):,} 3D points -> {path}")


def run_demo():
    # Virtual tabletop scanner: 100 mm baseline, 500 mm working distance
    K_cam = np.array([[1000., 0, 320.], [0, 1000., 240.], [0, 0, 1.]])
    K_proj = np.array([[1100., 0, PROJ_W / 2], [0, 1100., PROJ_H / 2], [0, 0, 1.]])
    dist = np.zeros(5)
    R = np.eye(3)
    t = np.array([-100.0, 0.0, 0.0])  # Keeps the entire dome inside the projector's FOV

    # Build a synthetic 3D dome (radius 60 mm) sitting 500 mm away
    H, W = 480, 640
    u, v = np.meshgrid(np.arange(W), np.arange(H))
    X = (u - 320.0) * 500.0 / 1000.0
    Y = (v - 240.0) * 500.0 / 1000.0
    r2 = X**2 + Y**2
    dome = r2 < 60.0**2
    Z = np.where(dome, 500.0 - np.sqrt(np.maximum(0, 60.0**2 - r2)), 500.0)

    # Project actual 3D points along each camera ray into the virtual projector
    X_ray = (u - 320.0) * Z / 1000.0
    Xp = X_ray + t[0]
    px_true = K_proj[0, 0] * (Xp / Z) + K_proj[0, 2]
    in_view = (px_true >= 0) & (px_true < PROJ_W)

    # Render synthetic camera photos of all 22 patterns
    rng = np.random.default_rng(42)
    imgs = {
        "white": np.where(in_view, 220.0, 20.0),
        "black": np.full((H, W), 20.0),
    }
    half_idx = np.clip((px_true // (PERIOD // 2)).astype(np.int32), 0, 255)
    gray = half_idx ^ (half_idx >> 1)
    for b in range(N_BITS - 1, -1, -1):
        bit = ((gray >> b) & 1).astype(np.float32)
        imgs[f"gray_{b}_pos"] = 20.0 + 200.0 * bit + rng.normal(0, 2, (H, W))
        imgs[f"gray_{b}_neg"] = 20.0 + 200.0 * (1 - bit) + rng.normal(0, 2, (H, W))
    for s in range(4):
        wave = 0.5 + 0.5 * np.cos(2 * np.pi * px_true / PERIOD - s * np.pi / 2)
        imgs[f"phase_{s}"] = 20.0 + 200.0 * wave + rng.normal(0, 2, (H, W))

    proj_x, valid = decode_patterns(imgs)
    pts = triangulate(proj_x, valid, K_cam, dist, K_proj, R, t)
    save_ply("output/demo_scan.ply", pts)


def run_real(capture_dir, calib_path, out_path="output/real_scan.ply"):
    calib = np.load(calib_path)
    imgs = {}
    for path in glob.glob(os.path.join(capture_dir, "*.png")):
        name = os.path.splitext(os.path.basename(path))[0]
        imgs[name] = cv2.imread(path, cv2.IMREAD_GRAYSCALE).astype(np.float32)

    proj_x, valid = decode_patterns(imgs)
    pts = triangulate(proj_x, valid, calib["K_cam"], calib["dist_cam"],
                      calib["K_proj"], calib["R"], calib["t"])
    save_ply(out_path, pts)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--demo", action="store_true", help="Run a synthetic scan you can open in Blender today")
    p.add_argument("--captures", default="captures")
    p.add_argument("--calib", default="calibration.npz")
    p.add_argument("--out", default="output/real_scan.ply")
    args = p.parse_args()
    run_demo() if args.demo else run_real(args.captures, args.calib, args.out)