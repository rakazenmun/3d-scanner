import numpy as np

PROJ_W, PROJ_H = 1280, 720
PERIOD = 16  # 1280 / 16 = 80 smooth wave cycles across the screen
N_BITS = 8   # 8 bits handles half-periods cleanly (eliminates edge jumps)

def generate_patterns():
    """Returns a list of (name, uint8 2D image) tuples for the projector."""
    x = np.arange(PROJ_W, dtype=np.float32)
    patterns = [
        ("white", np.full((PROJ_H, PROJ_W), 255, dtype=np.uint8)),
        ("black", np.zeros((PROJ_H, PROJ_W), dtype=np.uint8)),
    ]

    # Gray-code stripes (normal + inverted pairs so shadows don't fool the code)
    half_idx = (x // (PERIOD // 2)).astype(np.int32)
    gray = half_idx ^ (half_idx >> 1)
    for b in range(N_BITS - 1, -1, -1):
        bit = ((gray >> b) & 1).astype(np.uint8) * 255
        img = np.tile(bit, (PROJ_H, 1))
        patterns.append((f"gray_{b}_pos", img))
        patterns.append((f"gray_{b}_neg", 255 - img))

    # 4-step smooth sine waves
    for step in range(4):
        wave = 127.5 + 127.5 * np.cos(2 * np.pi * x / PERIOD - step * np.pi / 2)
        img = np.tile(np.clip(wave, 0, 255).astype(np.uint8), (PROJ_H, 1))
        patterns.append((f"phase_{step}", img))

    return patterns

def decode_patterns(imgs):
    """Takes a dict of {name: grayscale float image} and returns (proj_x, valid_mask)."""
    white, black = imgs["white"], imgs["black"]

    # Decode 8-bit Gray code -> binary half-period index
    gray_val = np.zeros(white.shape, dtype=np.int32)
    for b in range(N_BITS - 1, -1, -1):
        bit = (imgs[f"gray_{b}_pos"] > imgs[f"gray_{b}_neg"]).astype(np.int32)
        gray_val |= (bit << b)

    g8 = gray_val.copy()
    shift = 1
    while shift < N_BITS:
        g8 ^= (g8 >> shift)
        shift <<= 1

    k1 = g8 >> 1
    k2 = (g8 + 1) >> 1

    # Decode 4-step wave phase (0 to 2*pi)
    i0, i1, i2, i3 = imgs["phase_0"], imgs["phase_1"], imgs["phase_2"], imgs["phase_3"]
    phi = np.mod(np.arctan2(i1 - i3, i0 - i2), 2 * np.pi)

    # Combine coarse Gray-code + fine wave phase without boundary spikes
    k = np.where(phi < np.pi / 2, k2, np.where(phi >= 1.5 * np.pi, k2 - 1, k1))
    proj_x = (k + phi / (2 * np.pi)) * PERIOD

    # Mask out background / shadows with weak signal
    amplitude = 0.5 * np.hypot(i0 - i2, i1 - i3)
    valid = ((white - black) > 25) & (amplitude > 10) & (proj_x >= 0) & (proj_x < PROJ_W)
    return proj_x, valid
