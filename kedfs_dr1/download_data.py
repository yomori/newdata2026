#!/usr/bin/env python
"""Download the inputs of the KEDFS DR1 notebooks into data/.

KEDFS DR1 images and catalogues were not in the ESO archive on 14 December 2026.
The default run fetches what the notebooks use: the paper (its tables) for 00-05, and the
list of public raw frames plus one raw frame read in pieces for 00 (about 10 MB).
--examples fetches one small example of every product described in DATA.md, adding a VHS DR5
catalogue cone and image cutout for practice. Once ESO publishes DR1, --dr1 cone or
--dr1 full fetches the KEDFS catalogue.
"""
import argparse
from pathlib import Path
import sys

import requests

import helpers

NOTEBOOKS = ["00", "01", "02", "03", "04", "05"]
# (files written, approximate size, notebooks that read them, part of --examples,
#  description, fetch function)
JOBS = [
    ([helpers.PAPER_FILE], "0.46 MB", NOTEBOOKS, True,
     "paper HTML with the published tables (arXiv)", helpers.fetch_paper),
    ([helpers.RAW_LIST_FILE], "2.3 MB", ["00"], True,
     "list of the 12,425 public raw frames (ESO tap_obs, dbo.raw)", helpers.fetch_raw_list),
    ([helpers.RAW_FILE, helpers.RAW_HEADERS_FILE], "7.3 MB", ["00"], True,
     "one raw frame: all headers + one detector (byte ranges)", helpers.fetch_raw_example),
    ([helpers.VHS_CONE_FILE], "0.17 MB", [], True,
     "VHS DR5 catalogue cone around NGC 1494 (ESO tap_cat)", helpers.fetch_vhs_cone),
    ([helpers.VHS_CUTOUT_FILE], "1.2 MB", [], True,
     "VHS DR5 Ks image cutout around NGC 1494 (ESO SODA)", helpers.fetch_vhs_cutout),
]
DR1 = {
    "cone": ("KEDFS_DR1_Ks_cone.xml", "~0.5 MB", helpers.fetch_dr1_cone),
    "full": (helpers.CATALOG.name, "1.28 GB", helpers.fetch_dr1_catalog),
}


def size(path):
    return f"{path.stat().st_size / 1e6:.2f} MB"


def selected(args):
    """Jobs to run: those of --only and/or --examples, otherwise everything a notebook reads."""
    if not args.only and not args.examples:
        return [job for job in JOBS if job[2]]
    return [job for job in JOBS
            if (args.only and set(args.only) & set(job[2])) or (args.examples and job[3])]


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", action="store_true", help="list files and sizes, download nothing")
    parser.add_argument("--only", nargs="+", choices=NOTEBOOKS, metavar="NN",
                        help="fetch only what these notebooks need (00 01 02 03 04 05)")
    parser.add_argument("--examples", action="store_true",
                        help="fetch one small example of every product described in DATA.md "
                             "(paper, raw frames, VHS practice data; about 11 MB)")
    parser.add_argument("--outdir", type=Path, default=helpers.DATA_DIR,
                        help=f"where to save (default {helpers.DATA_DIR})")
    parser.add_argument("--force", action="store_true", help="download again even if a file exists")
    parser.add_argument("--dr1", choices=sorted(DR1),
                        help="also fetch the KEDFS DR1 catalogue once ESO has released it: "
                             "a small cone (cone) or the whole 1.28 GB file (full)")
    args = parser.parse_args()

    jobs = selected(args)
    if args.list:
        for files, approx, notebooks, _, text, _ in jobs:
            users = f"used by {' '.join(notebooks)}" if notebooks else "example only (--examples)"
            print(f"{approx:>8}  {', '.join(files)}\n          {text}; {users}")
        if args.dr1:
            name, approx, _ = DR1[args.dr1]
            print(f"{approx:>8}  {name}\n          KEDFS DR1 catalogue (only after the ESO release)")
        print(f"Files go to {args.outdir}")
        return

    done, skipped, failed = [], [], []
    for files, approx, _, _, text, fetch in jobs:
        paths = [args.outdir / name for name in files]
        if not args.force and all(p.is_file() and p.stat().st_size for p in paths):
            print(f"exists   {', '.join(files)}")
            skipped += paths
            continue
        print(f"fetching {', '.join(files)} ({approx}): {text}")
        try:
            fetch(args.outdir, args.force)
        except (requests.RequestException, OSError, ValueError) as err:
            print(f"  FAILED: {err}")
            failed += files
            continue
        for path in paths:
            print(f"  saved  {path} ({size(path)})")
        done += paths

    if args.dr1:
        name, approx, fetch = DR1[args.dr1]
        print(f"fetching {name} ({approx}): KEDFS DR1 catalogue")
        try:
            path = fetch(args.outdir, args.force)
            print(f"  saved  {path} ({size(path)})")
            done.append(path)
        except FileNotFoundError as err:
            print(f"  not available: {err}")
        except (requests.RequestException, OSError, ValueError) as err:
            print(f"  FAILED: {err}")
            failed.append(name)

    total = sum(p.stat().st_size for p in done + skipped) / 1e6
    print(f"\nSummary: {len(done)} downloaded, {len(skipped)} already present, "
          f"{len(failed)} failed; {total:.1f} MB in {args.outdir}")
    catalog = args.outdir / helpers.CATALOG.name
    print(f"Merged DR1 catalogue {catalog}: "
          + ("present, notebooks 01, 02 and 05 will read it" if catalog.is_file() else
             "absent, notebooks use the published statistics"))
    if failed:
        print("Run the command again to retry the failed files.")
        sys.exit(1)


if __name__ == "__main__":
    main()
