"""Generate WeChat tabBar icons into src/assets/tab (and dist/assets/tab).

Uses repo picture/1-4.png when available.
Never overwrites existing real icons with fallback squares.
"""

from __future__ import annotations

import shutil
import struct
import sys
import zlib
from pathlib import Path

MINIAPP_ROOT = Path(__file__).resolve().parent.parent
OUT = MINIAPP_ROOT / "src" / "assets" / "tab"
DIST_OUT = MINIAPP_ROOT / "dist" / "assets" / "tab"
PICTURE = MINIAPP_ROOT.parent / "picture"

MAPPING = {
    "1.png": "home",
    "2.png": "buckets",
    "3.png": "ledger",
    "4.png": "analysis",
}

SIZE = 81
TOLERANCE = 18
MIN_REAL_ICON_BYTES = 500


def png_bytes(w: int, h: int, rgb: tuple[int, int, int]) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    compressed = zlib.compress(raw, 9)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )


def trim_rgba(im):
    from PIL import Image

    rgba = im.convert("RGBA")
    bg = rgba.getpixel((0, 0))[:3]

    def dist(px):
        return sum(abs(px[i] - bg[i]) for i in range(3))

    w, h = rgba.size
    mask = Image.new("L", (w, h), 0)
    px = rgba.load()
    mp = mask.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a > 10 and dist((r, g, b)) > TOLERANCE:
                mp[x, y] = 255
    bbox = mask.getbbox()
    return rgba.crop(bbox) if bbox else rgba


def fit_square(im, size: int):
    from PIL import Image

    w, h = im.size
    side = max(w, h)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(im, ((side - w) // 2, (side - h) // 2), im)
    resized = canvas.resize((size, size), Image.Resampling.LANCZOS)
    # WeChat tabBar: flatten onto white, save as RGB (no alpha)
    flat = Image.new("RGB", (size, size), (255, 255, 255))
    flat.paste(resized, mask=resized.split()[3])
    return flat


def save_icon(im, path: Path) -> None:
    im.save(path, format="PNG", optimize=True)


def copy_to_dist() -> None:
    if not OUT.is_dir():
        return
    DIST_OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"):
        shutil.copy2(f, DIST_OUT / f.name)


def has_real_icons() -> bool:
    probe = OUT / "home.png"
    return probe.is_file() and probe.stat().st_size >= MIN_REAL_ICON_BYTES


def from_picture() -> bool:
    try:
        from PIL import Image, ImageEnhance
    except ImportError:
        print("WARN: Pillow not installed; cannot read picture/")
        return False

    if not PICTURE.is_dir():
        print(f"WARN: picture dir not found: {PICTURE}")
        return False

    missing = [name for name in MAPPING if not (PICTURE / name).exists()]
    if missing:
        print(f"WARN: picture/ missing {missing}")
        return False

    OUT.mkdir(parents=True, exist_ok=True)
    for src_name, base in MAPPING.items():
        icon = fit_square(trim_rgba(Image.open(PICTURE / src_name)), SIZE)
        normal = ImageEnhance.Color(icon).enhance(0.72)
        normal = ImageEnhance.Brightness(normal).enhance(0.98)
        active = ImageEnhance.Color(icon).enhance(1.05)
        save_icon(normal, OUT / f"{base}.png")
        save_icon(active, OUT / f"{base}-active.png")
        print(f"  {base}: { (OUT / f'{base}.png').stat().st_size } bytes")
    copy_to_dist()
    return True


def fallback_squares() -> None:
    colors = {
        "home": (47, 84, 235),
        "buckets": (16, 185, 129),
        "ledger": (245, 158, 11),
        "analysis": (139, 92, 246),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    for name, color in colors.items():
        data = png_bytes(81, 81, color)
        (OUT / f"{name}.png").write_bytes(data)
        (OUT / f"{name}-active.png").write_bytes(data)
    copy_to_dist()
    print("tab icons: fallback colored squares (dev only)")


def main() -> None:
    print(f"Generating tab icons -> {OUT}")
    if from_picture():
        print("tab icons: OK (from picture/)")
        return

    if has_real_icons():
        print("tab icons: kept existing icons (picture/ unavailable)")
        copy_to_dist()
        return

    fallback_squares()
    print("WARN: Add picture/1-4.png and re-run npm run gen:icons", file=sys.stderr)


if __name__ == "__main__":
    main()
