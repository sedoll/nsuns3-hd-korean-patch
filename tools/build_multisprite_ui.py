#!/usr/bin/env python3
"""
Render all 19 multi-sprite English UI textures (Hero/Legend, Free Battle menu,
Adventure start menu, Collection, Duel callouts, Online menu, Shop, Tournament, VS)
using Dokdo (독도체, SIL OFL 1.1) inside each sub-sprite's exact original UV box!
"""
import argparse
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


def draw_box_text(
    canvas: Image.Image, box, text: str, ttf: str, c_top, c_bot,
    stroke_w=4, stroke_col=(0, 0, 0, 255),
    outer_stroke_w=0, outer_stroke_col=None,
    glow_w=0, glow_col=None, glow_rad=3.0,
    align="center", pad_x=10, pad_y=8, angle=0, bg_slash=None
):
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    sub = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))

    if bg_slash == "black":
        # Sleek tilted dark sumi-e ink slash behind menu text
        sd = ImageDraw.Draw(sub)
        pts = [(6, int(bh * 0.84)), (bw - 14, int(bh * 0.42)), (bw - 6, int(bh * 0.14)), (24, int(bh * 0.50))]
        sd.polygon(pts, fill=(8, 8, 12, 235))
        sub = sub.filter(ImageFilter.GaussianBlur(radius=2.0))
    elif bg_slash == "silver":
        # Sleek white/silver horizontal brush slash behind Hero/Legend
        sd = ImageDraw.Draw(sub)
        pts = [(6, int(bh * 0.58)), (bw - 6, int(bh * 0.62)), (bw - 18, int(bh * 0.74)), (22, int(bh * 0.86))]
        sd.polygon(pts, fill=(225, 230, 238, 220))
        sub = sub.filter(ImageFilter.GaussianBlur(radius=1.2))

    max_w = max(16, bw - pad_x * 2)
    max_h = max(16, bh - pad_y * 2)
    ft, b = fit_font(ttf, text, max_w, max_h, int(bh * 0.88), stroke=max(stroke_w, outer_stroke_w))
    tw, th = b[2] - b[0], b[3] - b[1]
    if align == "left":
        tx = pad_x - b[0]
    else:
        tx = bw // 2 - tw // 2 - b[0]
    ty = bh // 2 - th // 2 - b[1]

    txt_layer = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    if glow_w > 0 and glow_col:
        gl = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(gl).text((tx, ty), text, font=ft, fill=glow_col, stroke_width=glow_w, stroke_fill=glow_col)
        gl = gl.filter(ImageFilter.GaussianBlur(radius=glow_rad))
        txt_layer = Image.alpha_composite(txt_layer, gl)
    if outer_stroke_w > 0 and outer_stroke_col:
        os_im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(os_im).text((tx, ty), text, font=ft, fill=outer_stroke_col, stroke_width=outer_stroke_w, stroke_fill=outer_stroke_col)
        txt_layer = Image.alpha_composite(txt_layer, os_im)
    if stroke_w > 0:
        st = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(st).text((tx, ty), text, font=ft, fill=stroke_col, stroke_width=stroke_w, stroke_fill=stroke_col)
        txt_layer = Image.alpha_composite(txt_layer, st)

    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).text((tx, ty), text, font=ft, fill=255)
    garr = np.zeros((bh, bw, 4), dtype=np.uint8)
    y_top, y_bot = max(0, bh // 2 - th // 2), min(bh - 1, bh // 2 + th // 2)
    ys = np.arange(bh, dtype=np.float32)
    t = np.clip((ys - y_top) / max(1, y_bot - y_top), 0.0, 1.0)[:, None]
    garr[:, :, 0] = (c_top[0] + (c_bot[0] - c_top[0]) * t).astype(np.uint8)
    garr[:, :, 1] = (c_top[1] + (c_bot[1] - c_top[1]) * t).astype(np.uint8)
    garr[:, :, 2] = (c_top[2] + (c_bot[2] - c_top[2]) * t).astype(np.uint8)
    garr[:, :, 3] = np.array(mask)
    txt_layer = Image.alpha_composite(txt_layer, Image.fromarray(garr, "RGBA"))

    if angle != 0:
        txt_layer = txt_layer.rotate(angle, resample=Image.BICUBIC, expand=False)

    sub = Image.alpha_composite(sub, txt_layer)
    canvas.alpha_composite(sub, (x0, y0))


def build_all_multisprite(orig_dir: str, out_win32_dir: str, dokdo_ttf: str):
    specs = []

    # 1. adv_dcs_text00.xfbin#1 (512x512): Hero (blue) / Legend (orange-red)
    specs.append(("data/ui/adv/dcs/eng/adv_dcs_text00.xfbin", 1, lambda orig: (
        lambda c: (
            draw_box_text(c, (90, 8, 426, 142), "영웅", dokdo_ttf, (30, 155, 255), (10, 35, 145),
                          stroke_w=4, stroke_col=(255, 255, 255, 255), outer_stroke_w=7, outer_stroke_col=(5, 10, 35, 255), bg_slash="silver"),
            draw_box_text(c, (93, 154, 429, 287), "호걸", dokdo_ttf, (255, 165, 15), (185, 25, 0),
                          stroke_w=4, stroke_col=(255, 255, 255, 255), outer_stroke_w=7, outer_stroke_col=(35, 5, 0, 255), bg_slash="silver"),
            c
        )[-1]
    )(Image.new("RGBA", orig.size, (0, 0, 0, 0)))))

    # 2. free_top_text00.xfbin#2 (480x864): VS Battle / Survival / Tournament / Practice (unselected & selected)
    free_boxes = [
        ((55, 4, 413, 101), "VS 배틀", False),
        ((53, 113, 402, 209), "서바이벌", False),
        ((56, 220, 453, 316), "토너먼트", False),
        ((83, 329, 431, 425), "연습", False),
        ((55, 436, 413, 533), "VS 배틀", True),
        ((54, 546, 402, 641), "서바이벌", True),
        ((57, 652, 453, 748), "토너먼트", True),
        ((84, 762, 431, 857), "연습", True),
    ]
    def make_free2(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        for box, txt, sel in free_boxes:
            ct, cb = ((255, 255, 255), (255, 115, 0)) if sel else ((178, 204, 200), (80, 108, 108))
            draw_box_text(c, box, txt, dokdo_ttf, ct, cb, stroke_w=4, stroke_col=(10, 10, 15, 255), pad_x=14, pad_y=6)
        return c
    specs.append(("data/ui/free/eng/free_top_text00.xfbin", 2, make_free2))

    # 3. free_top_text00.xfbin#3 (480x216): Challenge Missions (unselected & selected)
    def make_free3(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        draw_box_text(c, (6, 7, 473, 100), "챌린지 미션", dokdo_ttf, (178, 204, 200), (80, 108, 108), stroke_w=4, stroke_col=(10, 10, 15, 255))
        draw_box_text(c, (6, 115, 473, 208), "챌린지 미션", dokdo_ttf, (255, 255, 255), (255, 115, 0), stroke_w=4, stroke_col=(10, 10, 15, 255))
        return c
    specs.append(("data/ui/free/eng/free_top_text00.xfbin", 3, make_free3))

    # 4. adv_text00.xfbin#0 (1536x1536): 13 tilted black-ink-slash banners with gold text & purple outline
    adv_items = [
        ((43, 24, 524, 194), "이벤트 상세"),
        ((616, 24, 1097, 194), "컬렉션"),
        ((44, 237, 525, 406), "닌자 세계 연표"),
        ((616, 237, 1097, 406), "튜토리얼"),
        ((44, 447, 525, 616), "아이템 목록"),
        ((616, 447, 1097, 616), "친구 목록"),
        ((43, 659, 524, 829), "지도"),
        ((616, 659, 1097, 829), "현상수배 목록"),
        ((45, 861, 526, 1042), "메인 이벤트"),
        ((616, 861, 1102, 1042), "팀 편성"),
        ((44, 1072, 529, 1252), "특별 임무 이벤트"),
        ((616, 1072, 1097, 1252), "개구리 석상"),
        ((45, 1295, 526, 1464), "의뢰 이벤트"),
    ]
    def make_adv0(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        for box, txt in adv_items:
            draw_box_text(c, box, txt, dokdo_ttf, (255, 248, 120), (245, 175, 15),
                          stroke_w=5, stroke_col=(75, 18, 88, 255), pad_x=48, pad_y=36, angle=11, bg_slash="black")
        return c
    specs.append(("data/ui/adv/eng/adv_text00.xfbin", 0, make_adv0))

    # 5. collection_text00.xfbin#6 & #7 (768x1536): 8 collection menu items
    col_items = [
        ((55, 54, 610, 150), "오의"),
        ((55, 244, 300, 340), "오디오"),
        ((55, 434, 300, 530), "음악"),
        ((55, 626, 315, 733), "피규어"),
        ((55, 818, 720, 920), "닌자 정보 카드 그림"),
        ((55, 1010, 260, 1106), "칭호"),
        ((55, 1202, 715, 1298), "바꿔치기 아이템"),
        ((55, 1392, 715, 1494), "비밀번호 입력"),
    ]
    def make_col(orig, sel=False):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        ct, cb = ((255, 255, 255), (90, 200, 255)) if sel else ((215, 242, 255), (65, 145, 225))
        for box, txt in col_items:
            draw_box_text(c, box, txt, dokdo_ttf, ct, cb,
                          stroke_w=4, stroke_col=(14, 34, 90, 255),
                          glow_w=7 if sel else 5, glow_col=(60, 165, 255, 200), glow_rad=3.0,
                          align="left", pad_x=10, pad_y=6)
        return c
    specs.append(("data/ui/collection/eng/collection_text00.xfbin", 6, lambda o: make_col(o, False)))
    specs.append(("data/ui/collection/eng/collection_text00.xfbin", 7, lambda o: make_col(o, True)))

    # 6. duel_adv_cmntext00.xfbin#0 (768x384): Completed / Failed (preserve outer frames!)
    def make_duel_cmn0(orig):
        c = orig.copy()
        # Clear inside of orange frame (78..680, 22..138) and blue frame (24..596, 188..304)
        arr = np.array(c)
        arr[20:140, 76:682, :] = 0
        arr[186:306, 22:598, :] = 0
        c = Image.fromarray(arr, "RGBA")
        draw_box_text(c, (80, 22, 678, 138), "완료", dokdo_ttf, (255, 195, 35), (215, 45, 0),
                      stroke_w=4, stroke_col=(255, 240, 190, 255), glow_w=7, glow_col=(255, 120, 0, 180), glow_rad=3.0)
        draw_box_text(c, (26, 188, 594, 304), "실패", dokdo_ttf, (125, 235, 255), (15, 110, 220),
                      stroke_w=4, stroke_col=(180, 245, 255, 255), glow_w=7, glow_col=(30, 160, 255, 180), glow_rad=3.0)
        return c
    specs.append(("data/ui/duel/eng/duel_adv_cmntext00.xfbin", 0, make_duel_cmn0))

    # 7. duel_text00.xfbin#0 (768x384): Ultimate Jutsu / Finish / Chance! | Extra Hit / Support / Chance!
    def make_duel0(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        draw_box_text(c, (6, 4, 300, 86), "오의", dokdo_ttf, (255, 255, 210), (245, 200, 15), stroke_w=4, stroke_col=(25, 15, 0, 255), align="left")
        draw_box_text(c, (6, 90, 260, 174), "피니시", dokdo_ttf, (255, 255, 210), (245, 200, 15), stroke_w=4, stroke_col=(25, 15, 0, 255), align="left")
        draw_box_text(c, (6, 180, 230, 266), "찬스!", dokdo_ttf, (255, 255, 210), (245, 200, 15), stroke_w=4, stroke_col=(25, 15, 0, 255), align="left")
        draw_box_text(c, (336, 4, 620, 86), "추가타", dokdo_ttf, (245, 248, 255), (105, 115, 255), stroke_w=4, stroke_col=(18, 18, 65, 255), align="left")
        draw_box_text(c, (336, 90, 600, 174), "서포트", dokdo_ttf, (245, 248, 255), (105, 115, 255), stroke_w=4, stroke_col=(18, 18, 65, 255), align="left")
        draw_box_text(c, (336, 180, 560, 266), "찬스!", dokdo_ttf, (245, 248, 255), (105, 115, 255), stroke_w=4, stroke_col=(18, 18, 65, 255), align="left")
        return c
    specs.append(("data/ui/duel/eng/duel_text00.xfbin", 0, make_duel0))

    # 8. duel_text00.xfbin#1 (768x192): Guard / Support
    def make_duel1(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        draw_box_text(c, (6, 2, 192, 88), "가드", dokdo_ttf, (245, 248, 255), (100, 115, 255), stroke_w=4, stroke_col=(18, 18, 65, 255))
        draw_box_text(c, (340, 2, 587, 88), "서포트", dokdo_ttf, (245, 248, 255), (100, 115, 255), stroke_w=4, stroke_col=(18, 18, 65, 255))
        return c
    specs.append(("data/ui/duel/eng/duel_text00.xfbin", 1, make_duel1))

    # 9. duel_text00.xfbin#7 (768x384): Draw (green) / Time Up (gold-brown)
    def make_duel7(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        draw_box_text(c, (175, 17, 613, 173), "무승부", dokdo_ttf, (15, 145, 65), (45, 235, 65), stroke_w=6, stroke_col=(255, 255, 255, 255))
        draw_box_text(c, (140, 212, 635, 364), "타임 업", dokdo_ttf, (135, 72, 18), (230, 175, 40), stroke_w=6, stroke_col=(255, 255, 255, 255))
        return c
    specs.append(("data/ui/duel/eng/duel_text00.xfbin", 7, make_duel7))

    # 10. duel_text00.xfbin#12 (1536x384): Ring Out / Ultimate Jutsu Finish
    def make_duel12(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        draw_box_text(c, (447, 9, 1059, 185), "링 아웃", dokdo_ttf, (245, 40, 0), (255, 200, 10),
                      stroke_w=6, stroke_col=(255, 255, 255, 255), outer_stroke_w=10, outer_stroke_col=(30, 5, 0, 255))
        draw_box_text(c, (311, 206, 1388, 371), "오의 피니시", dokdo_ttf, (245, 40, 0), (255, 200, 10),
                      stroke_w=6, stroke_col=(255, 255, 255, 255), outer_stroke_w=10, outer_stroke_col=(30, 5, 0, 255))
        return c
    specs.append(("data/ui/duel/eng/duel_text00.xfbin", 12, make_duel12))

    # 11. net_text00.xfbin#5 (1152x648): 5 online mode black-ink banners
    net_items = [
        ((8, 52, 497, 163), "플레이어 매치"),
        ((579, 52, 1068, 163), "랭크 매치"),
        ((8, 264, 497, 375), "엔드리스 배틀"),
        ((579, 264, 1093, 375), "닌자 세계 대전 맵"),
        ((8, 475, 497, 586), "토너먼트"),
    ]
    def make_net5(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        for box, txt in net_items:
            draw_box_text(c, box, txt, dokdo_ttf, (255, 248, 120), (245, 175, 15),
                          stroke_w=5, stroke_col=(75, 18, 88, 255), pad_x=40, pad_y=18, angle=4, bg_slash="black")
        return c
    specs.append(("data/ui/net/eng/net_text00.xfbin", 5, make_net5))

    # 12..15. shop_text00.xfbin#18..21 (1536x192): Buy / Discount purchase / Eat Ramen / Sell
    shop_defs = [
        (18, (25, 29, 201, 184), (794, 29, 1025, 184), "구매"),
        (19, (24, 34, 580, 180), (789, 34, 1474, 180), "할인 구매"),
        (20, (27, 26, 410, 171), (795, 26, 1319, 171), "라멘 먹기"),
        (21, (22, 25, 195, 168), (787, 25, 1015, 168), "판매"),
    ]
    for tidx, b_unsel, b_sel, txt in shop_defs:
        def make_shop(orig, bu=b_unsel, bs=b_sel, t=txt):
            c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
            draw_box_text(c, bu, t, dokdo_ttf, (215, 220, 225), (165, 172, 180), stroke_w=5, stroke_col=(20, 26, 38, 255))
            draw_box_text(c, bs, t, dokdo_ttf, (255, 255, 205), (40, 205, 225),
                          stroke_w=5, stroke_col=(10, 45, 110, 255), outer_stroke_w=8, outer_stroke_col=(255, 255, 255, 200))
            return c
        specs.append(("data/ui/shop/eng/shop_text00.xfbin", tidx, make_shop))

    # 16. tonmt_text00.xfbin#3 (192x288): Condition 1 / Condition 2
    def make_tonmt3(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        draw_box_text(c, (2, 25, 189, 130), "조건 1", dokdo_ttf, (255, 255, 255), (210, 235, 255), stroke_w=4, stroke_col=(15, 30, 80, 255))
        draw_box_text(c, (3, 169, 189, 274), "조건 2", dokdo_ttf, (255, 255, 255), (210, 235, 255), stroke_w=4, stroke_col=(15, 30, 80, 255))
        return c
    specs.append(("data/ui/tonmt/eng/tonmt_text00.xfbin", 3, make_tonmt3))

    # 17. tonmt_text00.xfbin#5 (960x360): Free / Perpetual Change / Challenge Tournament
    def make_tonmt5(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        draw_box_text(c, (3, 11, 841, 101), "프리 토너먼트", dokdo_ttf, (45, 125, 235), (15, 55, 155),
                      stroke_w=5, stroke_col=(255, 248, 215, 255), align="left")
        draw_box_text(c, (2, 130, 957, 238), "상시 변화 토너먼트", dokdo_ttf, (235, 95, 25), (145, 35, 5),
                      stroke_w=5, stroke_col=(255, 248, 215, 255), align="left")
        draw_box_text(c, (1, 250, 952, 358), "챌린지 토너먼트", dokdo_ttf, (125, 225, 45), (30, 145, 25),
                      stroke_w=5, stroke_col=(255, 248, 215, 255), align="left")
        return c
    specs.append(("data/ui/tonmt/eng/tonmt_text00.xfbin", 5, make_tonmt5))

    # 18. vs_text00.xfbin#0 (384x384): Final / Semifinal / First Battle / Battle
    def make_vs0(orig):
        c = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        for box, txt in [
            ((104, 8, 280, 66), "결승"),
            ((47, 82, 336, 141), "준결승"),
            ((20, 157, 359, 216), "1회전"),
            ((46, 232, 224, 291), "배틀"),
        ]:
            draw_box_text(c, box, txt, dokdo_ttf, (215, 20, 0), (245, 105, 0),
                          stroke_w=3, stroke_col=(255, 255, 255, 255), glow_w=6, glow_col=(255, 255, 255, 230), glow_rad=3.0)
        return c
    specs.append(("data/ui/vs/eng/vs_text00.xfbin", 0, make_vs0))

    # Group by xfbin file so multiple textures in the same file are patched together!
    by_file = {}
    for rel, tidx, fn in specs:
        by_file.setdefault(rel, []).append((tidx, fn))

    updated_files = 0
    updated_texs = 0
    for rel, items in sorted(by_file.items()):
        sub = rel[len("data/"):] if rel.startswith("data/") else rel
        dst = os.path.join(out_win32_dir, sub.replace("/", os.sep))
        src = dst if os.path.exists(dst) else os.path.join(orig_dir, rel.replace("/", os.sep))
        with open(src, "rb") as f:
            data = bytearray(f.read())
        texs = find_ntp3_textures(bytes(data))
        for tidx, fn in items:
            info = texs[tidx]
            orig_im = decode_dxt5(bytes(data[info["px_off"]:info["px_off"]+info["px_len"]]), info["w"], info["h"])
            new_im = fn(orig_im)
            enc = encode_dxt5_rgba(new_im)
            assert len(enc) == info["px_len"]
            data[info["px_off"]:info["px_off"]+info["px_len"]] = enc
            updated_texs += 1
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as wf:
            wf.write(data)
        updated_files += 1
    print(f"Built {updated_files} multi-sprite .xfbin files ({updated_texs} Dokdo textures) -> {out_win32_dir}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig-dir", required=True)
    ap.add_argument("--out-win32", required=True)
    ap.add_argument("--dokdo", required=True)
    args = ap.parse_args()
    build_all_multisprite(args.orig_dir, args.out_win32, args.dokdo)
