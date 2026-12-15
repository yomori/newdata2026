#!/usr/bin/env python
"""Fetch the public SPT-3G EDF-S files used by the notebooks.

Whole files come from NASA LAMBDA, except the Planck best-fit CMB spectrum for notebook 11 (from IRSA). With no option the script downloads every file that notebooks 00-11
read; `--only NN` limits this to some notebooks. `--examples` fetches one example of every product type
described in DATA.md instead: some whole files, small row strips of four large maps (see helpers.STRIPS)
and the headers of every released FITS file.
"""
import argparse
from pathlib import Path

import helpers
from helpers import DATA_DIR, EXAMPLES, NOTEBOOKS


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="+", choices=sorted(NOTEBOOKS), metavar="NN",
                        help="notebook numbers, e.g. --only 00 07 (default: all notebooks)")
    parser.add_argument("--examples", action="store_true",
                        help="one example of every product type in DATA.md (about 93 MB) instead of the "
                             "notebook files; add --only NN to get notebook files as well")
    parser.add_argument("--list", action="store_true", help="show files and sizes without downloading")
    parser.add_argument("--outdir", type=Path, default=DATA_DIR, help=f"target directory (default: {DATA_DIR})")
    parser.add_argument("--force", action="store_true", help="download again even if a cached copy exists")
    args = parser.parse_args()

    if args.examples:
        groups = {"examples": EXAMPLES}
        groups.update({nb: NOTEBOOKS[nb] for nb in args.only or []})
    else:
        groups = {nb: NOTEBOOKS[nb] for nb in args.only or sorted(NOTEBOOKS)}

    keys = list(dict.fromkeys(key for group in groups.values() for key in group))
    done, skipped, failed = [], [], []
    for key in keys:
        users = ", ".join(name for name, group in groups.items() if key in group)
        print(f"{helpers.download_mb(key):7.3f} MB   {helpers.describe(key)}   ({users})", flush=True)
        if args.list:
            continue
        paths = helpers.local_paths(key, args.outdir)
        if not args.force and all(p.is_file() and p.stat().st_size for p in paths):
            skipped.append(key)
            print("            cached, skipped", flush=True)
            continue
        try:
            helpers.fetch_any(key, args.outdir, args.force)
            done.append(key)
        except Exception as error:  # report and carry on with the other files
            failed.append(key)
            print(f"            FAILED: {error}", flush=True)

    total = sum(helpers.download_mb(k) for k in keys)
    print(f"\n{len(keys)} items, about {total:.1f} MB to download in total, target {args.outdir}")
    if not args.list:
        print(f"downloaded {len(done)}, already cached {len(skipped)}, failed {len(failed)}")
        if failed:
            print("failed:", ", ".join(failed), "- run the same command again to retry")
            raise SystemExit(1)


if __name__ == "__main__":
    main()
