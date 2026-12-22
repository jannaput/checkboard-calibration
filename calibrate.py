"""
calibrate.py - Estimate camera intrinsics and lens distortion from checkerboard images.

Pipeline:
  1. Detect inner corners in every image (findChessboardCorners)
  2. Refine corners to sub-pixel accuracy (cornerSubPix)
  3. Solve for camera matrix K and distortion coefficients (calibrateCamera)
  4. Report RMS and per-image reprojection error, flag outlier images
  5. Save results to YAML (OpenCV FileStorage) and JSON

Usage:
    python calibrate.py --images images --cols 9 --rows 6 --square 25 --out results

Requires: opencv-python, numpy
"""

import argparse
import glob
import json
import os

import cv2
import numpy as np


def parse_args():
    p = argparse.ArgumentParser(description="Camera calibration from checkerboard images")
    p.add_argument("--images", default="images", help="folder with calibration images")
    p.add_argument("--cols", type=int, default=9, help="number of INNER corners per row")
    p.add_argument("--rows", type=int, default=6, help="number of INNER corners per column")
    p.add_argument("--square", type=float, default=25.0, help="square size in mm (measure your print!)")
    p.add_argument("--out", default="results", help="output folder")
    p.add_argument("--show", action="store_true", help="show each detection while processing")
    return p.parse_args()


def object_points(cols, rows, square):
    """3D corner coordinates on the board plane (Z = 0), in mm."""
    objp = np.zeros((rows * cols, 3), np.float32)
    objp[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square
    return objp


def main():
    args = parse_args()
    pattern = (args.cols, args.rows)
    os.makedirs(args.out, exist_ok=True)

    paths = sorted(glob.glob(os.path.join(args.images, "*.png")) +
                   glob.glob(os.path.join(args.images, "*.jpg")) +
                   glob.glob(os.path.join(args.images, "*.jpeg")))
    if not paths:
        raise SystemExit(f"No images found in '{args.images}'")

    objp = object_points(args.cols, args.rows, args.square)
    obj_pts, img_pts, used = [], [], []
    image_size = None
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-3)
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE

    for path in paths:
        img = cv2.imread(path)
        if img is None:
            print(f"[skip] cannot read {path}")
            continue
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        if image_size is None:
            image_size = gray.shape[::-1]  # (width, height)
        elif gray.shape[::-1] != image_size:
            print(f"[skip] {path}: size {gray.shape[::-1]} differs from {image_size}")
            continue

        found, corners = cv2.findChessboardCorners(gray, pattern, flags)
        if not found:
            print(f"[skip] board not found in {os.path.basename(path)}")
            continue

        corners = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)
        obj_pts.append(objp)
        img_pts.append(corners)
        used.append(path)

        if args.show:
            vis = img.copy()
            cv2.drawChessboardCorners(vis, pattern, corners, found)
            cv2.imshow("detection", vis)
            cv2.waitKey(300)

    cv2.destroyAllWindows()
    print(f"Board detected in {len(used)}/{len(paths)} images")
    if len(used) < 10:
        print("WARNING: fewer than 10 usable images - results may be unstable")
    if len(used) < 3:
        raise SystemExit("Need at least 3 usable images")

    rms, K, dist, rvecs, tvecs = cv2.calibrateCamera(obj_pts, img_pts, image_size, None, None)

    # Per-image reprojection error (mean pixel distance)
    per_image = []
    for objp_i, imgp_i, rvec, tvec, path in zip(obj_pts, img_pts, rvecs, tvecs, used):
        proj, _ = cv2.projectPoints(objp_i, rvec, tvec, K, dist)
        err = float(np.linalg.norm(imgp_i.reshape(-1, 2) - proj.reshape(-1, 2), axis=1).mean())
        per_image.append((os.path.basename(path), err))

    errs = np.array([e for _, e in per_image])
    threshold = errs.mean() + 2 * errs.std()

    print("\n=== Calibration result ===")
    print(f"Image size        : {image_size[0]} x {image_size[1]}")
    print(f"RMS reproj. error : {rms:.4f} px  (good: < 0.5 px, acceptable: < 1.0 px)")
    print(f"fx, fy            : {K[0, 0]:.2f}, {K[1, 1]:.2f}")
    print(f"cx, cy            : {K[0, 2]:.2f}, {K[1, 2]:.2f}")
    print(f"Distortion (k1 k2 p1 p2 k3): {np.round(dist.ravel(), 5).tolist()}")
    print("\nPer-image mean error (px):")
    for name, e in per_image:
        flag = "  <-- outlier, consider removing" if e > threshold else ""
        print(f"  {name:40s} {e:.4f}{flag}")

    # Save results
    yaml_path = os.path.join(args.out, "calibration.yaml")
    fs = cv2.FileStorage(yaml_path, cv2.FILE_STORAGE_WRITE)
    fs.write("image_width", image_size[0])
    fs.write("image_height", image_size[1])
    fs.write("camera_matrix", K)
    fs.write("dist_coeffs", dist)
    fs.write("rms_reprojection_error", float(rms))
    fs.release()

    summary = {
        "image_size": list(image_size),
        "pattern_inner_corners": [args.cols, args.rows],
        "square_size_mm": args.square,
        "images_used": len(used),
        "rms_reprojection_error_px": float(rms),
        "camera_matrix": K.tolist(),
        "dist_coeffs": dist.ravel().tolist(),
        "per_image_error_px": {n: e for n, e in per_image},
    }
    with open(os.path.join(args.out, "calibration.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\nSaved {yaml_path} and calibration.json")


if __name__ == "__main__":
    main()
