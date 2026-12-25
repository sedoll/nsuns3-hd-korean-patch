#!/usr/bin/env python3
"""
Standalone CPK extractor for NARUTO SHIPPUDEN: Ultimate Ninja STORM 3 Full Burst HD.
Supports CRI @UTF TOC parsing, CyberConnect2 xorshift128 decryption, and CRILAYLA decompression.
"""
import os
import struct
import numpy as np


def decrypt_utf(data: bytes) -> bytes:
    if data[:4] == b"@UTF":
        return data
    out = bytearray(len(data))
    m = 0x655F
    t = 0x4115
    for i in range(len(data)):
        out[i] = data[i] ^ (m & 0xFF)
        m = (m * t) & 0xFFFF
    return bytes(out)


def _read_val(data, pos, col_type, read_cstr, data_offset):
    if col_type == 0:
        return data[pos], pos + 1
    elif col_type == 1:
        return struct.unpack(">b", data[pos : pos + 1])[0], pos + 1
    elif col_type == 2:
        return struct.unpack(">H", data[pos : pos + 2])[0], pos + 2
    elif col_type == 3:
        return struct.unpack(">h", data[pos : pos + 2])[0], pos + 2
    elif col_type == 4:
        return struct.unpack(">I", data[pos : pos + 4])[0], pos + 4
    elif col_type == 5:
        return struct.unpack(">i", data[pos : pos + 4])[0], pos + 4
    elif col_type == 6:
        return struct.unpack(">Q", data[pos : pos + 8])[0], pos + 8
    elif col_type == 7:
        return struct.unpack(">q", data[pos : pos + 8])[0], pos + 8
    elif col_type == 8:
        return struct.unpack(">f", data[pos : pos + 4])[0], pos + 4
    elif col_type == 10:
        off = struct.unpack(">I", data[pos : pos + 4])[0]
        return read_cstr(off), pos + 4
    elif col_type == 11:
        off, size = struct.unpack(">II", data[pos : pos + 8])
        return data[data_offset + off : data_offset + off + size], pos + 8
    raise ValueError(f"Unknown @UTF col_type {col_type}")


def parse_utf_table(data: bytes):
    data = decrypt_utf(data)
    if data[:4] != b"@UTF":
        raise ValueError(f"Not @UTF: {data[:4]!r}")
    rows_off, strings_off, data_off, _, num_cols, row_len, num_rows = struct.unpack(
        ">IIIIHHI", data[8:32]
    )
    rows_off += 8
    strings_off += 8
    data_off += 8

    def read_cstr(off):
        pos = strings_off + off
        end = data.find(b"\x00", pos)
        return data[pos:end].decode("utf-8", errors="replace")

    pos = 32
    columns = []
    for _ in range(num_cols):
        flags = data[pos]
        pos += 1
        name_off = struct.unpack(">I", data[pos : pos + 4])[0]
        pos += 4
        name = read_cstr(name_off)
        col_type = flags & 0x0F
        storage = flags & 0xF0
        const_val = None
        if storage == 0x30:
            const_val, pos = _read_val(data, pos, col_type, read_cstr, data_off)
        columns.append((name, col_type, storage, const_val))

    rows = []
    for r in range(num_rows):
        row = {}
        rpos = rows_off + r * row_len
        for name, col_type, storage, const_val in columns:
            if storage == 0x10:
                row[name] = None
            elif storage == 0x30:
                row[name] = const_val
            elif storage == 0x50:
                val, rpos = _read_val(data, rpos, col_type, read_cstr, data_off)
                row[name] = val
            else:
                row[name] = None
        rows.append(row)
    return rows


def generate_xorshift128_keystream(length: int) -> bytes:
    n_words = (length + 3) // 4
    x, y, z, w = 0x0C789DCC, 0x90D91837, 0xCDB024CF, 0x58EB75FD
    if n_words <= 4:
        return struct.pack(f"<{n_words}I", *[x, y, z, w][:n_words])[:length]
    words = [0] * n_words
    words[0], words[1], words[2], words[3] = x, y, z, w
    for i in range(4, n_words):
        t = (x ^ ((x << 11) & 0xFFFFFFFF)) & 0xFFFFFFFF
        x, y, z = y, z, w
        w = (w ^ (w >> 19) ^ t ^ (t >> 8)) & 0xFFFFFFFF
        words[i] = w
    return struct.pack(f"<{n_words}I", *words)[:length]


