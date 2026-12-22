"""
capture.py - Capture checkerboard images from a camera for calibration.

Shows a live preview with detected checkerboard corners. Press SPACE to save
a frame (only when the full board is detected), Q or ESC to quit.

Usage:
    python capture.py --cols 9 --rows 6 --camera 0 --out images

Requires: opencv-python, numpy
"""

import argparse
import os
import time

import cv2


def parse_args():
    p = argparse.ArgumentParser(description="Capture checkerboard images for camera calibration")
    p.add_argument("--cols", type=int, default=9, help="number of INNER corners per row (default 9)")
    p.add_argument("--rows", type=int, default=6, help="number of INNER corners per column (default 6)")
    p.add_argument("--camera", type=int, default=0, help="camera index (default 0)")
    p.add_argument("--width", type=int, default=1280, help="requested frame width")
    p.add_argument("--height", type=int, default=720, help="requested frame height")
    p.add_argument("--out", default="images", help="output folder for captured images")
    return p.parse_args()


def main():
    args = parse_args()
    pattern = (args.cols, args.rows)
    os.makedirs(args.out, exist_ok=True)

    cap = cv2.VideoCapture(args.camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open camera {args.camera}")

    # Fast detection flags for the live preview
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE | cv2.CALIB_CB_FAST_CHECK
    saved = 0
    print("SPACE = save frame (board must be detected), Q/ESC = quit")

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Frame grab failed")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        found, corners = cv2.findChessboardCorners(gray, pattern, flags)

        preview = frame.copy()
        if found:
            cv2.drawChessboardCorners(preview, pattern, corners, found)
        status = "DETECTED" if found else "not detected"
        color = (0, 200, 0) if found else (0, 0, 255)
        cv2.putText(preview, f"Board: {status} | saved: {saved}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        cv2.imshow("capture - checkerboard", preview)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord(" "):
            if found:
                # Save the clean frame (without drawings) for calibration
                name = os.path.join(args.out, f"calib_{time.strftime('%Y%m%d_%H%M%S')}_{saved:02d}.png")
                cv2.imwrite(name, frame)
                saved += 1
                print(f"saved {name}")
            else:
                print("board not detected - frame not saved")

    cap.release()
    cv2.destroyAllWindows()
    print(f"Done. {saved} images saved to '{args.out}'. Aim for 15-30 images with varied poses.")


if __name__ == "__main__":
    main()
