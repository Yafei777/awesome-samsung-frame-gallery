#!/usr/bin/env python3
"""
4K Museum Wall-Label Renderer for Samsung The Frame TV (3840x2160).

Features:
- Dual presentation modes:
  1. Full-bleed 4K (16:9) for landscape artworks
  2. Museum Gallery Mount (matte warm charcoal wall + soft drop shadow + uncropped artwork)
     for portrait, square, calligraphy scrolls, and tangka works
- Authentic dark American walnut wood placard with subtle horizontal grain,
  matte antique-brass accent bar & hairline border, and warm ivory typography.
"""

import argparse
import os
import random
from typing import Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

Image.MAX_IMAGE_PIXELS = None

TARGET_W, TARGET_H = 3840, 2160

FONT_CANDIDATES = {
    "serif_cjk": [
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        "/System/Library/Fonts/STSong.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSerifCJK-Bold.ttc",
    ],
    "sans_med": [
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",
    ],
    "sans_light": [
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "C:/Windows/Fonts/msyhl.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ],
    "latin_italic": [
        "/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
        "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf",
        "C:/Windows/Fonts/georgiai.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
    ],
}


def find_font(role: str, size: int, index: int = 0) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES.get(role, []):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size, index=index)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size)
                except Exception:
                    continue
    return ImageFont.load_default()