def xor_cc2(data: bytes) -> bytes:
    key = generate_xorshift128_keystream(len(data))
    return (np.frombuffer(data, dtype=np.uint8) ^ np.frombuffer(key, dtype=np.uint8)).tobytes()


def decompress_crilayla(data: bytes) -> bytes:
    if data[:8] != b"CRILAYLA":
        return data
    uncompressed_size, header_offset = struct.unpack("<II", data[8:16])
    raw_header = data[0x10 + header_offset : 0x10 + header_offset + 0x100]
    out = bytearray(0x100 + uncompressed_size)
    out[0:0x100] = raw_header

    input_end = 0x10 + header_offset - 1
    bit_pool = 0
    bits_left = 0

    def get_bits(n):
        nonlocal input_end, bit_pool, bits_left
        result = 0
        while n > 0:
            if bits_left == 0:
                bit_pool = data[input_end]
                input_end -= 1
                bits_left = 8
            take = min(n, bits_left)
            result = (result << take) | ((bit_pool >> (bits_left - take)) & ((1 << take) - 1))
            bits_left -= take
            n -= take
        return result

    out_pos = 0x100 + uncompressed_size
    vle_lens = (2, 3, 5, 8)
    while out_pos > 0x100:
        if get_bits(1) == 1:
            backref_off = out_pos + get_bits(13) + 3
            backref_len = 3
            level = 0
            while True:
                bits = vle_lens[level] if level < len(vle_lens) else 8
                val = get_bits(bits)
                backref_len += val
                if val != (1 << bits) - 1:
                    break
                level += 1
            for _ in range(backref_len):
                out_pos -= 1
                backref_off -= 1
                out[out_pos] = out[backref_off]
        else:
            out_pos -= 1
            out[out_pos] = get_bits(8)
    return bytes(out)


def list_cpk(path: str):
    with open(path, "rb") as f:
        if f.read(4) != b"CPK ":
            raise ValueError(f"Not a CPK archive: {path}")
        f.seek(8)
        utf_size = struct.unpack("<Q", f.read(8))[0]
        hdr = parse_utf_table(f.read(utf_size))[0]
        toc_off = hdr.get("TocOffset")
        content_off = hdr.get("ContentOffset")
        f.seek(toc_off + 8)
        toc_utf_size = struct.unpack("<Q", f.read(8))[0]
        toc_rows = parse_utf_table(f.read(toc_utf_size))
        base_off = min(toc_off, content_off) if content_off is not None else toc_off
        files = {}
        for r in toc_rows:
            d = r.get("DirName") or ""
            n = r.get("FileName") or ""
            full = f"{d}/{n}" if d else n
            files[full] = (r.get("FileSize", 0), r.get("ExtractSize", 0), base_off + r.get("FileOffset", 0))
        return files


def extract_from_cpk(cpk_path: str, targets: list, out_dir: str):
    files = list_cpk(cpk_path)
    with open(cpk_path, "rb") as f:
        for t in targets:
            if t not in files:
                raise FileNotFoundError(f"{t} not found in {cpk_path}")
            fsz, esz, off = files[t]
            f.seek(off)
            raw = f.read(fsz)
            if raw[:4] != b"NUCC" and raw[:8] != b"CRILAYLA":
                raw = xor_cc2(raw)
            dec = decompress_crilayla(raw)
            out_path = os.path.join(out_dir, t.replace("/", os.sep))
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "wb") as wf:
                wf.write(dec)
            print(f"Extracted {t} ({len(dec):,} bytes)")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cpk", help="Path to dlc/data/disc/dataRegion.cpk")
    ap.add_argument("--out", default="extracted")
    args = ap.parse_args()
    extract_from_cpk(
        args.cpk,
        [
            "data/message/WIN64/eng/messageInfo.bin.xfbin",
            "data/ui/font/xfgame_cmn.fnt.xfbin",
        ],
        args.out,
    )
