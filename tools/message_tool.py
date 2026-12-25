#!/usr/bin/env python3
"""
messageInfo.bin.xfbin extractor and rebuilder for NARUTO SHIPPUDEN: Ultimate Ninja STORM 3 Full Burst HD.
Preserves all 28,109 CRC32 message IDs, voice cue metadata, and XFBIN headers verbatim.
"""
import json
import os
import struct


def read_cstr(buf: bytes, off: int) -> str:
    end = buf.find(b"\x00", off)
    if end == -1:
        end = len(buf)
    return buf[off:end].decode("utf-8", errors="replace")


def parse_message_info(xfbin_path: str):
    with open(xfbin_path, "rb") as f:
        data = f.read()

    # Locate nuccChunkBinary header (at 0x10c)
    chunk_off = 0x10C
    chunk_sz = struct.unpack(">I", data[chunk_off : chunk_off + 4])[0]
    payload_sz = struct.unpack(">I", data[chunk_off + 12 : chunk_off + 16])[0]
    assert chunk_sz == payload_sz + 4, f"Unexpected chunk_sz={chunk_sz} vs payload_sz={payload_sz}"

    payload_off = chunk_off + 16  # 0x11c
    payload = data[payload_off : payload_off + payload_sz]
    prefix = data[:chunk_off]
    chunk_meta = data[chunk_off + 4 : chunk_off + 12]
    suffix = data[payload_off + payload_sz :]

    pver, count, entries_rel = struct.unpack("<IIQ", payload[:16])
    entries_off = 8 + entries_rel

    entries = []
    for i in range(count):
        eoff = entries_off + i * 40
        raw_entry = payload[eoff : eoff + 40]
        crc32 = struct.unpack("<I", raw_entry[0:4])[0]
        p1 = struct.unpack("<q", raw_entry[8:16])[0]
        p2 = struct.unpack("<q", raw_entry[16:24])[0]
        extra = read_cstr(payload, eoff + 8 + p1) if p1 != 0 else None
        main = read_cstr(payload, eoff + 16 + p2) if p2 != 0 else None
        entries.append({
            "index": i,
            "crc32": f"0x{crc32:08x}",
            "extra": extra,
            "main": main,
            "_raw_head": raw_entry[0:8],
            "_raw_tail": raw_entry[24:40],
        })

    return {
        "prefix": prefix,
        "chunk_meta": chunk_meta,
        "suffix": suffix,
        "version": pver,
        "entries": entries,
    }


def rebuild_message_info(orig_xfbin_path: str, translations: dict, out_xfbin_path: str):
    """
    translations: dict mapping original English string -> translated Korean string.
    Applies to both `main` and `extra` fields when present in translations.
    """
    parsed = parse_message_info(orig_xfbin_path)
    entries = parsed["entries"]
    count = len(entries)
    entries_start = 16
    str_pool_start = entries_start + count * 40

    # Build string pool with 8-byte alignment and deduplication
    str_pool = bytearray()
    str_offsets = {}

    def add_str(s: str) -> int:
        if s in str_offsets:
            return str_offsets[s]
        off = str_pool_start + len(str_pool)
        encoded = s.encode("utf-8") + b"\x00"
        pad = (8 - (len(encoded) % 8)) % 8
        str_pool.extend(encoded)
        if pad:
            str_pool.extend(b"\x00" * pad)
        str_offsets[s] = off
        return off

    entry_buf = bytearray(count * 40)
    translated_main = 0
    translated_extra = 0

    for i, e in enumerate(entries):
        eoff = entries_start + i * 40
        extra = e["extra"]
        main = e["main"]

        if extra is not None and extra in translations and translations[extra]:
            extra = translations[extra]
            translated_extra += 1
        if main is not None and main in translations and translations[main]:
            main = translations[main]
            translated_main += 1

        p1 = (add_str(extra) - (eoff + 8)) if extra is not None else 0
        p2 = (add_str(main) - (eoff + 16)) if main is not None else 0

        entry_buf[i * 40 : i * 40 + 8] = e["_raw_head"]
        entry_buf[i * 40 + 8 : i * 40 + 16] = struct.pack("<q", p1)
        entry_buf[i * 40 + 16 : i * 40 + 24] = struct.pack("<q", p2)
        entry_buf[i * 40 + 24 : i * 40 + 40] = e["_raw_tail"]

    payload = struct.pack("<IIQ", parsed["version"], count, 8) + bytes(entry_buf) + bytes(str_pool)
    chunk_sz = len(payload) + 4
    out = (
        parsed["prefix"]
        + struct.pack(">I", chunk_sz)
        + parsed["chunk_meta"]
        + struct.pack(">I", len(payload))
        + payload
        + parsed["suffix"]
    )

    os.makedirs(os.path.dirname(os.path.abspath(out_xfbin_path)), exist_ok=True)
    with open(out_xfbin_path, "wb") as f:
        f.write(out)

    print(
        f"Rebuilt {out_xfbin_path}: {len(out):,} bytes, {count} entries "
        f"(translated main={translated_main}, extra={translated_extra})"
    )


def extract_unique_strings(xfbin_path: str, out_json_path: str):
    parsed = parse_message_info(xfbin_path)
    unique = []
    seen = set()
    for e in parsed["entries"]:
        for field in ("extra", "main"):
            s = e[field]
            if s and s not in seen:
                seen.add(s)
                unique.append(s)
    os.makedirs(os.path.dirname(os.path.abspath(out_json_path)), exist_ok=True)
    with open(out_json_path, "w", encoding="utf-8") as f:
        json.dump(unique, f, ensure_ascii=False, indent=2)
    print(f"Extracted {len(unique):,} unique non-empty strings to {out_json_path}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_ext = sub.add_parser("extract")
    p_ext.add_argument("xfbin")
    p_ext.add_argument("out_json")
    p_bld = sub.add_parser("build")
    p_bld.add_argument("orig_xfbin")
    p_bld.add_argument("trans_json")
    p_bld.add_argument("out_xfbin")
    args = ap.parse_args()

    if args.cmd == "extract":
        extract_unique_strings(args.xfbin, args.out_json)
    elif args.cmd == "build":
        with open(args.trans_json, "r", encoding="utf-8") as f:
            trans = json.load(f)
        rebuild_message_info(args.orig_xfbin, trans, args.out_xfbin)
