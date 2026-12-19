import cv2

aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_50)
board = cv2.aruco.CharucoBoard((7, 5), 0.025, 0.01875, aruco_dict)
detector = cv2.aruco.CharucoDetector(board)

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise RuntimeError("Could not open webcam. Check macOS Camera permissions for Terminal.")

print("Hold your printed board up to the camera. Press 'q' to quit.")

while True:
    ok, frame = cap.read()
    if not ok:
        break

    corners, ids, marker_corners, marker_ids = detector.detectBoard(frame)

    if marker_ids is not None:
        cv2.aruco.drawDetectedMarkers(frame, marker_corners, marker_ids)

    n_corners = 0 if ids is None else len(ids)
    if corners is not None and ids is not None and n_corners > 0:
        for pt in corners.reshape(-1, 2):
            cv2.circle(frame, (int(pt[0]), int(pt[1])), 5, (0, 255, 0), -1)

    color = (0, 255, 0) if n_corners >= 12 else (0, 165, 255)
    cv2.putText(frame, f"Corners: {n_corners}/24", (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

    cv2.imshow("Board Test (press q to quit)", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()