import struct
import zlib
from pathlib import Path

# Output to miniapp/src/assets/tab (not scripts/src/...)
ROOT = Path(__file__).resolve().parent.parent / "src" / "assets" / "tab"
ROOT.mkdir(parents=True, exist_ok=True)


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


icons = {
    "home": (47, 84, 235),
    "buckets": (16, 185, 129),
    "ledger": (245, 158, 11),
    "analysis": (139, 92, 246),
}

for name, color in icons.items():
    data = png_bytes(40, 40, color)
    (ROOT / f"{name}.png").write_bytes(data)
    (ROOT / f"{name}-active.png").write_bytes(data)

print("tab icons generated")
