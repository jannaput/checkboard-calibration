# checkboard-calibration

Camera calibration with a planar checkerboard using OpenCV: capture images, estimate the camera's intrinsic parameters and lens distortion, check the quality with reprojection error, and remove distortion from images or a live stream.

This is the first building block of a larger plan: **calibrating a thermal camera and an RGB camera together** (intrinsic + extrinsic) so their images can be fused for victim detection in search-and-rescue robotics.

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

- [ ] Real-camera results and before/after images
- [ ] Repeatability test (several independent calibrations)
- [ ] Thermal camera intrinsic calibration with a heated / high-emissivity-contrast target
- [ ] Thermal–RGB extrinsic calibration (`cv2.stereoCalibrate`) and image registration
- [ ] Hardware time synchronization between cameras
- [ ] ROS 2 node publishing `camera_info`

## References

- Z. Zhang, "A flexible new technique for camera calibration," *IEEE TPAMI*, 22(11), 2000.
- OpenCV documentation: Camera Calibration tutorial (`calib3d` module).
