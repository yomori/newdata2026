#!/usr/bin/env python
"""Cache published KEDFS catalogue counts. All five notebooks share one file."""
import argparse
from pathlib import Path

from helpers import CATALOG, DATA_DIR, PAPER_FILE, fetch_paper


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", choices=["00", "01", "02", "03", "04"],
                        help="choose exercises (all use the same published tables)")
    parser.add_argument("--list", action="store_true", help="list files without fetching")
    parser.add_argument("--outdir", type=Path, default=DATA_DIR)
    parser.add_argument("--force", action="store_true", help="refresh the published tables")
    args = parser.parse_args()
    print(f"0.46 MB   {args.outdir / PAPER_FILE}   (00–04)")
    if not args.list:
        fetch_paper(args.outdir, args.force)
    print(f"Optional local source catalogue for 00–02, no download: {CATALOG}")
    print("Using local FITS catalogue." if CATALOG.is_file() else "Using published counts.")


if __name__ == "__main__":
    main()
