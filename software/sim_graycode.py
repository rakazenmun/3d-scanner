import numpy as np

# --- 1. Virtual Camera & Projector Setup (all units in mm) ---
CAM_W, CAM_H = 640, 480
PROJ_W = 1280
FX_C, FY_C, CX_C, CY_C = 800.0, 800.0, CAM_W / 2, CAM_H / 2
FX_P, CX_P = 1000.0, PROJ_W / 2

# Camera sits at (0, 0, 0). Projector sits 250 mm to the right, aimed at (0, 0, 500)
C_P = np.array([250.0, 0.0, 0.0])
target = np.array([0.0, 0.0, 500.0])
z_axis = (target - C_P) / np.linalg.norm(target - C_P)
x_axis = np.cross(np.array([0.0, 1.0, 0.0]), z_axis)
x_axis /= np.linalg.norm(x_axis)
y_axis = np.cross(z_axis, x_axis)
R_P = np.vstack([x_axis, y_axis, z_axis])  # World -> Projector rotation

# --- 2. Create a Virtual 100 mm Sphere at Z = 500 mm ---
sphere_center = np.array([0.0, 0.0, 500.0])
sphere_radius = 50.0

u, v = np.meshgrid(np.arange(CAM_W), np.arange(CAM_H))
rays = np.stack([(u - CX_C) / FX_C, (v - CY_C) / FY_C, np.ones_like(u)], axis=-1)
rays /= np.linalg.norm(rays, axis=-1, keepdims=True)

# Find where each camera pixel hits the sphere
oc = -sphere_center
b = np.sum(rays * oc, axis=-1)
c = np.dot(oc, oc) - sphere_radius**2
disc = b**2 - c
hit = disc >= 0

t = -b[hit] - np.sqrt(disc[hit])
P_true = rays[hit] * t[:, None]  # Ground-truth 3D points (mm)

# --- 3. Project Gray-Code Stripes onto the Sphere ---
P_in_proj = (P_true - C_P) @ R_P.T
u_proj_true = FX_P * (P_in_proj[:, 0] / P_in_proj[:, 2]) + CX_P
u_proj_px = np.clip(np.round(u_proj_true).astype(int), 0, PROJ_W - 1)

N_BITS = 11  # 2^11 = 2048 > 1280 projector columns
gray_codes = u_proj_px ^ (u_proj_px >> 1)

# Simulate taking 22 photos (11 normal + 11 inverted) with slight camera noise
rng = np.random.default_rng(42)
decoded_gray = np.zeros_like(u_proj_px)
for bit in range(N_BITS - 1, -1, -1):
    stripe = ((gray_codes >> bit) & 1).astype(float)
    img_pos = stripe * 200.0 + 25.0 + rng.normal(0, 3.0, size=stripe.shape)
    img_inv = (1.0 - stripe) * 200.0 + 25.0 + rng.normal(0, 3.0, size=stripe.shape)
    decoded_gray |= ((img_pos > img_inv).astype(int) << bit)

# Convert Gray-code back to projector column number
u_proj_dec = decoded_gray.copy()
shift = 1
while shift < N_BITS:
    u_proj_dec ^= (u_proj_dec >> shift)
    shift <<= 1

# --- 4. Rebuild 3D Points (Triangulation) ---
a = (u_proj_dec + 0.5 - CX_P) / FX_P  # +0.5 = pixel center
n_proj = np.stack([np.ones_like(a), np.zeros_like(a), -a], axis=-1)
n_world = n_proj @ R_P

d_c = rays[hit]
s = (n_world @ C_P) / np.sum(n_world * d_c, axis=-1)
P_rebuilt = d_c * s[:, None]

# --- 5. Measure Accuracy & Save 3D File ---
errors = np.linalg.norm(P_rebuilt - P_true, axis=-1)
print(f"Points rebuilt:  {len(P_rebuilt):,}")
print(f"Mean error:      {errors.mean():.3f} mm")
print(f"95% error under: {np.percentile(errors, 95):.3f} mm")
print(f"Max error:       {errors.max():.3f} mm")

out_path = "sim_sphere.ply"
with open(out_path, "w") as f:
    f.write(f"ply\nformat ascii 1.0\nelement vertex {len(P_rebuilt)}\n")
    f.write("property float x\nproperty float y\nproperty float z\nend_header\n")
    for p in P_rebuilt:
        f.write(f"{p[0]:.3f} {p[1]:.3f} {p[2]:.3f}\n")
print(f"Saved 3D point cloud to {out_path}")