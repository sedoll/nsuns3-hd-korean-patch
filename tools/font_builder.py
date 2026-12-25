#!/usr/bin/env python3
"""
Korean NFH + NUT (DXT5) Font Builder for NARUTO SHIPPUDEN: Ultimate Ninja STORM 3 Full Burst HD.
Generates a drop-in `xfgame_cmn.fnt.xfbin` supporting ASCII, punctuation, symbols, and Korean Hangul.
"""
import os
import struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Exact XFBIN header + chunk table from Storm 3 HD chi/xfgame_cmn.fnt.xfbin (ver 0x68, 0xCC bytes)
XFBIN_PREFIX = bytes.fromhex(
    "4e554343000000680000000000000000"
    "000000b0000000020068820000000003"
    "0000002b000000020000001600000003"
    "00000017000000030000002400000003"
    "000000006e7563634368756e6b466f6e"
    "74006e7563634368756e6b5061676500"
    "6e7563634368756e6b496e6465780078"
    "6667616d655f636d6e2e666e742e7866"
    "62696e0000786667616d655f636d6e00"
    "506167653000696e6465780000000000"
    "00000000000000000000000100000001"
    "00000001000000020000000100000002"
    "000000000000000100000002"
)

XFBIN_SUFFIX = bytes.fromhex(
    "0000000800000001006800000000000300000000"
)

GIDX_MAGIC = 0x11110002


def encode_dxt5_white_alpha(alpha_img: np.ndarray) -> bytes:
    """
    Fast vectorized DXT5 (BC3) encoder for pure white RGB (255,255,255) + 8-bit Alpha.
    Input: 2D uint8 array of shape (H, W), both divisible by 4.
    Output: H * W bytes of BC3 compressed texture data.
    """
    h, w = alpha_img.shape
    bh, bw = h // 4, w // 4
    # Reshape into (bh, bw, 16)
    blocks = alpha_img.reshape(bh, 4, bw, 4).transpose(0, 2, 1, 3).reshape(bh, bw, 16)

    a0 = blocks.max(axis=2).astype(np.int32)
    a1 = blocks.min(axis=2).astype(np.int32)

    # Ensure a0 > a1 when not constant so 8-level interpolation mode is used
    same = (a0 == a1)
    # For constant blocks, a0=a1, all indices 0 -> decodes to a0
    # For non-constant blocks, a0 > a1 -> 8-level palette:
    # pal[0]=a0, pal[1]=a1, pal[2..7] = ((6-i)*a0 + (1+i)*a1) // 7
    pal = np.zeros((bh, bw, 8), dtype=np.int32)
    pal[:, :, 0] = a0
    pal[:, :, 1] = a1
    for i in range(6):
        pal[:, :, 2 + i] = ((6 - i) * a0 + (1 + i) * a1 + 3) // 7

    # Find nearest palette index for each of 16 pixels
    # blocks: (bh, bw, 16, 1), pal: (bh, bw, 1, 8)
    diff = np.abs(blocks[:, :, :, None].astype(np.int32) - pal[:, :, None, :])
    idx = np.argmin(diff, axis=3).astype(np.uint64)  # (bh, bw, 16)
    # For constant blocks, force idx=0
    idx = np.where(same[:, :, None], np.uint64(0), idx)

    # Pack 16 3-bit indices into 48 bits (6 bytes, LE)
    abits = np.zeros((bh, bw), dtype=np.uint64)
    for p in range(16):
        abits |= (idx[:, :, p] << np.uint64(3 * p))

    out = np.empty((bh, bw, 16), dtype=np.uint8)
    out[:, :, 0] = a0.astype(np.uint8)
    out[:, :, 1] = a1.astype(np.uint8)
    for b in range(6):
        out[:, :, 2 + b] = ((abits >> np.uint64(8 * b)) & np.uint64(0xFF)).astype(np.uint8)
    # Pure white RGB565 (0xFFFF, 0xFFFF) + all color indices 0
    out[:, :, 8] = 0xFF
    out[:, :, 9] = 0xFF
    out[:, :, 10] = 0xFF
    out[:, :, 11] = 0xFF
    out[:, :, 12:16] = 0x00
    return out.tobytes()


