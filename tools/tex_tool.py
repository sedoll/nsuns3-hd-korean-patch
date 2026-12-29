#!/usr/bin/env python3
"""
NTP3 (NUT) DXT5 (BC3) texture extractor and in-place injector for Storm 3 HD .xfbin files.
"""
import os
import struct
import numpy as np
from PIL import Image


def decode_dxt5(data: bytes, w: int, h: int) -> Image.Image:
    bw, bh = w // 4, h // 4
    blocks = np.frombuffer(data[: bw * bh * 16], dtype=np.uint8).reshape((bh, bw, 16))

    a0 = blocks[:, :, 0].astype(np.int32)
    a1 = blocks[:, :, 1].astype(np.int32)
    abits = np.zeros((bh, bw), dtype=np.uint64)
    for b in range(6):
        abits |= blocks[:, :, 2 + b].astype(np.uint64) << np.uint64(8 * b)

    apal = np.zeros((bh, bw, 8), dtype=np.int32)
    apal[:, :, 0] = a0
    apal[:, :, 1] = a1
    gt = a0 > a1
    for i in range(6):
        apal[:, :, 2 + i] = np.where(
            gt,
            ((6 - i) * a0 + (1 + i) * a1) // 7,
            ((4 - i) * a0 + (1 + i) * a1) // 5 if i < 4 else (0 if i == 4 else 255),
        )

    alpha = np.zeros((bh, bw, 16), dtype=np.uint8)
    for p in range(16):
        idx = ((abits >> np.uint64(3 * p)) & np.uint64(7)).astype(np.int32)
        alpha[:, :, p] = np.take_along_axis(apal, idx[:, :, None], axis=2)[:, :, 0].astype(np.uint8)

    c0 = blocks[:, :, 8].astype(np.uint16) | (blocks[:, :, 9].astype(np.uint16) << 8)
    c1 = blocks[:, :, 10].astype(np.uint16) | (blocks[:, :, 11].astype(np.uint16) << 8)
    cbits = (
        blocks[:, :, 12].astype(np.uint32)
        | (blocks[:, :, 13].astype(np.uint32) << 8)
        | (blocks[:, :, 14].astype(np.uint32) << 16)
        | (blocks[:, :, 15].astype(np.uint32) << 24)
    )

    def rgb565_to_888(c):
        r = ((c >> 11) & 31) * 255 // 31
        g = ((c >> 5) & 63) * 255 // 63
        b = (c & 31) * 255 // 31
        return r.astype(np.int32), g.astype(np.int32), b.astype(np.int32)

    r0, g0, b0 = rgb565_to_888(c0)
    r1, g1, b1 = rgb565_to_888(c1)
    cpal = np.zeros((bh, bw, 4, 3), dtype=np.int32)
    cpal[:, :, 0] = np.stack([r0, g0, b0], axis=-1)
    cpal[:, :, 1] = np.stack([r1, g1, b1], axis=-1)
    cpal[:, :, 2] = (2 * cpal[:, :, 0] + cpal[:, :, 1]) // 3
    cpal[:, :, 3] = (cpal[:, :, 0] + 2 * cpal[:, :, 1]) // 3

    rgba = np.zeros((bh, bw, 16, 4), dtype=np.uint8)
    for p in range(16):
        idx = ((cbits >> np.uint32(2 * p)) & np.uint32(3)).astype(np.int32)
        for ch in range(3):
            rgba[:, :, p, ch] = np.take_along_axis(cpal[:, :, :, ch], idx[:, :, None], axis=2)[:, :, 0].astype(np.uint8)
        rgba[:, :, p, 3] = alpha[:, :, p]

    rgba = rgba.reshape((bh, bw, 4, 4, 4)).transpose((0, 2, 1, 3, 4)).reshape((h, w, 4))
    return Image.fromarray(rgba, "RGBA")


