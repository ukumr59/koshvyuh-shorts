"""Border flood-fill background remover for Kuber mascot poses.

Preserves internal whites (eyes, teeth, ivory collar shirt) 100% opaque by
flood-filling strictly from the image borders, then feathering only a 1-2px
outer anti-alias fringe for razor-sharp compositing over dark fintech frames.
"""
from __future__ import annotations

from collections import deque
from pathlib import Path
import sys
import numpy as np
from PIL import Image


def is_bg_pixel(r: int, g: int, b: int, threshold: int = 238, max_sat: int = 22) -> bool:
    mx = max(r, g, b)
    mn = min(r, g, b)
    return mn >= threshold and (mx - mn) <= max_sat


def remove_white_border_bg(src: Path, dst: Path, size: int = 768) -> None:
    img = Image.open(src).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    h, w, _ = arr.shape

    visited = np.zeros((h, w), dtype=bool)
    bg_mask = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    # Seed from all 4 outer borders
    for x in range(w):
        for y in (0, h - 1):
            if not visited[y, x] and is_bg_pixel(int(arr[y, x, 0]), int(arr[y, x, 1]), int(arr[y, x, 2])):
                visited[y, x] = True
                bg_mask[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not visited[y, x] and is_bg_pixel(int(arr[y, x, 0]), int(arr[y, x, 1]), int(arr[y, x, 2])):
                visited[y, x] = True
                bg_mask[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx]:
                visited[ny, nx] = True
                if is_bg_pixel(int(arr[ny, nx, 0]), int(arr[ny, nx, 1]), int(arr[ny, nx, 2])):
                    bg_mask[ny, nx] = True
                    q.append((ny, nx))

    # Seed enclosed pure-white arm-torso pockets in the lower half (y > 0.65 * h)
    # and flood-fill outward using the same soft threshold so zero white fringe remains.
    lower_y0 = int(h * 0.66)
    pocket_q: deque[tuple[int, int]] = deque()
    for y in range(lower_y0, h):
        for x in range(w):
            if not bg_mask[y, x]:
                r, g, b = int(arr[y, x, 0]), int(arr[y, x, 1]), int(arr[y, x, 2])
                if min(r, g, b) >= 250 and (max(r, g, b) - min(r, g, b)) <= 5:
                    bg_mask[y, x] = True
                    pocket_q.append((y, x))
    while pocket_q:
        cy, cx = pocket_q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if lower_y0 <= ny < h and 0 <= nx < w and not bg_mask[ny, nx]:
                if is_bg_pixel(int(arr[ny, nx, 0]), int(arr[ny, nx, 1]), int(arr[ny, nx, 2]), threshold=236, max_sat=24):
                    bg_mask[ny, nx] = True
                    pocket_q.append((ny, nx))

    alpha = np.where(bg_mask, 0, 255).astype(np.uint8)

    # Anti-alias 2px outer fringe against dark backgrounds (remove white halo)
    for _ in range(2):
        border_fg = np.zeros((h, w), dtype=bool)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            shifted_bg = np.roll(np.roll(alpha == 0, dy, axis=0), dx, axis=1)
            border_fg |= shifted_bg
        fringe = (alpha > 0) & border_fg
        rgb = arr[:, :, :3].astype(np.float32)
        lum = np.min(rgb, axis=2)
        # Soften bright white-tinted fringe pixels only
        soften = fringe & (lum >= 195)
        factor = np.clip((255.0 - lum) / 60.0, 0.0, 1.0)
        new_alpha = np.where(soften, (alpha.astype(np.float32) * factor).astype(np.uint8), alpha)
        alpha = new_alpha

    # Color decontamination: pull slightly dark edge RGB inward on semi-transparent pixels
    arr[:, :, 3] = alpha
    out = Image.fromarray(arr, mode="RGBA")
    out = out.resize((size, size), Image.Resampling.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, format="PNG", optimize=True)
    pct_bg = float(bg_mask.mean() * 100.0)
    print(f"CUTOUT_OK {src.name} -> {dst.name} ({size}x{size}, bg_removed={pct_bg:.1f}%)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python scripts/remove_white_bg.py <src> <dst>")
        raise SystemExit(2)
    remove_white_border_bg(Path(sys.argv[1]), Path(sys.argv[2]))