def build_ntp3_dxt5(alpha_img: np.ndarray) -> bytes:
    """Build a 1-texture NTP3 (NUT) block with DXT5 format (fmt=0x02)."""
    h, w = alpha_img.shape
    dxt5_data = encode_dxt5_white_alpha(alpha_img)
    data_sz = len(dxt5_data)
    tex_hdr_sz = 0x50
    total_sz = tex_hdr_sz + data_sz

    # 16-byte NTP3 header
    hdr = struct.pack(">4sHHII", b"NTP3", 0x0100, 1, 0, 0)
    # 0x50-byte texture entry header matching xfgame_cmn.fnt.xfbin
    tex_hdr = struct.pack(
        ">IIIHHHHHH",
        total_sz,
        0,
        data_sz,
        tex_hdr_sz,
        0,
        0x0001,  # mipmaps=1
        0x0002,  # fmt=0x02 (DXT5)
        w,
        h,
    )
    tex_hdr += b"\x00" * 24  # padding to 0x30
    tex_hdr += b"eXt\x00" + struct.pack(">III", 0x20, 0x10, 0)
    tex_hdr += b"GIDX" + struct.pack(">III", 0x10, GIDX_MAGIC, 0)
    assert len(tex_hdr) == tex_hdr_sz
    return hdr + tex_hdr + dxt5_data


def get_default_korean_charset(extra_chars=None):
    """
    Build a sorted list of UTF-16 BMP codepoints:
    - Control & ASCII (0x0A, 0x0D, 0x20..0x7E)
    - Common Latin/punctuation/symbols used by Storm 3
    - All 2,350 KS X 1001 Hangul syllables (euc-kr)
    - Any additional characters found in translated text
    """
    chars = {0x000A, 0x000D}
    for c in range(0x0020, 0x007F):
        chars.add(c)
    # Useful symbols & punctuation
    for ch in "·…‘’“”※★☆♪✦→←↑↓×÷±°™∞─│┌┐└┘├┤┬┴┼■□▲△▼▽◆◇●○◎※〜～「」『』【】〈〉《》・、。！？：；（）［］｛｝～—–":
        chars.add(ord(ch))
    # KS X 1001 2,350 standard Hangul syllables
    for b1 in range(0xB0, 0xC9):
        for b2 in range(0xA1, 0xFF):
            try:
                ch = bytes([b1, b2]).decode("euc-kr")
                if len(ch) == 1 and 0xAC00 <= ord(ch) <= 0xD7A3:
                    chars.add(ord(ch))
            except UnicodeDecodeError:
                pass
    # Hangul Jamo compatibility (ㄱ..ㅎ, ㅏ..ㅣ)
    for c in range(0x3131, 0x3164):
        chars.add(c)
    if extra_chars:
        for ch in extra_chars:
            cp = ord(ch)
            if 0x0001 <= cp <= 0xFFFF:
                chars.add(cp)
    return sorted(chars)


