"""Generates crisp, studio-grade 1024x1024 circular-safe channel avatars/logos
for all 3 Koshvyuh YouTube, Instagram, and Facebook channels using Kuber's
locked transparent cutout and distinct per-language brand rings.
"""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
POSES = ROOT / "assets" / "character" / "poses"
OUT = ROOT / "assets" / "branding"
SIZE = 1024

CHANNELS = [
    {
        "slug": "koshvyuh-global-en",
        "title": "Koshvyuh Global",
        "pill": "EN",
        "ring_a": (245, 158, 11),   # Amber gold
        "ring_b": (16, 185, 129),   # Emerald
        "glow": (16, 185, 129),
        "bg_top": (7, 22, 24),
        "bg_bot": (4, 11, 14),
        "pose": "explain.png",
    },
    {
        "slug": "koshvyuh-hindi-hi",
        "title": "कोषव्यूह (Koshvyuh)",
        "pill": "HI",
        "ring_a": (251, 146, 60),   # Saffron
        "ring_b": (20, 184, 166),   # Teal
        "glow": (251, 146, 60),
        "bg_top": (12, 22, 26),
        "bg_bot": (5, 10, 14),
        "pose": "hook_point.png",
    },
    {
        "slug": "koshvyuh-tamil-ta",
        "title": "கோஷ்வியூஹ் (Koshvyuh Tamil)",
        "pill": "TA",
        "ring_a": (251, 191, 36),   # Warm gold
        "ring_b": (45, 212, 191),   # Cyan-emerald
        "glow": (45, 212, 191),
        "bg_top": (6, 23, 27),
        "bg_bot": (4, 10, 14),
        "pose": "win.png",
    },
]


def load_bold_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_gradient_bg(top: tuple[int, int, int], bot: tuple[int, int, int], glow: tuple[int, int, int]) -> Image.Image:
    y = np.linspace(0.0, 1.0, SIZE)[:, None]
    x = np.linspace(0.0, 1.0, SIZE)[None, :]
    r = top[0] * (1 - y) + bot[0] * y
    g = top[1] * (1 - y) + bot[1] * y
    b = top[2] * (1 - y) + bot[2] * y

    dist = np.sqrt((x - 0.5) ** 2 + (y - 0.44) ** 2)
    halo = np.clip(1.0 - dist / 0.52, 0.0, 1.0) ** 2.2 * 0.48
    r = np.clip(r + glow[0] * halo, 0, 255)
    g = np.clip(g + glow[1] * halo, 0, 255)
    b = np.clip(b + glow[2] * halo, 0, 255)

    arr = np.dstack([r, g, b, np.full_like(r, 255.0)]).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def draw_gradient_ring(canvas: Image.Image, c1: tuple[int, int, int], c2: tuple[int, int, int]) -> None:
    ring_layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    arr = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    cx = cy = SIZE / 2.0
    dx, dy = xx - cx, yy - cy
    dist = np.sqrt(dx * dx + dy * dy)
    ang = (np.arctan2(dy, dx) + math.pi) / (2.0 * math.pi)

    outer_r = SIZE * 0.485
    inner_r = SIZE * 0.452
    mask = (dist >= inner_r) & (dist <= outer_r)

    t = 0.5 + 0.5 * np.sin(ang * 2.0 * math.pi - math.pi / 4.0)
    arr[mask, 0] = (c1[0] * (1 - t[mask]) + c2[0] * t[mask]).astype(np.uint8)
    arr[mask, 1] = (c1[1] * (1 - t[mask]) + c2[1] * t[mask]).astype(np.uint8)
    arr[mask, 2] = (c1[2] * (1 - t[mask]) + c2[2] * t[mask]).astype(np.uint8)
    arr[mask, 3] = 255

    ring_layer = Image.fromarray(arr, mode="RGBA")
    glow_layer = ring_layer.filter(ImageFilter.GaussianBlur(radius=14))
    canvas.alpha_composite(glow_layer)
    canvas.alpha_composite(ring_layer)


