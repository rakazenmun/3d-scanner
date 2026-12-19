import numpy as np
from PIL import Image, ImageDraw

DPI = 300
PX_PER_MM = DPI / 25.4

# US Letter landscape (11 x 8.5 in)
W_PX, H_PX = int(11 * DPI), int(8.5 * DPI)
COLS, ROWS = 10, 7          # 9x6 inner corners for OpenCV
SQUARE_MM = 20.0
SQ_PX = int(round(SQUARE_MM * PX_PER_MM))

img = np.full((H_PX, W_PX), 255, dtype=np.uint8)

board_w, board_h = COLS * SQ_PX, ROWS * SQ_PX
x0 = (W_PX - board_w) // 2
y0 = (H_PX - board_h) // 2 - int(10 * PX_PER_MM)

for r in range(ROWS):
    for c in range(COLS):
        if (r + c) % 2 == 0:
            img[y0 + r*SQ_PX : y0 + (r+1)*SQ_PX,
                x0 + c*SQ_PX : x0 + (c+1)*SQ_PX] = 0

pil_img = Image.fromarray(img, mode="L")
draw = ImageDraw.Draw(pil_img)

# 100 mm scale bar to double-check with your calipers after printing
bar_px = int(round(100.0 * PX_PER_MM))
bx0 = (W_PX - bar_px) // 2
by0 = y0 + board_h + int(18 * PX_PER_MM)
draw.rectangle([bx0, by0, bx0 + bar_px, by0 + int(3 * PX_PER_MM)], fill=0)
draw.text((bx0, by0 + int(5 * PX_PER_MM)),
          "SCALE CHECK: This bar must measure exactly 100.0 mm (20.0 mm squares)",
          fill=0)

pil_img.save("calibration_board.pdf", resolution=float(DPI))
print("Saved calibration_board.pdf — print at 100% scale (no fit-to-page).")
