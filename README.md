# checkboard-calibration

Camera calibration with a planar checkerboard using OpenCV: capture images, estimate the camera's intrinsic parameters and lens distortion, check the quality with reprojection error, and remove distortion from images or a live stream.

> **Status: work in progress.** The pipeline has been validated on synthetic images; real-camera results are being collected.

This is the first building block of my research proposal, *Thermal–Depth Sensor Fusion for Breathing-Based Victim Detection and Localization on Mobile Search-and-Rescue Robots*: **calibrating a radiometric thermal camera and an RGB-D camera together** (intrinsic, extrinsic and temporal) so that breathing cues from both sensors can be fused and each detected person can be localized in 3D.

## What it does

| Script | Purpose |
|---|---|
| `capture.py` | Live camera preview with checkerboard corner detection; press SPACE to save frames |
| `calibrate.py` | Detects corners, refines them to sub-pixel accuracy, solves for the camera matrix **K** and distortion coefficients, reports RMS and per-image reprojection error, flags outlier images, saves results to YAML/JSON |
| `undistort.py` | Loads the calibration and shows original vs. undistorted output (single image or live camera) |

## Requirements

- Python 3.8+
- A webcam or USB camera
- A printed checkerboard (e.g. 10 × 7 squares → **9 × 6 inner corners**), glued flat on stiff cardboard

```bash
pip install -r requirements.txt
```

## Usage

```bash
# 1. Capture 15–30 images with varied board poses
python capture.py --cols 9 --rows 6 --camera 0 --out images

# 2. Calibrate (measure your printed square size in mm with a ruler!)
python calibrate.py --images images --cols 9 --rows 6 --square 25 --out results

# 3. Check the result
python undistort.py --calib results/calibration.yaml --image images/<one_image>.png
python undistort.py --calib results/calibration.yaml --camera 0      # live
```

`--cols` / `--rows` are the number of **inner corners**, not squares.

## The model in brief

A 3D point on the board is projected to pixel coordinates with the pinhole model:

```
s · [u, v, 1]^T = K · [R | t] · [X, Y, Z, 1]^T

K = | fx   0  cx |
    |  0  fy  cy |
    |  0   0   1 |
```

Lens distortion is modelled with radial (k1, k2, k3) and tangential (p1, p2) coefficients. Because the board is planar (Z = 0) and its geometry is known, each image gives a homography; with enough views at different orientations, `cv2.calibrateCamera` (Zhang's method + Levenberg–Marquardt refinement) recovers K, the distortion coefficients, and one pose (R, t) per image.

## Calibration procedure (tips that matter)

1. **Board flat and rigid.** Any bending violates the planar assumption.
2. **Measure the square size** on the actual print. Printers rescale; this sets the metric scale of `t`.
3. **Cover the whole image**, including corners and edges, where distortion is strongest.
4. **Vary the orientation**: tilt the board up to ~45° in different directions and change the distance. Frontal-only views make focal length and principal point poorly constrained.
5. **Fixed focus and zoom.** Disable autofocus if possible; changing focus changes K.
6. **Good, even lighting**, no motion blur, no glare on the board.
7. Remove images flagged as outliers and recalibrate.

## Typical error sources

| Source | Symptom |
|---|---|
| Wrong `--cols/--rows` | Board never detected |
| Board not flat / glossy print | High RMS, outlier images |
| Too few or too similar poses | Unstable fx/fy, cx/cy far from image centre |
| Motion blur, autofocus changes | Inconsistent per-image error |
| Wrong square size | Correct K and distortion, but wrong translation scale |

## How to judge the result

- **RMS reprojection error** < 0.5 px is good; < 1.0 px is acceptable for a webcam.
- `cx, cy` should be near the image centre; `fx ≈ fy` for square pixels.
- In `undistort.py`, straight lines (door frames, table edges) should look straight.
- Repeat calibration with a different image set: K should agree within a few percent.

## Validation

The pipeline was checked on synthetic images rendered with a known camera (fx = fy = 900, cx = 640, cy = 360, k1 = −0.25, k2 = 0.08). The estimate recovered fx ≈ 900.4, cx ≈ 639.8, cy ≈ 360.1, k1 ≈ −0.250 with RMS ≈ 0.05 px.

## Results (real camera)

_To be added: camera model, number of images, RMS error, K, distortion coefficients, before/after image._

## Roadmap

The roadmap follows Section 4.1 (Calibration and synchronization) of the research proposal.

**Stage 1 – RGB camera intrinsics (this repository)**

- [x] Checkerboard capture, sub-pixel corner detection and intrinsic calibration (Zhang's method)
- [x] Reprojection-error analysis with outlier flagging; undistortion
- [x] Validation on synthetic images with a known camera
- [ ] Real-camera results and before/after images
- [ ] Repeatability test (several independent calibrations)

**Stage 2 – Thermal camera**

- [ ] Thermal intrinsic calibration; compare a heated checkerboard with a two-material target (low-emissivity aluminium squares on a high-emissivity backing)

**Stage 3 – Thermal ↔ RGB-D**

- [ ] Extrinsic calibration between the thermal camera and the RGB-D colour/depth frame
- [ ] Depth-based registration: back-project each depth pixel to 3D and project it into the thermal image, so thermal values are assigned correctly at any distance
- [ ] Time synchronization (hardware or software timestamps) and timing-offset measurement (ms)
- [ ] Cross-modal alignment error on test targets at 1–5 m

**Stage 4 – Robot integration**

- [ ] ROS 2 node publishing calibrated, synchronized thermal and RGB-D streams (`camera_info`, aligned images)

## References

- Z. Zhang, "A flexible new technique for camera calibration," *IEEE TPAMI*, 22(11), 2000.
- OpenCV documentation: Camera Calibration tutorial (`calib3d` module).