def build_korean_font_xfbin(
    ttf_path: str,
    out_path: str,
    codepoints=None,
    font_size: int = 23,
    line_height: int = 28,
    atlas_w: int = 2048,
    atlas_h: int = 2048,
    font_name: str = "NanumGothic",
    style_name: str = "Bold",
):
    if codepoints is None:
        codepoints = get_default_korean_charset()
    else:
        codepoints = sorted(set(codepoints) | {0x000A, 0x000D, 0x0020})

    font = ImageFont.truetype(ttf_path, font_size)
    ascent, descent = font.getmetrics()

    # Create 8-bit grayscale alpha atlas
    atlas = Image.new("L", (atlas_w, atlas_h), 0)
    draw = ImageDraw.Draw(atlas)

    pad = 3
    cur_x = pad
    cur_y = 1
    row_h = 0

    glyph_records = []  # (cp, x, y, gw, gh, bx, by, ax, oy, u1, lh)

    # First pass: pack all glyphs
    for cp in codepoints:
        ch = chr(cp)
        if cp in (0x000A, 0x000D, 0x0020):
            gw, gh = 0, 0
            bx, by = 0, 0
            ax = 9 if cp == 0x0020 else 10
            gx, gy = cur_x, cur_y
            cur_x += 3
            if cur_x + 4 >= atlas_w:
                cur_x = pad
                cur_y += max(row_h, line_height) + pad
                row_h = 0
            glyph_records.append((cp, gx, gy, 0, 0, bx, by, ax, -ax // 2, line_height, line_height))
            continue

        # Render onto a temporary canvas to get tight pixel bounding box
        bbox = font.getbbox(ch, anchor="ls")  # baseline at y=0
        if bbox is None:
            gw, gh = 0, 0
            adv = max(8, int(round(font.getlength(ch))))
            glyph_records.append((cp, cur_x, cur_y, 0, 0, 0, 0, adv, -adv // 2, line_height, line_height))
            continue

        l, t, r, b = bbox
        gw = max(0, r - l)
        gh = max(0, b - t)
        if gw > 255 or gh > 255:
            gw = min(gw, 255)
            gh = min(gh, 255)

        if cur_x + gw + pad >= atlas_w:
            cur_x = pad
            cur_y += row_h + pad
            row_h = 0

        if cur_y + gh + pad >= atlas_h:
            raise RuntimeError(
                f"Atlas {atlas_w}x{atlas_h} overflow at glyph {len(glyph_records)}/{len(codepoints)} (U+{cp:04X})"
            )

        # Draw glyph at (cur_x - l, cur_y - t) so its tight bbox sits at (cur_x, cur_y)
        draw.text((cur_x - l, cur_y - t), ch, font=font, fill=255, anchor="ls")

        adv = int(round(font.getlength(ch)))
        if adv < gw + max(0, l):
            adv = gw + max(0, l) + 1
        bx = l
        by = -t  # distance from baseline up to top of glyph
        oy = -(gw // 2)
        u1 = max(0, (line_height - gh) // 2)

        glyph_records.append((cp, cur_x, cur_y, gw, gh, bx, by, adv, oy, u1, line_height))
        cur_x += gw + pad
        if gh > row_h:
            row_h = gh

    # Group by high byte to build the 256-entry lookup table and bidx/brem
    by_hi = {}
    for idx, rec in enumerate(glyph_records):
        hi = rec[0] >> 8
        by_hi.setdefault(hi, []).append((idx, rec[0] & 0xFF))

    lookup_table = []
    for hi in range(256):
        if hi not in by_hi:
            lookup_table.append(-2147483647)  # 0x80000001
        else:
            first_idx, first_lo = by_hi[hi][0]
            lookup_table.append(first_idx - first_lo)

    # Build bidx and brem per glyph
    bidx_map = {}
    brem_map = {}
    for hi, items in by_hi.items():
        cnt = len(items)
        for pos_in_bucket, (idx, _) in enumerate(items):
            bidx_map[idx] = pos_in_bucket
            brem_map[idx] = cnt - 1 - pos_in_bucket

    # Build NFH binary block
    nfh_hdr = struct.pack(">4sIII", b"NFH\x00", line_height, len(glyph_records), 0)
    nfh_hdr += font_name.encode("ascii")[:31].ljust(32, b"\x00")
    nfh_hdr += style_name.encode("ascii")[:31].ljust(32, b"\x00")
    nfh_tbl = struct.pack(">256i", *lookup_table)

    glyph_buf = bytearray()
    for idx, (cp, gx, gy, gw, gh, bx, by, adv, oy, u1, lh) in enumerate(glyph_records):
        entry = struct.pack(
            ">IHHhhhhhhBBHBB6s",
            GIDX_MAGIC,
            gx,
            gy,
            int(bx * 64),
            int(by * 64),
            int(adv * 64),
            int(oy * 64),
            int(u1 * 64),
            int(lh * 64),
            gw,
            gh,
            cp,
            bidx_map[idx],
            brem_map[idx],
            b"\x00" * 6,
        )
        glyph_buf.extend(entry)

    nfh_bytes = nfh_hdr + nfh_tbl + bytes(glyph_buf)
    tex_bytes = build_ntp3_dxt5(np.array(atlas, dtype=np.uint8))

    chunk_payload = struct.pack(">II", len(nfh_bytes), len(tex_bytes)) + nfh_bytes + tex_bytes
    chunk_hdr = struct.pack(">IIHH", len(chunk_payload), 0, 0x0068, 0x8200)

    xfbin_bytes = XFBIN_PREFIX + chunk_hdr + chunk_payload + XFBIN_SUFFIX
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(xfbin_bytes)

    return len(glyph_records), cur_y + row_h, atlas


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--ttf", required=True, help="Path to Korean TrueType font (e.g., NanumGothic-Bold.ttf)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", type=int, default=23)
    ap.add_argument("--preview", default=None)
    args = ap.parse_args()

    cnt, used_h, atlas = build_korean_font_xfbin(args.ttf, args.out, font_size=args.size)
    print(f"Built {args.out}: {cnt} glyphs, used atlas height={used_h}/2048 px")
    if args.preview:
        atlas.crop((0, 0, 1024, min(512, used_h + 16))).save(args.preview)
        print(f"Saved preview to {args.preview}")
