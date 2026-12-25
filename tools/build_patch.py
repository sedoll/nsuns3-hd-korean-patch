#!/usr/bin/env python3
"""
Build the Korean patch files (`messageInfo.bin.xfbin` and `xfgame_cmn.fnt.xfbin`)
from `translations/ko_kr.json` and an original extracted `messageInfo.bin.xfbin`.
"""
import argparse
import json
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

from font_builder import build_korean_font_xfbin, get_default_korean_charset
from message_tool import parse_message_info, rebuild_message_info


def main():
    ap = argparse.ArgumentParser(description="Build Storm 3 HD Korean patch files.")
    ap.add_argument("--orig-msg", required=True, help="Path to original WIN64/eng/messageInfo.bin.xfbin")
    ap.add_argument("--trans", default=os.path.join(REPO, "translations", "ko_kr.json"), help="Path to ko_kr.json")
    ap.add_argument("--ttf", required=True, help="Path to OFL Korean TrueType font (e.g., NanumGothic-Bold.ttf)")
    ap.add_argument("--out-dir", default=os.path.join(REPO, "patch"), help="Output patch root directory")
    ap.add_argument("--font-size", type=int, default=23)
    args = ap.parse_args()

    with open(args.trans, "r", encoding="utf-8") as f:
        translations = json.load(f)
    print(f"Loaded {len(translations):,} translations from {args.trans}")

    out_msg = os.path.join(args.out_dir, "dlc", "data_win32", "message", "WIN64", "eng", "messageInfo.bin.xfbin")
    rebuild_message_info(args.orig_msg, translations, out_msg)

    parsed_new = parse_message_info(out_msg)
    parsed_orig = parse_message_info(args.orig_msg)
    assert len(parsed_new["entries"]) == len(parsed_orig["entries"])
    for a, b in zip(parsed_orig["entries"], parsed_new["entries"]):
        assert a["crc32"] == b["crc32"], f"CRC mismatch at entry {a['index']}"

    used_chars = set()
    for e in parsed_new["entries"]:
        for field in ("extra", "main"):
            if e[field]:
                used_chars.update(e[field])
    bmp_chars = {c for c in used_chars if 0x0001 <= ord(c) <= 0xFFFF}

    charset = get_default_korean_charset(extra_chars=bmp_chars)
    out_font = os.path.join(args.out_dir, "dlc", "data_win32", "ui", "font", "xfgame_cmn.fnt.xfbin")
    gcnt, used_h, _ = build_korean_font_xfbin(
        ttf_path=args.ttf,
        out_path=out_font,
        codepoints=charset,
        font_size=args.font_size,
        line_height=28,
        atlas_w=2048,
        atlas_h=2048,
    )
    print(f"Built Korean font -> {out_font}: {gcnt:,} glyphs, atlas height={used_h}/2048 px")

    # Verify NFH lookup table integrity
    with open(out_font, "rb") as f:
        fdata = f.read()
    pos = fdata.find(b"NFH\x00")
    nfh_sz, _ = struct.unpack(">II", fdata[pos - 8 : pos])
    nfh = fdata[pos : pos + nfh_sz]
    _, _, cnt, _ = struct.unpack(">4sIII", nfh[:16])
    assert cnt == gcnt
    tbl = struct.unpack(">256i", nfh[0x50:0x450])
    glyphs = [struct.unpack(">IHHhhhhhhBBHBB", nfh[0x450 + i * 32 : 0x450 + i * 32 + 26]) for i in range(cnt)]
    glyph_cps = {g[11] for g in glyphs}
    missing = [ord(c) for c in bmp_chars if ord(c) not in glyph_cps]
    assert not missing, f"Missing BMP glyphs: {missing[:10]}"

    by_hi = {}
    for idx, g in enumerate(glyphs):
        by_hi.setdefault(g[11] >> 8, []).append((idx, g[11] & 0xFF))
    for hi in range(256):
        if hi not in by_hi:
            assert tbl[hi] == -2147483647
        else:
            first_idx, first_lo = by_hi[hi][0]
            assert tbl[hi] == first_idx - first_lo
    print("VERIFIED: 0 missing BMP glyphs, 0 NFH errors, all CRC32 entries intact!")


if __name__ == "__main__":
    main()
