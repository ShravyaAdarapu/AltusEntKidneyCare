"""Cut the Altus logo (brown on white) into transparent web assets.

Usage: python scripts/make_logo_assets.py path/to/logo-on-white.png
Writes to src/assets/img/: altus-mark.png, altus-wordmark.png, altus-logo.png and
-light variants (ivory, for dark backgrounds), plus favicon.svg (the mark embedded as PNG).
"""
import base64
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "src" / "assets" / "img"
IVORY = np.array([245, 238, 227], float)


def color_to_alpha(rgb):
    """Remove white the way GIMP's colour-to-alpha does, keeping exact ink colours."""
    alpha = (255 - rgb).max(2) / 255.0
    safe = np.maximum(alpha, 1e-6)[..., None]
    ink = np.clip((rgb - (1 - alpha[..., None]) * 255) / safe, 0, 255)
    return ink, alpha


TAN = np.array([196, 160, 120], float)


def light_variant(rgb):
    """Brown and taupe ink becomes ivory; the tan kidney and A swoosh become a warm tan.

    A stroke is tan when it is both warm and light at its core. Warmth is
    (r - b) / (255 - mean), which stays the same as an anti-aliased edge fades
    into white, averaged over a small neighbourhood so strokes don't speckle.
    Core lightness is the darkest value nearby, so a stroke's soft edge is judged
    by its solid centre (dark brown ALTUS letters stay ivory, the lighter tan
    kidney and swoosh go tan).
    """
    from PIL import ImageFilter
    r, b = rgb[..., 0], rgb[..., 2]
    mean = rgb.mean(2)

    def blur(a, k=9):
        kernel = np.ones(k) / k
        a = np.apply_along_axis(np.convolve, 0, a, kernel, "same")
        return np.apply_along_axis(np.convolve, 1, a, kernel, "same")

    ratio = blur(np.clip(r - b, 0, None)) / np.maximum(blur(255 - mean), 1e-3)
    core = np.asarray(Image.fromarray(mean.astype(np.uint8)).filter(ImageFilter.MinFilter(5)), float)
    tan = (ratio > 0.28) & (core > 85)
    return np.where(tan[..., None], TAN, IVORY)


def to_image(ink, alpha, box):
    r0, r1, c0, c1 = box
    rgba = np.dstack([ink, alpha * 255])[r0:r1, c0:c1]
    return Image.fromarray(np.clip(rgba + 0.5, 0, 255).astype(np.uint8), "RGBA")


def bands(alpha, axis):
    on = (alpha > 0.12).any(axis)
    runs, start = [], None
    for i, v in enumerate(on):
        if v and start is None:
            start = i
        if not v and start is not None:
            runs.append((start, i)); start = None
    if start is not None:
        runs.append((start, len(on)))
    return runs


def trim(alpha, r0, r1, pad=4):
    cols = np.where((alpha[r0:r1] > 0.12).any(0))[0]
    return r0 - pad, r1 + pad, cols.min() - pad, cols.max() + 1 + pad


def main(src):
    rgb = np.asarray(Image.open(src).convert("RGB")).astype(float)
    ink, alpha = color_to_alpha(rgb)
    rows = [b for b in bands(alpha, 1) if b[1] - b[0] > 4]
    mark_rows, word_rows = rows[0], (rows[1][0], rows[-1][1])
    boxes = {"mark": trim(alpha, *mark_rows), "wordmark": trim(alpha, *word_rows),
             "logo": trim(alpha, rows[0][0], rows[-1][1])}
    light = light_variant(rgb)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, box in boxes.items():
        to_image(ink, alpha, box).save(OUT / f"altus-{name}.png", optimize=True)
        # Light ink sits on dark photos and panels: firm up the thin taupe strokes so they read.
        to_image(light, np.minimum(alpha * 1.5, 1), box).save(OUT / f"altus-{name}-light.png", optimize=True)

    mark = to_image(ink, alpha, boxes["mark"])
    side = max(mark.size)
    square = Image.new("RGBA", (side, side))
    square.paste(mark, ((side - mark.width) // 2, (side - mark.height) // 2))
    buf = io.BytesIO()
    square.resize((128, 128), Image.LANCZOS).save(buf, "PNG", optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    (OUT / "favicon.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">'
        f'<image width="128" height="128" href="data:image/png;base64,{data}"/></svg>', encoding="utf-8")
    for name, box in boxes.items():
        print(name, box, f"{box[3]-box[2]}x{box[1]-box[0]}")


if __name__ == "__main__":
    main(sys.argv[1])