def generate_logo(cfg: dict) -> Path:
    base = make_gradient_bg(cfg["bg_top"], cfg["bg_bot"], cfg["glow"])

    # Subtle geometric diamond watermark behind Kuber (fintech brand mark)
    draw = ImageDraw.Draw(base)
    cx, cy = SIZE // 2, int(SIZE * 0.46)
    for r, alpha in ((340, 26), (260, 18)):
        pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
        draw.polygon(pts, outline=(*cfg["ring_a"], alpha), width=3)

    # Kuber bust portrait — zoomed cleanly for maximum clarity in small circular avatars
    kuber = Image.open(POSES / cfg["pose"]).convert("RGBA")
    kw, kh = kuber.size
    # Clean crop box per pose so zero stray fingertips touch the circular border
    crops = {
        "explain.png": (0.26, 0.03, 0.80, 0.78),
        "hook_point.png": (0.12, 0.03, 0.84, 0.78),
        "win.png": (0.26, 0.03, 0.80, 0.78),
    }
    cx0, cy0, cx1, cy1 = crops.get(cfg["pose"], (0.22, 0.03, 0.82, 0.78))
    crop = kuber.crop((int(kw * cx0), int(kh * cy0), int(kw * cx1), int(kh * cy1)))
    target_h = int(SIZE * 0.78)
    target_w = int(crop.width * (target_h / crop.height))
    crop = crop.resize((target_w, target_h), Image.Resampling.LANCZOS)

    paste_x = (SIZE - target_w) // 2 + (14 if cfg["pose"] == "hook_point.png" else 0)
    paste_y = int(SIZE * 0.115)

    # Soft dark drop-shadow behind Kuber
    kuber_layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    kuber_layer.paste(crop, (paste_x, paste_y), crop)

    # Clip strictly inside circular safe disc
    circle_mask = Image.new("L", (SIZE, SIZE), 0)
    cd = ImageDraw.Draw(circle_mask)
    m = int(SIZE * 0.048)
    cd.ellipse((m, m, SIZE - m, SIZE - m), fill=255)

    clipped = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    clipped.paste(base, (0, 0))
    clipped.alpha_composite(kuber_layer)

    # Sleek bottom crescent gradient for brand wordmark legibility
    grad = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    for y in range(int(SIZE * 0.68), SIZE):
        a = int(min(225, (max(0.0, (y - SIZE * 0.68)) / (SIZE * 0.25)) ** 1.4 * 235))
        grad[y, :, 0] = 4
        grad[y, :, 1] = 11
        grad[y, :, 2] = 14
        grad[y, :, 3] = a
    clipped.alpha_composite(Image.fromarray(grad, mode="RGBA"))

    # Apply crisp circle mask over background outside ring (keeps solid dark corners clean for square platforms too)
    final_bg = Image.new("RGBA", (SIZE, SIZE), (5, 13, 16, 255))
    final_bg.paste(clipped, (0, 0), circle_mask)

    # Glowing gradient brand ring
    draw_gradient_ring(final_bg, cfg["ring_a"], cfg["ring_b"])

    # Clean bottom brand badge: ◆ KOSHVYUH  |  EN / HI / TA
    fd = ImageDraw.Draw(final_bg)
    pill_w, pill_h = 370, 86
    px0 = (SIZE - pill_w) // 2
    py0 = int(SIZE * 0.775)
    fd.rounded_rectangle(
        (px0, py0, px0 + pill_w, py0 + pill_h),
        radius=43,
        fill=(6, 17, 20, 238),
        outline=(*cfg["ring_a"], 230),
        width=4,
    )
    font_brand = load_bold_font(36)
    font_code = load_bold_font(30)

    # Small rotated gold diamond mark
    dm_x, dm_y, dm_r = px0 + 36, py0 + pill_h // 2, 10
    fd.polygon(
        [(dm_x, dm_y - dm_r), (dm_x + dm_r, dm_y), (dm_x, dm_y + dm_r), (dm_x - dm_r, dm_y)],
        fill=(*cfg["ring_a"], 255),
    )
    fd.text((px0 + 62, py0 + 20), "KOSHVYUH", font=font_brand, fill=(255, 255, 255, 255))
    fd.line([(px0 + 286, py0 + 20), (px0 + 286, py0 + pill_h - 20)], fill=(255, 255, 255, 75), width=2)
    fd.text((px0 + 306, py0 + 24), cfg["pill"], font=font_code, fill=(*cfg["ring_b"], 255))

    OUT.mkdir(parents=True, exist_ok=True)
    out_path = OUT / f"{cfg['slug']}-logo.png"
    final_bg.convert("RGB").save(out_path, format="PNG", optimize=True)
    print(f"LOGO_OK {out_path.name} ({SIZE}x{SIZE})")
    return out_path


def main() -> None:
    paths = [generate_logo(c) for c in CHANNELS]
    sheet = Image.new("RGB", (512 * 3, 512), (5, 13, 16))
    for i, p in enumerate(paths):
        sheet.paste(Image.open(p).resize((512, 512), Image.Resampling.LANCZOS), (i * 512, 0))
    sheet_path = ROOT / "output" / "koshvyuh_3_logos_sheet.png"
    sheet_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(sheet_path)
    print("SHEET_OK", sheet_path)


if __name__ == "__main__":
    main()