def encode_dxt5_rgba(img: Image.Image) -> bytes:
    """Fast vectorized RGBA DXT5 (BC3) encoder using bounding-box RGB565 endpoints + 8-level alpha."""
    arr = np.array(img.convert("RGBA"), dtype=np.uint8)
    h, w, _ = arr.shape
    assert w % 4 == 0 and h % 4 == 0, f"Dimensions must be multiples of 4, got {w}x{h}"
    bh, bw = h // 4, w // 4
    blocks = arr.reshape(bh, 4, bw, 4, 4).transpose(0, 2, 1, 3, 4).reshape(bh, bw, 16, 4)

    # --- Alpha block (bytes 0..7) ---
    alpha = blocks[:, :, :, 3]
    a0 = alpha.max(axis=2).astype(np.int32)
    a1 = alpha.min(axis=2).astype(np.int32)
    same_a = a0 == a1

    apal = np.zeros((bh, bw, 8), dtype=np.int32)
    apal[:, :, 0] = a0
    apal[:, :, 1] = a1
    for i in range(6):
        apal[:, :, 2 + i] = ((6 - i) * a0 + (1 + i) * a1 + 3) // 7

    adiff = np.abs(alpha[:, :, :, None].astype(np.int32) - apal[:, :, None, :])
    aidx = np.argmin(adiff, axis=3).astype(np.uint64)
    aidx = np.where(same_a[:, :, None], np.uint64(0), aidx)

    abits = np.zeros((bh, bw), dtype=np.uint64)
    for p in range(16):
        abits |= aidx[:, :, p] << np.uint64(3 * p)

    # --- Color block (bytes 8..15) ---
    # Ignore fully transparent pixels when computing RGB min/max so transparent black doesn't pollute edges!
    rgb = blocks[:, :, :, :3].astype(np.int32)
    vis = alpha > 0  # (bh, bw, 16)
    any_vis = vis.any(axis=2)  # (bh, bw)
    vis_3 = vis[:, :, :, None]

    # Masked min/max per block
    rgb_for_max = np.where(vis_3, rgb, 0)
    rgb_for_min = np.where(vis_3, rgb, 255)
    cmax = rgb_for_max.max(axis=2)  # (bh, bw, 3)
    cmin = rgb_for_min.min(axis=2)
    cmin = np.where(any_vis[:, :, None], cmin, 0)
    cmax = np.where(any_vis[:, :, None], cmax, 0)

    def rgb888_to_565(c):
        r = (c[:, :, 0] * 31 + 127) // 255
        g = (c[:, :, 1] * 63 + 127) // 255
        b = (c[:, :, 2] * 31 + 127) // 255
        return ((r << 11) | (g << 5) | b).astype(np.uint16)

    c0 = rgb888_to_565(cmax)
    c1 = rgb888_to_565(cmin)
    # In BC3 color block, always use 4-color mode (c0 > c1)
    swap = c0 < c1
    c0_f = np.where(swap, c1, c0)
    c1_f = np.where(swap, c0, c1)

    def rgb565_to_888(c):
        r = ((c >> 11) & 31) * 255 // 31
        g = ((c >> 5) & 63) * 255 // 63
        b = (c & 31) * 255 // 31
        return np.stack([r, g, b], axis=-1).astype(np.int32)

    p0 = rgb565_to_888(c0_f)
    p1 = rgb565_to_888(c1_f)
    cpal = np.zeros((bh, bw, 4, 3), dtype=np.int32)
    cpal[:, :, 0] = p0
    cpal[:, :, 1] = p1
    cpal[:, :, 2] = (2 * p0 + p1 + 1) // 3
    cpal[:, :, 3] = (p0 + 2 * p1 + 1) // 3

    # Weighted RGB squared error
    cdiff = rgb[:, :, :, None, :] - cpal[:, :, None, :, :]  # (bh, bw, 16, 4, 3)
    cerr = cdiff[:, :, :, :, 0] ** 2 * 2 + cdiff[:, :, :, :, 1] ** 2 * 4 + cdiff[:, :, :, :, 2] ** 2
    cidx = np.argmin(cerr, axis=3).astype(np.uint32)
    cidx = np.where((c0_f == c1_f)[:, :, None], np.uint32(0), cidx)

    cbits = np.zeros((bh, bw), dtype=np.uint32)
    for p in range(16):
        cbits |= cidx[:, :, p] << np.uint32(2 * p)

    out = np.empty((bh, bw, 16), dtype=np.uint8)
    out[:, :, 0] = a0.astype(np.uint8)
    out[:, :, 1] = a1.astype(np.uint8)
    for b in range(6):
        out[:, :, 2 + b] = ((abits >> np.uint64(8 * b)) & np.uint64(0xFF)).astype(np.uint8)
    out[:, :, 8] = (c0_f & 0xFF).astype(np.uint8)
    out[:, :, 9] = (c0_f >> 8).astype(np.uint8)
    out[:, :, 10] = (c1_f & 0xFF).astype(np.uint8)
    out[:, :, 11] = (c1_f >> 8).astype(np.uint8)
    for b in range(4):
        out[:, :, 12 + b] = ((cbits >> np.uint32(8 * b)) & np.uint32(0xFF)).astype(np.uint8)
    return out.tobytes()


def find_ntp3_textures(xfbin_bytes: bytes):
    """Find all NTP3 texture blocks inside an XFBIN file."""
    results = []
    pos = 0
    while True:
        idx = xfbin_bytes.find(b"NTP3", pos)
        if idx == -1:
            break
        ver, tcnt = struct.unpack(">HH", xfbin_bytes[idx + 4 : idx + 8])
        toff = idx + 16
        for t in range(tcnt):
            t_tot, _, t_dat, t_hdr, _, t_mip, t_fmt, t_w, t_h = struct.unpack(
                ">IIIHHHHHH", xfbin_bytes[toff : toff + 24]
            )
            px_off = toff + t_hdr
            results.append({
                "ntp3_off": idx,
                "tex_idx": t,
                "px_off": px_off,
                "px_len": t_dat,
                "fmt": t_fmt,
                "w": t_w,
                "h": t_h,
                "mip": t_mip,
            })
            toff += t_tot
        pos = idx + 4
    return results


def replace_xfbin_texture(orig_xfbin: str, out_xfbin: str, tex_index: int, new_img: Image.Image):
    with open(orig_xfbin, "rb") as f:
        data = bytearray(f.read())
    textures = find_ntp3_textures(bytes(data))
    info = textures[tex_index]
    assert info["fmt"] == 0x2, f"Expected DXT5 (fmt=0x2), got 0x{info['fmt']:x}"
    assert new_img.size == (info["w"], info["h"]), f"Size mismatch: {new_img.size} != {(info['w'], info['h'])}"
    encoded = encode_dxt5_rgba(new_img)
    assert len(encoded) == info["px_len"], f"DXT5 len mismatch: {len(encoded)} != {info['px_len']}"
    data[info["px_off"] : info["px_off"] + info["px_len"]] = encoded
    os.makedirs(os.path.dirname(os.path.abspath(out_xfbin)), exist_ok=True)
    with open(out_xfbin, "wb") as f:
        f.write(data)
    return info
