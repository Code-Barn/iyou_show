"""Generate canonical brand assets and favicons for iyou_show with rose palette."""
from pathlib import Path

from PIL import Image, ImageDraw

STATIC_IMG = Path(__file__).resolve().parent.parent / "static" / "img"
STATIC_IMG.mkdir(parents=True, exist_ok=True)

# Colors
ROSE_500 = (244, 63, 94)      # #F43F5E
ROSE_600 = (225, 29, 72)      # #E11D48
ROSE_700 = (190, 18, 60)      # #BE123C
ONYX_DARK = (11, 15, 25)      # #0B0F19
WHITE = (255, 255, 255)
SLATE_100 = (241, 245, 249)

def draw_squircle_stamp(size=512, bg_color=ONYX_DARK, fg_color=ROSE_500, dark_theme=True):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded rectangle background
    corner_radius = int(size * 0.22)
    padding = int(size * 0.05)
    rect = [padding, padding, size - padding, size - padding]
    draw.rounded_rectangle(rect, radius=corner_radius, fill=bg_color)

    # Inner subtle border
    border_width = max(2, int(size * 0.015))
    draw.rounded_rectangle(rect, radius=corner_radius, outline=fg_color, width=border_width)

    # Play symbol + sovereign burst
    cx, cy = size // 2, size // 2
    poly_size = int(size * 0.24)

    # Play triangle pointing right, centered
    offset_x = int(poly_size * 0.15)
    points = [
        (cx - poly_size + offset_x, cy - poly_size),
        (cx - poly_size + offset_x, cy + poly_size),
        (cx + poly_size + offset_x, cy),
    ]
    draw.polygon(points, fill=fg_color)

    # Accent sovereign dot / ring
    dot_radius = int(size * 0.04)
    dot_x = cx + int(poly_size * 0.5)
    dot_y = cy - int(poly_size * 0.7)
    draw.ellipse(
        [dot_x - dot_radius, dot_y - dot_radius, dot_x + dot_radius, dot_y + dot_radius],
        fill=WHITE if dark_theme else ONYX_DARK,
    )

    return img

def main():
    # 512x512
    img_512 = draw_squircle_stamp(512, bg_color=ONYX_DARK, fg_color=ROSE_500, dark_theme=True)
    img_512.save(STATIC_IMG / "icon-512.png")
    img_512.save(STATIC_IMG / "logo_square_dark.png")
    img_512.save(STATIC_IMG / "logo_square.png")
    img_512.save(STATIC_IMG / "logo_dark.png")

    # Light version
    img_light = draw_squircle_stamp(512, bg_color=SLATE_100, fg_color=ROSE_600, dark_theme=False)
    img_light.save(STATIC_IMG / "logo_square_light.png")
    img_light.save(STATIC_IMG / "logo_light.png")

    # 192x192
    img_192 = draw_squircle_stamp(192, bg_color=ONYX_DARK, fg_color=ROSE_500, dark_theme=True)
    img_192.save(STATIC_IMG / "icon-192.png")

    # 64x64
    img_64 = draw_squircle_stamp(64, bg_color=ONYX_DARK, fg_color=ROSE_500, dark_theme=True)
    img_64.save(STATIC_IMG / "logo_square_sm.png")

    # Favicon.ico
    img_32 = draw_squircle_stamp(32, bg_color=ONYX_DARK, fg_color=ROSE_500, dark_theme=True)
    img_32.save(STATIC_IMG / "favicon.ico", format="ICO")

    print(f"Generated brand assets in {STATIC_IMG}")

if __name__ == "__main__":
    main()
