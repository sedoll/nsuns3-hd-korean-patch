#!/usr/bin/env python3
"""
Merge all 6 vision mapping JSON files + sheet_index.json + auto-expand s_name/b_name
into `translations/ui_images_ko.json`, then render and inject all Korean UI .xfbin files.
"""
import argparse
import json
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))
from tex_tool import find_ntp3_textures, decode_dxt5, encode_dxt5_rgba


def fit_font(ttf, text, max_w, max_h, start_sz, stroke=0):
    sz = start_sz
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    while sz > 10:
        ft = ImageFont.truetype(ttf, sz)
        b = dummy.textbbox((0, 0), text, font=ft, stroke_width=stroke)
        if (b[2] - b[0]) <= max_w and (b[3] - b[1]) <= max_h:
            return ft, b
        sz -= 2
    ft = ImageFont.truetype(ttf, 10)
    return ft, dummy.textbbox((0, 0), text, font=ft, stroke_width=stroke)


def render_grad_line(
    w, h, text, ttf, start_sz, c_top, c_bot,
    stroke_w=4, stroke_col=(0, 0, 0, 255),
    outer_stroke_w=0, outer_stroke_col=None,
    glow_w=0, glow_col=None, glow_rad=3.0,
    center=None, align="center", left_x=16, max_w=None, max_h=None
):
    if max_w is None:
        max_w = int(w * 0.90)
    if max_h is None:
        max_h = int(h * 0.84)
    ft, b = fit_font(ttf, text, max_w, max_h, start_sz, stroke=max(stroke_w, outer_stroke_w))
    tw, th = b[2] - b[0], b[3] - b[1]
    cx, cy = center if center else (w // 2, h // 2)
    if align == "left":
        tx = left_x - b[0]
    elif align == "right":
        tx = (w - left_x) - tw - b[0]
    else:
        tx = cx - tw // 2 - b[0]
    ty = cy - th // 2 - b[1]

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    if glow_w > 0 and glow_col:
        gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(gl).text((tx, ty), text, font=ft, fill=glow_col, stroke_width=glow_w, stroke_fill=glow_col)
        gl = gl.filter(ImageFilter.GaussianBlur(radius=glow_rad))
        out = Image.alpha_composite(out, gl)

    if outer_stroke_w > 0 and outer_stroke_col:
        os_im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(os_im).text((tx, ty), text, font=ft, fill=outer_stroke_col, stroke_width=outer_stroke_w, stroke_fill=outer_stroke_col)
        out = Image.alpha_composite(out, os_im)

    if stroke_w > 0:
        st = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(st).text((tx, ty), text, font=ft, fill=stroke_col, stroke_width=stroke_w, stroke_fill=stroke_col)
        out = Image.alpha_composite(out, st)

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((tx, ty), text, font=ft, fill=255)
    garr = np.zeros((h, w, 4), dtype=np.uint8)
    y0, y1 = max(0, cy - th // 2), min(h - 1, cy + th // 2)
    denom = max(1, y1 - y0)
    ys = np.arange(h, dtype=np.float32)
    t = np.clip((ys - y0) / denom, 0.0, 1.0)[:, None]
    garr[:, :, 0] = (c_top[0] + (c_bot[0] - c_top[0]) * t).astype(np.uint8)
    garr[:, :, 1] = (c_top[1] + (c_bot[1] - c_top[1]) * t).astype(np.uint8)
    garr[:, :, 2] = (c_top[2] + (c_bot[2] - c_top[2]) * t).astype(np.uint8)
    garr[:, :, 3] = np.array(mask)
    return Image.alpha_composite(out, Image.fromarray(garr, "RGBA"))


def render_multiline(w, h, lines, ttf, style_fn, align="center", left_x=16, y_start=0, y_end=None, weights=None):
    if y_end is None:
        y_end = h
    avail_h = y_end - y_start
    n = len(lines)
    if weights is None:
        weights = [1.0] * n
    wsum = sum(weights)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cur_y = y_start
    for i, line in enumerate(lines):
        band_h = int(avail_h * weights[i] / wsum)
        cy = cur_y + band_h // 2
        cur_y += band_h
        if not line.strip():
            continue
        im = style_fn(line, cy, band_h, i, n)
        out = Image.alpha_composite(out, im)
    return out


def render_texture(orig_img: Image.Image, ko: str, style: str, rel_path: str, fonts: dict) -> Image.Image:
    w, h = orig_img.size
    lines = [ln.strip() for ln in ko.split("\n") if ln.strip()]
    if not lines:
        return orig_img

    f_brush = fonts["brush"]
    f_yeonsung = fonts["yeonsung"]
    f_myeongjo = fonts["myeongjo"]
    f_nanum = fonts["nanum"]

    # Special dual-layer title screen text ("START 버튼을 눌러 시작하세요.")
    if rel_path.endswith("title_text00.xfbin"):
        text = " ".join(lines)
        top = render_grad_line(
            w, h, text, f_yeonsung, 64, (96, 146, 255), (252, 254, 255),
            stroke_w=3, stroke_col=(14, 28, 115, 255),
            glow_w=5, glow_col=(120, 170, 255, 160), glow_rad=2.2,
            center=(w // 2, 48), max_w=w - 32, max_h=80
        )
        bot = render_grad_line(
            w, h, text, f_yeonsung, 64, (235, 242, 255), (235, 242, 255),
            stroke_w=5, stroke_col=(235, 242, 255, 225),
            center=(w // 2, 144), max_w=w - 32, max_h=80
        ).filter(ImageFilter.GaussianBlur(radius=5.0))
        return Image.alpha_composite(top, bot)

    # Fix #1: load_text00.xfbin ("로딩 중") — original text lives strictly in top-left box (16, 7, 238, 106)
    if rel_path.endswith("load_text00.xfbin"):
        return render_grad_line(
            w, h, " ".join(lines), f_brush, 62, (255, 255, 255), (240, 242, 248),
            stroke_w=3, stroke_col=(12, 12, 18, 255),
            center=(126, 56), max_w=204, max_h=78
        )

    # Fix #3: mdsel_text00.xfbin mode logos (#1/#2/#3 are 1536x768) — keep neatly scaled (~68%) inside (360..1176, 150..595)
    if rel_path.endswith("mdsel_text00.xfbin") and w >= 1024:
        if style == "brush_green":
            c0_t, c0_b = (255, 255, 255), (90, 245, 45)
            c1_t, c1_b = (150, 255, 90), (10, 200, 15)
            gcol = (5, 25, 5, 160)
        elif style == "brush_blue":
            c0_t, c0_b = (255, 255, 255), (105, 165, 255)
            c1_t, c1_b = (150, 200, 255), (30, 85, 235)
            gcol = (5, 15, 45, 160)
        elif style == "brush_orange_red":
            c0_t, c0_b = (255, 240, 180), (255, 115, 15)
            c1_t, c1_b = (255, 170, 40), (215, 30, 0)
            gcol = (35, 10, 0, 160)
        else:
            c0_t, c0_b = (255, 255, 255), (235, 240, 248)
            c1_t, c1_b = (255, 255, 255), (225, 230, 242)
            gcol = (10, 10, 18, 170)
        im = render_multiline(
            w, h, lines, f_brush,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_brush, int(bh * 0.80),
                c0_t if i == 0 else c1_t, c0_b if i == 0 else c1_b,
                stroke_w=0, glow_w=max(4, bh // 36), glow_col=gcol, glow_rad=4.0,
                center=(w // 2, cy), max_w=780, max_h=int(bh * 0.82)
            ),
            y_start=165, y_end=585
        )
        return im.rotate(6, resample=Image.BICUBIC, expand=False) if len(lines) >= 2 else im

    # 1. Character Names
    if style == "name_l":
        if len(lines) >= 2:
            top = render_grad_line(
                w, h, lines[0], f_brush, int(h * 0.44), (255, 255, 255), (245, 245, 245),
                stroke_w=max(4, h // 32), stroke_col=(0, 0, 0, 255),
                align="left", left_x=int(w * 0.04), center=(w // 2, int(h * 0.28)),
                max_w=int(w * 0.78), max_h=int(h * 0.44)
            )
            bot = render_grad_line(
                w, h, " ".join(lines[1:]), f_brush, int(h * 0.64), (255, 255, 255), (245, 245, 245),
                stroke_w=max(5, h // 26), stroke_col=(0, 0, 0, 255),
                align="right", left_x=int(w * 0.03), center=(w // 2, int(h * 0.70)),
                max_w=int(w * 0.92), max_h=int(h * 0.58)
            )
            return Image.alpha_composite(top, bot)
        return render_grad_line(
            w, h, lines[0], f_brush, int(h * 0.74), (255, 255, 255), (245, 245, 245),
            stroke_w=max(5, h // 26), stroke_col=(0, 0, 0, 255),
            max_w=int(w * 0.92), max_h=int(h * 0.82)
        )

    if style == "name_b":
        # Boss name (e.g. 168x48): white -> warm orange gradient + black stroke
        return render_multiline(
            w, h, lines, f_yeonsung,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_yeonsung, int(bh * 0.82), (255, 250, 235), (255, 130, 20),
                stroke_w=max(2, bh // 14), stroke_col=(15, 10, 5, 255),
                center=(w // 2, cy), max_w=int(w * 0.92), max_h=int(bh * 0.88)
            )
        )

    if style in ("name_m", "name_s"):
        ttf = f_yeonsung if style == "name_m" else f_brush
        return render_multiline(
            w, h, lines, ttf,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, ttf, int(bh * 0.80), (255, 255, 255), (245, 240, 230),
                stroke_w=max(2, bh // 16), stroke_col=(32, 16, 6, 255),
                glow_w=max(3, bh // 12), glow_col=(45, 22, 10, 150), glow_rad=2.0,
                center=(w // 2, cy), max_w=int(w * 0.92), max_h=int(bh * 0.86)
            )
        )

    # 2. Chapter Titles
    if style in ("adv_title_black_glow", "brush_black_glow"):
        return render_multiline(
            w, h, lines, f_brush,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_brush, int(bh * 0.78), (6, 6, 6), (6, 6, 6),
                stroke_w=max(2, bh // 90), stroke_col=(6, 6, 6, 255),
                glow_w=max(8, bh // 22), glow_col=(255, 255, 255, 245), glow_rad=max(5.0, bh / 35.0),
                center=(w // 2, cy), max_w=int(w * 0.90), max_h=int(bh * 0.80)
            )
        )

    if style == "adv_title_white_shadow":
        return render_multiline(
            w, h, lines, f_brush,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_brush, int(bh * 0.74), (255, 255, 255), (235, 240, 250),
                stroke_w=max(3, bh // 45), stroke_col=(10, 10, 15, 255),
                glow_w=max(6, bh // 28), glow_col=(0, 0, 0, 210), glow_rad=max(4.0, bh / 40.0),
                center=(w // 2, cy), max_w=int(w * 0.90), max_h=int(bh * 0.80)
            )
        )

    # 3. Story Telops (Fix #2: generous safe vertical gap around y=84..108 so reveal wipe never clips line 2 top!)
    if style == "telop_serif":
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        bar_h = min(24, h // 7)
        out.paste(orig_img.crop((0, 0, w, bar_h)), (0, 0))
        if len(lines) == 2 and h >= 160:
            l1 = render_grad_line(
                w, h, lines[0], f_myeongjo, 38, (255, 255, 255), (242, 242, 248),
                stroke_w=0, glow_w=3, glow_col=(0, 0, 0, 230), glow_rad=3.0,
                align="left", left_x=16, center=(w // 2, int(h * 0.30)),
                max_w=int(w * 0.92), max_h=int(h * 0.23)
            )
            l2 = render_grad_line(
                w, h, lines[1], f_myeongjo, 62, (255, 255, 255), (242, 242, 248),
                stroke_w=0, glow_w=3, glow_col=(0, 0, 0, 230), glow_rad=3.0,
                align="left", left_x=14, center=(w // 2, int(h * 0.76)),
                max_w=int(w * 0.94), max_h=int(h * 0.33)
            )
            return Image.alpha_composite(Image.alpha_composite(out, l1), l2)
        txt = render_multiline(
            w, h, lines, f_myeongjo,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_myeongjo, int(bh * 0.66), (255, 255, 255), (242, 242, 248),
                stroke_w=0,
                glow_w=max(2, bh // 24), glow_col=(0, 0, 0, 230), glow_rad=3.0,
                align="left", left_x=14, center=(w // 2, cy),
                max_w=int(w * 0.94), max_h=int(bh * 0.74)
            ),
            y_start=bar_h + 6, y_end=h - 8
        )
        return Image.alpha_composite(out, txt)

    if style in ("telop_centered_serif", "serif_white_shadow", "msel_serif_white"):
        return render_multiline(
            w, h, lines, f_myeongjo,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_myeongjo, int(bh * 0.70), (255, 255, 255), (242, 244, 250),
                stroke_w=max(1, bh // 45), stroke_col=(10, 10, 18, 220),
                glow_w=max(3, bh // 24), glow_col=(0, 0, 0, 220), glow_rad=3.0,
                center=(w // 2, cy), max_w=int(w * 0.92), max_h=int(bh * 0.82)
            )
        )

    # 4. Core Menus, Logos & Battle Banners
    if style == "brush_white_tilted":
        if len(lines) >= 2:
            top = render_grad_line(
                w, h, lines[0], f_brush, int(h * 0.56), (255, 255, 255), (245, 245, 245),
                stroke_w=max(1, h // 140), stroke_col=(255, 255, 255, 255),
                center=(int(w * 0.44), int(h * 0.29)), max_w=int(w * 0.84), max_h=int(h * 0.52)
            )
            bot = render_grad_line(
                w, h, " ".join(lines[1:]), f_brush, int(h * 0.52), (255, 255, 255), (245, 245, 245),
                stroke_w=max(1, h // 140), stroke_col=(255, 255, 255, 255),
                center=(int(w * 0.58), int(h * 0.71)), max_w=int(w * 0.84), max_h=int(h * 0.50)
            )
            return Image.alpha_composite(top, bot).rotate(10, resample=Image.BICUBIC, expand=False)
        return render_grad_line(
            w, h, lines[0], f_brush, int(h * 0.78), (255, 255, 255), (245, 245, 245),
            stroke_w=max(1, h // 140), stroke_col=(255, 255, 255, 255),
            max_w=int(w * 0.90), max_h=int(h * 0.82)
        ).rotate(8, resample=Image.BICUBIC, expand=False)

    if style == "brush_green":
        # Clean calligraphy gradient (white -> vibrant green) with subtle shadow, no heavy cartoon border
        im = render_multiline(
            w, h, lines, f_brush,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_brush, int(bh * 0.86),
                (255, 255, 255) if i == 0 else (150, 255, 90),
                (90, 245, 45) if i == 0 else (10, 200, 15),
                stroke_w=0,
                glow_w=max(4, bh // 40), glow_col=(5, 25, 5, 160), glow_rad=4.0,
                center=(w // 2, cy), max_w=int(w * 0.88), max_h=int(bh * 0.88)
            )
        )
        return im.rotate(6, resample=Image.BICUBIC, expand=False) if len(lines) >= 2 else im

    if style in ("brush_orange_red", "msel_brush_red"):
        return render_multiline(
            w, h, lines, f_brush,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_brush, int(bh * 0.78), (255, 175, 25), (215, 28, 0),
                stroke_w=max(3, bh // 55), stroke_col=(255, 245, 230, 255),
                outer_stroke_w=max(6, bh // 28), outer_stroke_col=(20, 5, 0, 255),
                center=(w // 2, cy), max_w=int(w * 0.90), max_h=int(bh * 0.84)
            )
        )

    if style in ("brush_yellow", "msel_brush_gold"):
        return render_multiline(
            w, h, lines, f_brush,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_brush, int(bh * 0.78), (255, 250, 180), (245, 185, 15),
                stroke_w=max(4, bh // 30), stroke_col=(25, 15, 0, 255),
                center=(w // 2, cy), max_w=int(w * 0.90), max_h=int(bh * 0.84)
            )
        )

    if style == "brush_blue":
        return render_multiline(
            w, h, lines, f_brush,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_brush, int(bh * 0.78), (245, 248, 255), (85, 115, 255),
                stroke_w=max(4, bh // 30), stroke_col=(15, 18, 65, 255),
                center=(w // 2, cy), max_w=int(w * 0.90), max_h=int(bh * 0.84)
            )
        )

    if style == "gothic_blue_glow":
        return render_multiline(
            w, h, lines, f_nanum,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_nanum, int(bh * 0.62), (255, 255, 255), (230, 248, 255),
                stroke_w=max(2, bh // 22), stroke_col=(12, 32, 85, 255),
                glow_w=max(4, bh // 12), glow_col=(45, 165, 255, 220), glow_rad=3.0,
                center=(w // 2, cy), max_w=int(w * 0.92), max_h=int(bh * 0.80)
            )
        )

    if style == "reggae_blue_grad":
        return render_multiline(
            w, h, lines, f_yeonsung,
            lambda ln, cy, bh, i, n: render_grad_line(
                w, h, ln, f_yeonsung, int(bh * 0.68), (96, 146, 255), (252, 254, 255),
                stroke_w=max(2, bh // 24), stroke_col=(14, 28, 115, 255),
                glow_w=max(4, bh // 16), glow_col=(120, 170, 255, 160), glow_rad=2.2,
                center=(w // 2, cy), max_w=int(w * 0.92), max_h=int(bh * 0.82)
            )
        )

    # Default: brush_white / msel_brush_white / framed_banner
    return render_multiline(
        w, h, lines, f_brush,
        lambda ln, cy, bh, i, n: render_grad_line(
            w, h, ln, f_brush, int(bh * 0.78), (255, 255, 255), (242, 244, 248),
            stroke_w=max(3, bh // 32), stroke_col=(12, 12, 18, 255),
            center=(w // 2, cy), max_w=int(w * 0.90), max_h=int(bh * 0.84)
        )
    )


def build_from_manifest(orig_dir: str, trans_json: str, out_win32_dir: str, fonts: dict):
    with open(trans_json, "r", encoding="utf-8") as f:
        mapping = json.load(f)

    # Group by xfbin relative path
    by_file = {}
    for key, entry in mapping.items():
        if entry.get("skip"):
            continue
        rel_path, idx_s = key.rsplit("#", 1)
        by_file.setdefault(rel_path, []).append((int(idx_s), entry))

    files_written = 0
    textures_written = 0
    for rel_path, items in sorted(by_file.items()):
        src_xf = os.path.join(orig_dir, rel_path.replace("/", os.sep))
        if not os.path.exists(src_xf):
            print(f"WARN: missing orig {src_xf}")
            continue
        with open(src_xf, "rb") as f:
            data = bytearray(f.read())
        texs = find_ntp3_textures(bytes(data))
        changed = False
        for tex_idx, entry in items:
            if tex_idx >= len(texs):
                continue
            info = texs[tex_idx]
            if info["fmt"] != 2:
                continue
            orig_im = decode_dxt5(bytes(data[info["px_off"] : info["px_off"] + info["px_len"]]), info["w"], info["h"])
            new_im = render_texture(orig_im, entry["ko"], entry["style"], rel_path, fonts)
            enc = encode_dxt5_rgba(new_im)
            assert len(enc) == info["px_len"]
            data[info["px_off"] : info["px_off"] + info["px_len"]] = enc
            textures_written += 1
            changed = True
        if changed:
            # rel_path starts with "data/ui/..." -> write to "<out_win32_dir>/ui/..."
            sub = rel_path[len("data/"):] if rel_path.startswith("data/") else rel_path
            dst_xf = os.path.join(out_win32_dir, sub.replace("/", os.sep))
            os.makedirs(os.path.dirname(dst_xf), exist_ok=True)
            with open(dst_xf, "wb") as wf:
                wf.write(data)
            files_written += 1
    print(f"Built {files_written} Korean UI .xfbin files ({textures_written} DXT5 textures replaced) -> {out_win32_dir}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig-dir", required=True)
    ap.add_argument("--trans", default=os.path.join(REPO, "translations", "ui_images_ko.json"))
    ap.add_argument("--out-win32", required=True)
    ap.add_argument("--fonts-dir", required=True)
    args = ap.parse_args()
    fonts = {
        "brush": os.path.join(args.fonts_dir, "SolmoeKimDaegeon-Medium.ttf"),
        "yeonsung": os.path.join(args.fonts_dir, "YeonSung.ttf"),
        "myeongjo": os.path.join(args.fonts_dir, "NanumMyeongjoEB.ttf"),
        "nanum": os.path.join(args.fonts_dir, "NanumGothic-Bold.ttf"),
    }
    build_from_manifest(args.orig_dir, args.trans, args.out_win32, fonts)
