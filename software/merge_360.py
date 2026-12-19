"""
merge_360.py — Crops background, rotates each scan angle around the turntable
axis, and merges output/scans_360/angle_*.ply into output/merged_360.ply.

Works with pure NumPy out of the box. If you install open3d (pip install open3d),
add --refine for ICP auto-alignment and --mesh for a watertight Poisson mesh.

Usage:
  python merge_360.py --center-x 0 --center-z 500 --radius 90
  python merge_360.py --center-z 500 --refine --mesh
"""
import argparse
import glob
import os
import numpy as np
from reconstruct import save_ply

def load_ascii_ply(path):
    pts = []
    in_header = True
    with open(path, "r") as f:
        for line in f:
            if in_header:
                if line.strip() == "end_header":
                    in_header = False
                continue
            parts = line.strip().split()
            if len(parts) >= 3:
                pts.append([float(parts[0]), float(parts[1]), float(parts[2])])
    return np.array(pts, dtype=np.float64) if pts else np.empty((0, 3))

def rot_y(deg):
    rad = np.deg2rad(deg)
    c, s = np.cos(rad), np.sin(rad)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dir", default="output/scans_360", help="Folder with angle_XX.ply files")
    p.add_argument("--out", default="output/merged_360.ply", help="Merged point cloud path")
    p.add_argument("--center-x", type=float, default=0.0, help="Turntable center X in camera coords (mm)")
    p.add_argument("--center-z", type=float, default=500.0, help="Turntable center distance Z (mm)")
    p.add_argument("--radius", type=float, default=90.0, help="Keep points within this radius (mm) of axis")
    p.add_argument("--direction", type=int, default=-1, choices=[-1, 1], help="Rotation sign (-1 or +1)")
    p.add_argument("--refine", action="store_true", help="Use Open3D ICP to fine-align overlapping scans")
    p.add_argument("--mesh", action="store_true", help="Also generate watertight Poisson mesh (requires Open3D)")
    args = p.parse_args()

    ply_files = sorted(glob.glob(os.path.join(args.dir, "*.ply")))
    if not ply_files:
        print(f"No .ply files found in {args.dir}/")
        return

    n = len(ply_files)
    step_deg = 360.0 / n
    center = np.array([args.center_x, 0.0, args.center_z])
    clouds = []

    for i, path in enumerate(ply_files):
        pts = load_ascii_ply(path)
        if len(pts) == 0:
            continue
        shifted = pts - center
        r_xz = np.hypot(shifted[:, 0], shifted[:, 2])
        shifted = shifted[r_xz <= args.radius]
        R = rot_y(args.direction * i * step_deg)
        rotated = shifted @ R.T
        clouds.append(rotated)
        print(f"Loaded {os.path.basename(path)}: {len(rotated):,} pts (angle {i * step_deg:.1f}°)")

    if not clouds:
        print("No points left after cropping — check --center-x, --center-z, and --radius.")
        return

    if args.refine or args.mesh:
        try:
            import open3d as o3d
        except ImportError:
            print("Open3D not installed (pip install open3d). Saving unrefined NumPy merge instead.")
            save_ply(args.out, np.vstack(clouds))
            return

        merged_pcd = o3d.geometry.PointCloud()
        merged_pcd.points = o3d.utility.Vector3dVector(clouds[0])
        merged_pcd, _ = merged_pcd.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.0)

        for idx in range(1, len(clouds)):
            src = o3d.geometry.PointCloud()
            src.points = o3d.utility.Vector3dVector(clouds[idx])
            src, _ = src.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.0)
            if args.refine:
                reg = o3d.pipelines.registration.registration_icp(
                    src, merged_pcd, max_correspondence_distance=3.0,
                    init=np.eye(4),
                    estimation_method=o3d.pipelines.registration.TransformationEstimationPointToPoint()
                )
                src.transform(reg.transformation)
            merged_pcd += src

        merged_pcd = merged_pcd.voxel_down_sample(voxel_size=0.3)
        o3d.io.write_point_cloud(args.out, merged_pcd, write_ascii=True)
        print(f"Saved refined cloud ({len(merged_pcd.points):,} pts) -> {args.out}")

        if args.mesh:
            merged_pcd.estimate_normals(
                search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=2.0, max_nn=30)
            )
            merged_pcd.orient_normals_consistent_tangent_plane(30)
            mesh, densities = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(merged_pcd, depth=8)
            densities = np.asarray(densities)
            mesh.remove_vertices_by_mask(densities < np.quantile(densities, 0.05))
            mesh_path = os.path.splitext(args.out)[0] + "_mesh.ply"
            o3d.io.write_triangle_mesh(mesh_path, mesh)
            print(f"Saved Poisson mesh -> {mesh_path}")
    else:
        save_ply(args.out, np.vstack(clouds))

if __name__ == "__main__":
    main()
