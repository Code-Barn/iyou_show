"""Process and generate canonical brand assets, favicons, and PWA icons for iyou_show."""
from pathlib import Path

from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_ASSETS = BASE_DIR / "docs" / "assets"
STATIC_IMG = BASE_DIR / "static" / "img"
STATIC_IMG.mkdir(parents=True, exist_ok=True)

LIGHT_SOURCE = DOCS_ASSETS / "show_logo_light_source.jpeg"
DARK_SOURCE = DOCS_ASSETS / "show_logo_dark_source.jpeg"


def main():
    if not LIGHT_SOURCE.exists() or not DARK_SOURCE.exists():
        raise FileNotFoundError("Source images missing in docs/assets/")

    im_light = Image.open(LIGHT_SOURCE).convert("RGBA")
    im_dark = Image.open(DARK_SOURCE).convert("RGBA")

    # 1. static/img/logo_square_light.png (512x512 PNG — light-mode Cancer crab on pure white)
    logo_light_512 = im_light.resize((512, 512), Image.Resampling.LANCZOS)
    logo_light_512.save(STATIC_IMG / "logo_square_light.png", format="PNG", optimize=True)
    logo_light_512.save(STATIC_IMG / "logo_light.png", format="PNG", optimize=True)

    # 2. static/img/logo_square_dark.png (512x512 PNG — full-bleed cosmic dark-mode Cancer crab)
    logo_dark_512 = im_dark.resize((512, 512), Image.Resampling.LANCZOS)
    logo_dark_512.save(STATIC_IMG / "logo_square_dark.png", format="PNG", optimize=True)
    logo_dark_512.save(STATIC_IMG / "logo_dark.png", format="PNG", optimize=True)

    # 3. static/img/logo_square.png (512x512 PNG — master fallback from crisp light-mode emblem)
    logo_light_512.save(STATIC_IMG / "logo_square.png", format="PNG", optimize=True)

    # 4. static/img/logo_square_sm.png (128x128 PNG — compact header badge)
    logo_sm_128 = im_light.resize((128, 128), Image.Resampling.LANCZOS)
    logo_sm_128.save(STATIC_IMG / "logo_square_sm.png", format="PNG", optimize=True)

    # 5. static/img/icon-192.png and static/img/icon-512.png (PWA launcher/maskable icons)
    icon_192 = im_light.resize((192, 192), Image.Resampling.LANCZOS)
    icon_192.save(STATIC_IMG / "icon-192.png", format="PNG", optimize=True)

    icon_512 = im_light.resize((512, 512), Image.Resampling.LANCZOS)
    icon_512.save(STATIC_IMG / "icon-512.png", format="PNG", optimize=True)

    # 6. static/img/favicon.ico (multi-resolution 16x16, 32x32, 48x48 from light-mode emblem)
    fav_sizes = [(16, 16), (32, 32), (48, 48)]
    im_light.save(STATIC_IMG / "favicon.ico", format="ICO", sizes=fav_sizes)

    print(f"Successfully generated all brand assets in {STATIC_IMG}")


if __name__ == "__main__":
    main()