def make_gallery_wall(w: int, h: int) -> Image.Image:
    """Create a subtle matte museum gallery dark warm charcoal wall background."""
    base = Image.new("RGB", (w // 8, h // 8), (32, 29, 26))
    px = base.load()
    gw, gh = base.size
    cx, cy = gw * 0.48, gh * 0.46
    max_d = (gw * 0.65) ** 2 + (gh * 0.65) ** 2
    for y in range(gh):
        dy2 = (y - cy) ** 2
        for x in range(gw):
            d = ((x - cx) ** 2 + dy2) / max_d
            boost = int(max(0.0, 1.0 - d) * 14)
            px[x, y] = (26 + boost, 24 + boost, 21 + int(boost * 0.85))
    return base.resize((w, h), Image.Resampling.BICUBIC)


def fit_cover_4k(img: Image.Image, crop_y_bias: float = 0.48) -> Image.Image:
    """Scale and crop landscape artwork to exact 3840x2160 (16:9)."""
    img = img.convert("RGB")
    src_w, src_h = img.size
    target_ratio = TARGET_W / TARGET_H
    src_ratio = src_w / src_h

    if src_ratio > target_ratio:
        new_w = int(round(src_h * target_ratio))
        left = (src_w - new_w) // 2
        img = img.crop((left, 0, left + new_w, src_h))
    else:
        new_h = int(round(src_w / target_ratio))
        max_top = src_h - new_h
        top = int(round(max_top * crop_y_bias))
        top = max(0, min(max_top, top))
        img = img.crop((0, top, src_w, top + new_h))

    return img.resize((TARGET_W, TARGET_H), Image.Resampling.LANCZOS)


def fit_gallery_mount_4k(img: Image.Image, is_scroll: bool = False) -> Image.Image:
    """Mount portrait, square, or handscroll artwork cleanly on a museum gallery wall."""
    img = img.convert("RGB")
    src_w, src_h = img.size
    src_ratio = src_w / src_h

    # For ultra-wide Chinese handscrolls (>3.2:1), preserve the opening right-to-left 2.45:1 section
    if src_ratio > 3.2:
        new_w = int(round(src_h * 2.45))
        if new_w < src_w:
            if is_scroll:
                right = int(round(src_w * 0.96))
                left = max(0, right - new_w)
            else:
                left = (src_w - new_w) // 2
            img = img.crop((left, 0, left + new_w, src_h))
            src_w, src_h = img.size

    wall = make_gallery_wall(TARGET_W, TARGET_H).convert("RGBA")
    max_w = TARGET_W - 640
    max_h = TARGET_H - 220

    scale = min(max_w / src_w, max_h / src_h)
    new_w = max(1, int(round(src_w * scale)))
    new_h = max(1, int(round(src_h * scale)))
    art = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    cx = (TARGET_W - 220) // 2 if new_w > 2200 else TARGET_W // 2
    x0 = max(110, cx - new_w // 2)
    y0 = (TARGET_H - new_h) // 2

    shadow = Image.new("RGBA", (TARGET_W, TARGET_H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.rectangle([x0 + 10, y0 + 18, x0 + new_w + 10, y0 + new_h + 18], fill=(0, 0, 0, 175))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=24))
    wall = Image.alpha_composite(wall, shadow)

    draw = ImageDraw.Draw(wall)
    draw.rectangle([x0 - 3, y0 - 3, x0 + new_w + 2, y0 + new_h + 2], fill=(235, 229, 218, 255))
    wall.paste(art, (x0, y0))
    return wall.convert("RGB")


def make_walnut_card(w: int, h: int, alpha: int = 240) -> Image.Image:
    """Generate a warm dark American walnut wood texture card."""
    rng = random.Random(42)
    grain_w, grain_h = 48, max(32, h // 4)
    base_img = Image.new("RGBA", (grain_w, grain_h))
    px = base_img.load()
    for y in range(grain_h):
        row_shift = rng.randint(-6, 6)
        for x in range(grain_w):
            v = row_shift + rng.randint(-3, 3)
            r = max(24, min(72, 49 + v))
            g = max(16, min(52, 35 + int(v * 0.75)))
            b = max(12, min(40, 26 + int(v * 0.55)))
            px[x, y] = (r, g, b, alpha)

    tex = base_img.resize((w, h), Image.Resampling.BICUBIC)
    tex = tex.filter(ImageFilter.GaussianBlur(radius=1.2))

    mask = Image.new("L", (w, h), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle([0, 0, w - 1, h - 1], radius=4, fill=alpha)
    tex.putalpha(mask)
    return tex


def wrap_cjk_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int):
    lines = []
    current = ""
    for ch in text:
        if ch == "\n":
            lines.append(current)
            current = ""
            continue
        test = current + ch
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = ch
    if current:
        lines.append(current)
    return lines


def wrap_latin_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int):
    words = text.split()
    lines = []
    current = ""
    for w in words:
        test = (current + " " + w).strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width or not current:
            current = test
        else:
            lines.append(current)
            current = w
    if current:
        lines.append(current)
    return lines


def render_with_placard(src_path: str, out_path: str, meta: dict) -> Tuple[int, int, str]:
    raw = Image.open(src_path)
    src_w, src_h = raw.size
    ratio = src_w / src_h

    force_mount = meta.get("mount_mode") == "gallery"
    is_scroll = meta.get("is_scroll", False)
    if force_mount or ratio < 1.22 or ratio > 2.45:
        base = fit_gallery_mount_4k(raw, is_scroll=is_scroll)
        mode = "gallery"
    else:
        base = fit_cover_4k(raw, crop_y_bias=meta.get("crop_y_bias", 0.48))
        mode = "full"

    canvas = base.convert("RGBA")

    f_museum = find_font("sans_med", 13)
    f_title = find_font("serif_cjk", 30, index=1)
    f_en = find_font("latin_italic", 16)
    f_artist = find_font("sans_med", 17)
    f_submeta = find_font("sans_light", 15)
    f_desc = find_font("sans_light", 16)

    card_w = 400
    pad_l, pad_r, pad_t, pad_b = 28, 24, 24, 24
    inner_w = card_w - pad_l - pad_r

    dummy_draw = ImageDraw.Draw(canvas)
    museum_text = meta.get("museum", "CMA · 克利夫兰艺术博物馆")
    title_lines = wrap_cjk_text(dummy_draw, meta["title_zh"], f_title, inner_w)
    en_lines = wrap_latin_text(dummy_draw, meta.get("title_en", ""), f_en, inner_w) if meta.get("title_en") else []
    artist_text = meta["artist_zh"]
    submeta_text = f"{meta['year']}  ·  {meta.get('medium', '布面油画')}"
    desc_lines = wrap_cjk_text(dummy_draw, meta["desc"], f_desc, inner_w)

    def text_h(txt, font):
        b = dummy_draw.textbbox((0, 0), txt, font=font)
        return b[3] - b[1]

    y = pad_t
    y_museum = y
    y += text_h(museum_text, f_museum) + 12

    y_title_start = y
    title_line_h = 38
    y += len(title_lines) * title_line_h + 4

    y_en_start = y
    en_line_h = 22
    y += (len(en_lines) * en_line_h + 12) if en_lines else 6

    y_artist = y
    y += text_h(artist_text, f_artist) + 7

    y_submeta = y
    y += text_h(submeta_text, f_submeta) + 15

    y_divider = y
    y += 14

    y_desc_start = y
    desc_line_h = 25
    y += len(desc_lines) * desc_line_h
    card_h = y + pad_b - 4

    margin_r, margin_b = 72, 68
    x0 = TARGET_W - margin_r - card_w
    y0 = TARGET_H - margin_b - card_h

    shadow_layer = Image.new("RGBA", (TARGET_W, TARGET_H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow_layer)
    sdraw.rounded_rectangle(
        [x0 + 4, y0 + 8, x0 + card_w + 4, y0 + card_h + 8],
        radius=4,
        fill=(0, 0, 0, 145),
    )
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=14))
    canvas = Image.alpha_composite(canvas, shadow_layer)

    card_layer = Image.new("RGBA", (TARGET_W, TARGET_H), (0, 0, 0, 0))
    walnut_tex = make_walnut_card(card_w, card_h, alpha=240)
    card_layer.paste(walnut_tex, (x0, y0), walnut_tex)
    cdraw = ImageDraw.Draw(card_layer)

    cdraw.rounded_rectangle(
        [x0, y0, x0 + card_w - 1, y0 + card_h - 1],
        radius=4,
        outline=(194, 164, 114, 150),
        width=1,
    )
    cdraw.rectangle(
        [x0, y0 + pad_t, x0 + 5, y0 + card_h - pad_b],
        fill=(197, 165, 114, 235),
    )

    c_museum = (198, 172, 128, 255)
    c_title = (246, 240, 229, 255)
    c_en = (212, 195, 163, 255)
    c_artist = (237, 228, 213, 255)
    c_submeta = (184, 167, 144, 255)
    c_divider = (194, 164, 114, 110)
    c_desc = (226, 217, 201, 255)

    tx = x0 + pad_l
    cdraw.text((tx, y0 + y_museum), museum_text, font=f_museum, fill=c_museum)
    for i, line in enumerate(title_lines):
        cdraw.text((tx, y0 + y_title_start + i * title_line_h), line, font=f_title, fill=c_title)
    for i, line in enumerate(en_lines):
        cdraw.text((tx, y0 + y_en_start + i * en_line_h), line, font=f_en, fill=c_en)
    cdraw.text((tx, y0 + y_artist), artist_text, font=f_artist, fill=c_artist)
    cdraw.text((tx, y0 + y_submeta), submeta_text, font=f_submeta, fill=c_submeta)
    cdraw.line([(tx, y0 + y_divider), (x0 + card_w - pad_r, y0 + y_divider)], fill=c_divider, width=1)
    for i, line in enumerate(desc_lines):
        cdraw.text((tx, y0 + y_desc_start + i * desc_line_h), line, font=f_desc, fill=c_desc)

    final_img = Image.alpha_composite(canvas, card_layer).convert("RGB")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    final_img.save(out_path, "JPEG", quality=93, subsampling=0)
    return (src_w, src_h, mode)


def main():
    parser = argparse.ArgumentParser(description="Render a 4K Samsung The Frame artwork with a walnut museum placard.")
    parser.add_argument("--input", required=True, help="Input image path")
    parser.add_argument("--output", required=True, help="Output 4K JPEG path")
    parser.add_argument("--title", required=True, help="Chinese artwork title")
    parser.add_argument("--title-en", default="", help="English/original artwork title")
    parser.add_argument("--artist", required=True, help="Artist name")
    parser.add_argument("--year", required=True, help="Year or dynasty")
    parser.add_argument("--medium", default="布面油画", help="Medium (e.g. 布面油画 / 纸本水墨)")
    parser.add_argument("--museum", default="私人画廊 · Private Collection", help="Museum or collection label")
    parser.add_argument("--desc", required=True, help="Short artwork description")
    parser.add_argument("--mount", choices=["auto", "gallery"], default="auto", help="Mount mode")
    args = parser.parse_args()

    meta = {
        "museum": args.museum,
        "title_zh": args.title,
        "title_en": args.title_en,
        "artist_zh": args.artist,
        "year": args.year,
        "medium": args.medium,
        "desc": args.desc,
    }
    if args.mount == "gallery":
        meta["mount_mode"] = "gallery"

    sw, sh, mode = render_with_placard(args.input, args.output, meta)
    print(f"Saved 4K artwork -> {args.output} (src={sw}x{sh}, mode={mode})")


if __name__ == "__main__":
    main()
