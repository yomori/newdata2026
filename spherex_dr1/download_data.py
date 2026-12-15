#!/usr/bin/env python
"""Download all data used by the SPHEREx DR1 notebooks, so they can run offline.

Usage (from this directory):
    python download_data.py              # everything for notebooks 00–09 into ./data
    python download_data.py --list       # show what would be downloaded, download nothing
    python download_data.py --only 01    # only the files notebook 01 needs
    python download_data.py --only 00    # one small example of every DR1 product described in DATA.md
    python download_data.py --outdir /some/where/data --force

The notebooks call the same functions (in helpers.py), so the file names are identical
and a notebook finds the files this script made. Existing files are skipped unless
--force is given. CIGALE's own model database (notebook 02) is not data and is not
handled here: install CIGALE with ../install_cigale.sh.
"""

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import helpers  # noqa: E402


def folder_size(path):
    """Number of files and total size (MB) below a folder."""
    files = [p for p in Path(path).rglob("*") if p.is_file()]
    return len(files), sum(p.stat().st_size for p in files) / 1e6


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", action="store_true", help="print what would be downloaded and exit")
    parser.add_argument("--only", nargs="+", choices=sorted(helpers.FETCHERS), default=sorted(helpers.FETCHERS),
                        metavar="NB", help="notebook numbers to download data for (00–09); default: all")
    parser.add_argument("--outdir", default=str(HERE / "data"), help="output folder (default: data/ next to this script)")
    parser.add_argument("--force", action="store_true", help="download again even if files exist")
    args = parser.parse_args()
    outdir = Path(args.outdir)

    if args.list:
        sizes = {}
        for nb in args.only:
            print(f"notebook {nb}:")
            for name, what, mb in helpers.MANIFEST[nb]:
                print(f"  {name:48s} {mb:6.1f} MB  {what}")
                sizes[name] = mb
        print(f"approximate size on disk: {sum(sizes.values()):.0f} MB (files shared between notebooks counted once)")
        print(f"output folder: {outdir}")
        return

    helpers.FORCE = args.force
    outdir.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    for nb in args.only:
        print(f"=== notebook {nb} ===", flush=True)
        t0 = time.time()
        try:
            helpers.FETCHERS[nb](outdir)
        except Exception as err:
            print(f"ERROR while downloading the data of notebook {nb}: {err}")
            print("Run the script again later: files that are already complete are kept and skipped.")
            sys.exit(1)
        print(f"    done in {time.time() - t0:.0f} s", flush=True)
    n, mb = folder_size(outdir)
    print(f"Finished in {time.time() - t_start:.0f} s. {outdir} now holds {n} files, {mb:.0f} MB.")


if __name__ == "__main__":
    main()
