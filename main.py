#!/usr/bin/env python3
"""Entrypoint news-image-20261128 V2.

Menyalin entry.png (gambar final yang dirender compose-v2.py di sesi build)
ke folder keluaran penilai ($MAKEFUN_OUTPUT_DIR, default "output").
Pustaka standar saja; tanpa jaringan, tanpa font sistem, tanpa pemeriksaan hash.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    source = os.path.join(HERE, "entry.png")
    if not os.path.isfile(source):
        print("error: entry.png tidak ditemukan di sebelah main.py", file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    shutil.copyfile(source, dest)
    # Keluaran harus bisa dibaca semua user apa pun umask penilai.
    os.chmod(dest, 0o644)
    try:
        os.chmod(out_dir, 0o755)
    except OSError:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
