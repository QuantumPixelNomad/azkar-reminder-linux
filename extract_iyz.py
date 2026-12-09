#!/usr/bin/env python3
# SPDX-License-Identifier: 0BSD
"""
Extractor for the 'SmartSetup' Delphi installer archive (.iyz / .idx) used by
"منبه الذاكرين" (Thaker).

Format (reverse-engineered from Setup.exe, function 0x4498f8 + 0x44dcfc):
  .idx  : text lines  destination*archive*offset*compressed_size*uncompressed_size
  .iyz  : concatenated per-file blobs. Each blob is a rolling-key XOR cipher over
          a 16-byte header + a zlib stream.

Cipher (decrypt), initial key = 0x3CAE:
    for each cipher byte c:
        plain = c ^ (key >> 8)
        key   = ((key + c) * 0xE4FD + 0x9DD0) & 0xFFFF
Decrypted blob layout:
    [0:4]   magic/signature
    [4:8]   zlib payload size (== compressed_size - 16)
    [8:12]  uncompressed size
    [12:16] checksum
    [16:]   zlib stream (78 DA)
"""
import os
import struct
import sys
import zlib


def decrypt(data: bytes, key: int = 0x3CAE) -> bytes:
    out = bytearray()
    for c in data:
        out.append(c ^ (key >> 8))
        key = ((key + c) * 0xE4FD + 0x9DD0) & 0xFFFF
    return bytes(out)


def extract(idx_path: str, out_dir: str):
    base = os.path.dirname(os.path.abspath(idx_path))
    archives = {}
    results = []
    with open(idx_path, "rb") as f:
        lines = f.read().split(b"\r\n")
    for line in lines:
        if not line.strip():
            continue
        parts = line.split(b"*")
        if len(parts) != 5:
            continue
        dest_b, arc_b, off_b, csz_b, usz_b = parts
        arc = arc_b.decode()
        off, csz, usz = int(off_b), int(csz_b), int(usz_b)
        if arc not in archives:
            archives[arc] = open(os.path.join(base, arc), "rb").read()
        blob = decrypt(archives[arc][off:off + csz])
        magic, zsz, usz2, chk = struct.unpack("<IIII", blob[:16])
        content = zlib.decompress(blob[16:])
        assert len(content) == usz == usz2, f"size mismatch for {dest_b!r}"
        # Filenames are Windows-1256 (Arabic). Strip the %appfolder% prefix.
        name = dest_b.decode("cp1256", errors="replace")
        name = name.replace("%appfolder%", "").replace("\\", "/").lstrip("/")
        if name.startswith("//"):
            name = name[2:]
        path = os.path.join(out_dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as o:
            o.write(content)
        results.append((name, usz))
    return results


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "."
    out = sys.argv[2] if len(sys.argv) > 2 else "extracted"
    for idx in ("Setup.idx", "Data.idx"):
        p = os.path.join(src, idx)
        if os.path.exists(p):
            sub = "setup" if idx == "Setup.idx" else "app"
            for name, size in extract(p, os.path.join(out, sub)):
                print(f"{size:>9}  {name}")