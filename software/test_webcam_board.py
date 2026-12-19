import argparse
import cv2

INNER_COLS = 9  # 10x7 checkerboard -> 9x6 inner corners
INNER_ROWS = 6


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cam", type=int, default=1, help="Camera index (try 1 or 0 on macOS)")
    args = p.parse_args()

    cap = cv2.VideoCapture(args.cam)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {args.cam}")

    print(f"Opened camera {args.cam}. Hold your printed board up to the camera. Press 'q' or ESC to quit.")
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)

    while True:
        ret, frame = cap.read()
        if not ret:
            continue  # Wait for macOS webcam warm-up frames instead of exiting

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        found, corners = cv2.findChessboardCorners(gray, (INNER_COLS, INNER_ROWS), None)

        if found:
            corners = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)
            cv2.drawChessboardCorners(frame, (INNER_COLS, INNER_ROWS), corners, found)
            cv2.putText(frame, "BOARD DETECTED (9x6)", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
        else:
            cv2.putText(frame, "Searching for 9x6 corners...", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 140, 255), 2)

        cv2.imshow("Calibration Board Test", frame)
        key = cv2.waitKey(1) & 0xFF
        if key in (27, ord("q"), ord("Q")):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()