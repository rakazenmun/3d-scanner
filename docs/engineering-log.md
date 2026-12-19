# Engineering Log — Precision 3D Scanner

**Target Accuracy:** ≤ 0.50 mm  
**Architecture:** Structured light (Gray-code + 4-step sinusoidal phase-shifting), Python PC pipeline, Raspberry Pi Pico 2 W motion controller

---

## 2026-12-18 — Calibration Board Verification & Algorithm Simulation

### 1. ChArUco Board Detection (`software/test_webcam_board.py`)
* **Setup:** Printed 7×5 ChArUco board (`DICT_5X5_50`, 25 mm squares, 18.75 mm markers) at 100% scale and tested live detection using the built-in MacBook webcam.
* **Result:** Stable **24/24** corner detection.
* **Issue & Fix:** Hit an assertion failure in OpenCV 5.1.0's `cv2.aruco.drawDetectedCornersCharuco` (`_charucoCorners.total() == _charucoIds.total()`). Replaced the built-in call with direct `cv2.circle()` rendering on the detected corner coordinates. Also ran from macOS Terminal instead of VS Code's integrated terminal to satisfy macOS camera permissions.
* **Artifact:** `docs/images/01_board_detection.png`

---

### 2. Experiment 1: Pure Gray-Code Baseline (`software/sim_graycode.py`)
* **Goal:** Validate ray-plane triangulation math and measure baseline accuracy before physical hardware arrives.
* **Virtual Setup:** 100 mm diameter sphere at $Z = 500\text{ mm}$, 250 mm camera–projector baseline, 1280 px projector width, 11-bit Gray-code (22 frames: 11 normal + 11 inverted) with synthetic Gaussian camera noise ($\sigma = 3.0$).
* **Result:** Rebuilt **20,305** points (`sim_sphere.ply`).
  * **Mean error:** 0.558 mm
  * **95th percentile error:** 1.062 mm
  * **Max error:** 1.311 mm
* **Takeaway:** Pure Gray-code **misses the ≤ 0.50 mm target**. Inspecting the point cloud in Blender revealed clear stair-stepping rings caused by whole-pixel projector quantization.
* **Artifact:** `docs/images/02_graycode_baseline.png`

---

### 3. Experiment 2: Hybrid Gray-Code + Phase-Shifting (`software/sim_hybrid.py`)
* **Hypothesis:** Combining Gray-code (coarse stripe index) with 4-step sinusoidal phase-shifting (16 px period, 90° steps) will resolve sub-pixel projector coordinates and eliminate stair-stepping.
* **Result:** Rebuilt **20,305** points (`sim_sphere_hybrid.ply`) under identical geometry and noise.
  * **Mean error:** 0.048 mm (**11.6× reduction** / −91.4%)
  * **95th percentile error:** 0.117 mm (**9.1× reduction**)
  * **Max error:** 0.262 mm (**5.0× reduction**)
* **Takeaway:** Sub-pixel phase unwrapping eliminated the quantization rings and brought simulated error an order of magnitude below the 0.50 mm requirement, leaving ample margin for real-world lens distortion, projector defocus, and calibration error.
* **Artifact:** `docs/images/03_hybrid_smooth.png`

---

### Summary Comparison

| Method | Points Rebuilt | Mean Error | 95% Error | Max Error | Meets ≤ 0.50 mm Target? |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Pure Gray-Code (11-bit) | 20,305 | 0.558 mm | 1.062 mm | 1.311 mm | No |
| Hybrid (Gray-Code + 4-Step Phase-Shift) | 20,305 | 0.048 mm | 0.117 mm | 0.262 mm | Yes |

### Next Steps
* Finish ordering Phase 1 hardware (add NEMA-17 12V 350 mA stepper motor).
* Build the real pattern generator and fullscreen projector display script.
* Run physical camera–projector calibration once the ELP camera and Magcubic projector arrive.