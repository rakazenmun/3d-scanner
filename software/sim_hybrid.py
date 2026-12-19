import numpy as np

# --- 1. Same Virtual Setup (mm) ---
CAM_W, CAM_H = 640, 480
PROJ_W = 1280
FX_C, FY_C, CX_C, CY_C = 800.0, 800.0, CAM_W / 2, CAM_H / 2
FX_P, CX_P = 1000.0, PROJ_W / 2

C_P = np.array([250.0, 0.0, 0.0])
target = np.array([0.0, 0.0, 500.0])
z_axis = (target - C_P) / np.linalg.norm(target - C_P)
x_axis = np.cross(np.array([0.0, 1.0, 0.0]), z_axis)
x_axis /= np.linalg.norm(x_axis)
y_axis = np.cross(z_axis, x_axis)
R_P = np.vstack([x_axis, y_axis, z_axis])

# --- 2. Same 100 mm Sphere ---
sphere_center = np.array([0.0, 0.0, 500.0])
sphere_radius = 50.0

u, v = np.meshgrid(np.arange(CAM_W), np.arange(CAM_H))
rays = np.stack([(u - CX_C) / FX_C, (v - CY_C) / FY_C, np.ones_like(u)], axis=-1)
rays /= np.linalg.norm(rays, axis=-1, keepdims=True)

oc = -sphere_center
b = np.sum(rays * oc, axis=-1)
c = np.dot(oc, oc) - sphere_radius**2
disc = b**2 - c
hit = disc >= 0

t = -b[hit] - np.sqrt(disc[hit])
P_true = rays[hit] * t[:, None]

P_in_proj = (P_true - C_P) @ R_P.T
u_proj_true = FX_P * (P_in_proj[:, 0] / P_in_proj[:, 2]) + CX_P
u_proj_px = np.clip(np.round(u_proj_true).astype(int), 0, PROJ_W - 1)

rng = np.random.default_rng(42)

# --- 3A. Coarse Position: Black-and-White Stripes (Gray-code) ---
N_BITS = 11
gray_codes = u_proj_px ^ (u_proj_px >> 1)
decoded_gray = np.zeros_like(u_proj_px)
for bit in range(N_BITS - 1, -1, -1):
    stripe = ((gray_codes >> bit) & 1).astype(float)
    img_pos = stripe * 200.0 + 25.0 + rng.normal(0, 3.0, size=stripe.shape)
    img_inv = (1.0 - stripe) * 200.0 + 25.0 + rng.normal(0, 3.0, size=stripe.shape)
    decoded_gray |= ((img_pos > img_inv).astype(int) << bit)

u_gray = decoded_gray.copy()
shift = 1
while shift < N_BITS:
    u_gray ^= (u_gray >> shift)
    shift <<= 1

# --- 3B. Fine Position: 4 Smooth Wave Stripes (Phase-Shifting) ---
PERIOD = 16.0  # One wave every 16 projector pixels
true_phase = 2.0 * np.pi * (u_proj_true / PERIOD)

waves = []
for step in range(4):
    # Shift each wave by 90 degrees (pi/2)
    img = 125.0 + 100.0 * np.cos(true_phase + step * (np.pi / 2.0))
    img += rng.normal(0, 3.0, size=img.shape)  # Same camera noise
    waves.append(img)

# Recover exact fractional position inside the 16-pixel wave
wrapped_phase = np.arctan2(waves[3] - waves[1], waves[0] - waves[2]) % (2.0 * np.pi)
u_frac = (wrapped_phase / (2.0 * np.pi)) * PERIOD

# Combine coarse stripe + fine wave
wave_index = np.round((u_gray + 0.5 - u_frac) / PERIOD)
u_hybrid = wave_index * PERIOD + u_frac

# --- 4. Rebuild 3D Points ---
a = (u_hybrid - CX_P) / FX_P
n_proj = np.stack([np.ones_like(a), np.zeros_like(a), -a], axis=-1)
n_world = n_proj @ R_P

d_c = rays[hit]
s = (n_world @ C_P) / np.sum(n_world * d_c, axis=-1)
P_rebuilt = d_c * s[:, None]

# --- 5. Measure Accuracy & Save ---
errors = np.linalg.norm(P_rebuilt - P_true, axis=-1)
print(f"Points rebuilt:  {len(P_rebuilt):,}")
print(f"Mean error:      {errors.mean():.3f} mm")
print(f"95% error under: {np.percentile(errors, 95):.3f} mm")
print(f"Max error:       {errors.max():.3f} mm")

out_path = "sim_sphere_hybrid.ply"
with open(out_path, "w") as f:
    f.write(f"ply\nformat ascii 1.0\nelement vertex {len(P_rebuilt)}\n")
    f.write("property float x\nproperty float y\nproperty float z\nend_header\n")
    for p in P_rebuilt:
        f.write(f"{p[0]:.3f} {p[1]:.3f} {p[2]:.3f}\n")
print(f"Saved smooth 3D point cloud to {out_path}")