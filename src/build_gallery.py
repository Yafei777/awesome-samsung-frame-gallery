#!/usr/bin/env python3
"""
Batch downloader and 4K museum placard renderer for the 100-artwork catalog.

Usage:
  python3 src/build_gallery.py --mode print   # Fast (~1-2 min), 3400px print-grade JPGs -> 4K output
  python3 src/build_gallery.py --mode full    # Archival 4K-107K lossless TIFFs (large download)
"""

import argparse
import concurrent.futures
import json
import os
import subprocess
import tempfile
import time
from typing import Tuple

from placard import render_with_placard

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(ROOT_DIR, "data", "catalog_100.json")


def sanitize(name: str) -> str:
    return name.replace("/", "·").replace(":", "：").replace(" ", "")


def download_file(url: str, dst: str, timeout: int) -> Tuple[bool, str]:
    for attempt in range(3):
        r = subprocess.run(
            [
                "curl", "-sS", "-L", "--fail", "-C", "-",
                "--connect-timeout", "20", "--max-time", str(timeout),
                "-o", dst, url,
            ],
            capture_output=True,
            text=True,
        )
        if r.returncode == 0 and os.path.exists(dst) and os.path.getsize(dst) > 30000:
            return True, ""
        time.sleep(2)
    return False, r.stderr.strip()


def process_item(item: dict, out_root: str, mode: str) -> str:
    num = item["num"]
    hall = item["hall"]
    title_zh = item["title_zh"]
    artist_zh = item["artist_zh"]
    url = item["full_url"] if mode == "full" else item["print_url"]
    ext = ".tif" if mode == "full" else ".jpg"
    timeout = 900 if mode == "full" else 90

    fname = f"{num:03d}_{sanitize(artist_zh)}_{sanitize(title_zh)}.jpg"
    out_path = os.path.join(out_root, hall, fname)
    if os.path.exists(out_path) and os.path.getsize(out_path) > 200000:
        return f"CACHED #{num:03d} {title_zh}"

    fd, tmp_path = tempfile.mkstemp(prefix=f"cma_{num:03d}_", suffix=ext)
    os.close(fd)
    try:
        ok, err = download_file(url, tmp_path, timeout=timeout)
        if not ok:
            return f"FAIL   #{num:03d} {title_zh}: {err}"
        sw, sh, rmode = render_with_placard(tmp_path, out_path, item)
        return f"OK     #{num:03d} {title_zh} ({sw}x{sh} -> {rmode})"
    except Exception as e:
        return f"ERROR  #{num:03d} {title_zh}: {e}"
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def main():
    parser = argparse.ArgumentParser(description="Build 100 4K museum artworks for Samsung The Frame.")
    parser.add_argument("--mode", choices=["print", "full"], default="print",
                        help="'print' uses fast 3400px archival JPGs (~2MB each); 'full' downloads 4K-107K lossless TIFFs.")
    parser.add_argument("--output", default=os.path.join(ROOT_DIR, "output"), help="Output directory")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent download/render workers")
    parser.add_argument("--hall", default="", help="Optional substring filter for hall name (e.g. 书法)")
    parser.add_argument("--limit", type=int, default=0, help="Optional max number of artworks to generate")
    args = parser.parse_args()

    with open(CATALOG_PATH, encoding="utf-8") as f:
        items = json.load(f)

    if args.hall:
        items = [x for x in items if args.hall in x["hall"]]
    if args.limit > 0:
        items = items[: args.limit]

    print(f"Building {len(items)} artworks (mode={args.mode}, workers={args.workers}) -> {args.output}")
    t0 = time.time()
    ok_cnt, fail_cnt = 0, 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(process_item, it, args.output, args.mode) for it in items]
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            msg = fut.result()
            if msg.startswith(("OK", "CACHED")):
                ok_cnt += 1
            else:
                fail_cnt += 1
            print(f"[{i:03d}/{len(items):03d} | {int(time.time()-t0):3d}s] {msg}", flush=True)

    print(f"\nDone in {int(time.time()-t0)}s: {ok_cnt} succeeded, {fail_cnt} failed.")


if __name__ == "__main__":
    main()
