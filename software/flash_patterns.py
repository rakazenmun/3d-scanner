import argparse
import cv2
from patterns import generate_patterns

parser = argparse.ArgumentParser()
parser.add_argument("--x", type=int, default=0, help="Monitor X offset (e.g. 1920 for 2nd screen)")
parser.add_argument("--delay", type=int, default=250, help="Auto-play speed in ms")
args = parser.parse_args()

patterns = generate_patterns()
win = "Projector"
cv2.namedWindow(win, cv2.WINDOW_NORMAL)
cv2.moveWindow(win, args.x, 0)
cv2.setWindowProperty(win, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

print("Controls: [SPACE] next stripe | [A] auto-play | [ESC] quit")
idx, autoplay = 0, False

while True:
    name, img = patterns[idx]
    cv2.imshow(win, img)
    key = cv2.waitKey(args.delay if autoplay else 0) & 0xFF

    if key == 27:  # ESC
        break
    elif key in (ord("a"), ord("A")):
        autoplay = not autoplay
    elif key == 32 or autoplay:  # SPACE or auto-advance
        idx = (idx + 1) % len(patterns)

cv2.destroyAllWindows()
