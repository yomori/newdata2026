#!/usr/bin/env python
"""Fetch the public SPT-3G EDF-S files needed by some or all notebooks."""
import argparse
from pathlib import Path

from helpers import DATA_DIR, NOTEBOOKS, PRODUCTS, fetch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", choices=sorted(NOTEBOOKS), default=sorted(NOTEBOOKS))
    parser.add_argument("--list", action="store_true", help="show files and sizes without downloading")
    parser.add_argument("--outdir", type=Path, default=DATA_DIR)
    parser.add_argument("--force", action="store_true", help="refresh cached files")
    args = parser.parse_args()
    keys = dict.fromkeys(key for nb in args.only for key in NOTEBOOKS[nb])
    for key in keys:
        name, size = PRODUCTS[key]
        numbers = ", ".join(nb for nb in args.only if key in NOTEBOOKS[nb])
        print(f"{size:7.3f} MB   {name}   ({numbers})", flush=True)
        if not args.list:
            fetch(key, args.outdir, args.force)
    print(f"{len(keys)} distinct files, about {sum(PRODUCTS[k][1] for k in keys):.2f} MB in {args.outdir}")


if __name__ == "__main__":
    main()
