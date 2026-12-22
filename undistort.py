"""
undistort.py - Apply a saved calibration to remove lens distortion.

Modes:
  - Image mode : python undistort.py --calib results/calibration.yaml --image images/x.png
  - Live mode  : python undistort.py --calib results/calibration.yaml --camera 0

Shows the original and undistorted frames side by side. In image mode the
comparison is saved to results/undistort_compare.png.

--alpha controls cropping: 0 = crop to valid pixels only, 1 = keep all pixels (black borders).

Requires: opencv-python, numpy
"""

import argparse
import os

import cv2
import numpy as np


def parse_args():
    p = argparse.ArgumentParser(description="Undistort images or a live camera stream")
    p.add_argument("--calib", default="results/calibration.yaml", help="calibration YAML from calibrate.py")
    p.add_argument("--image", help="single image to undistort")
    p.add_argument("--camera", type=int, help="camera index for live mode")
    p.add_argument("--alpha", type=float, default=0.0, help="free scaling parameter 0..1")
    p.add_argument("--out", default="results", help="output folder")
    return p.parse_args()


def load_calibration(path):
    fs = cv2.FileStorage(path, cv2.FILE_STORAGE_READ)
    if not fs.isOpened():
        raise SystemExit(f"Cannot open calibration file {path}")
    K = fs.getNode("camera_matrix").mat()
    dist = fs.getNode("dist_coeffs").mat()
    fs.release()
    return K, dist


def build_maps(K, dist, size, alpha):
    """Precompute remap tables once - much faster than cv2.undistort per frame."""
    new_K, roi = cv2.getOptimalNewCameraMatrix(K, dist, size, alpha, size)
    map1, map2 = cv2.initUndistortRectifyMap(K, dist, None, new_K, size, cv2.CV_16SC2)
    return map1, map2


def side_by_side(original, corrected):
    both = np.hstack([original, corrected])
    cv2.putText(both, "original", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    cv2.putText(both, "undistorted", (original.shape[1] + 10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 200, 0), 2)
    return both


def main():
    args = parse_args()
    K, dist = load_calibration(args.calib)
    os.makedirs(args.out, exist_ok=True)

    if args.image:
        img = cv2.imread(args.image)
        if img is None:
            raise SystemExit(f"Cannot read {args.image}")
        size = (img.shape[1], img.shape[0])
        map1, map2 = build_maps(K, dist, size, args.alpha)
        corrected = cv2.remap(img, map1, map2, cv2.INTER_LINEAR)
        both = side_by_side(img, corrected)
        out_path = os.path.join(args.out, "undistort_compare.png")
        cv2.imwrite(out_path, both)
        print(f"Saved {out_path}")
        cv2.imshow("undistort", both)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        return

    if args.camera is None:
        raise SystemExit("Give --image or --camera")

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open camera {args.camera}")
    maps = None
    print("Q/ESC = quit")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if maps is None:
            maps = build_maps(K, dist, (frame.shape[1], frame.shape[0]), args.alpha)
        corrected = cv2.remap(frame, maps[0], maps[1], cv2.INTER_LINEAR)
        cv2.imshow("undistort (live)", side_by_side(frame, corrected))
        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
            break
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
