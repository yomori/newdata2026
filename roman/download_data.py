#!/usr/bin/env python
"""Download all data used by the Roman notebooks, so that they can later run offline.

Usage (from this folder):
    python download_data.py                 # everything, into data/
    python download_data.py --list          # show what would be downloaded, download nothing
    python download_data.py --only 01       # only what notebook 01 needs (choices: 00–09)
    python download_data.py --outdir /some/where --force

The notebooks call the same functions (helpers.py), so the file names are identical
and the notebooks find the files in data/. Files that already exist are skipped.
Notebook 03 needs no downloads: GalSim's Roman PSF and filter files are installed with GalSim.
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import helpers  # noqa: E402

# What each notebook reads (for --list). Sizes are approximate.
MANIFEST = {
    "00": [
        ("mast_query_ngc1316_1060_F158_L2.ecsv", "5 kB", "MAST query result: L2 F158 images of NGC 1316 (program 1060)"),
        ("mast_products_<dataset>.ecsv", "5 kB", "MAST product list of the chosen dataset"),
        ("<dataset>_cal.asdf", "215 MB", "REAL Roman L2 calibrated image (ASDF), one detector"),
        ("<dataset>_cat.parquet", "4 MB", "REAL Roman L4 source catalogue of that image"),
        ("ou2024_coadd_H158_row17_col17.fits", "29 MB", "OpenUniverse2024 coadd block, layer 0 only"),
        ("Roman_WAS_obseq_11_1_23_radec.fits", "5 MB", "OpenUniverse2024 detector centres of all pointings"),
        ("Roman_WAS_index_H158_<obsid>_<sca>.txt (x2)", "8 MB", "OpenUniverse2024 truth lists covering the block"),
    ],
    "01": [
        ("mast_query_cosmos_1049_skycell_149p03x31y41.ecsv", "2 kB", "MAST query result: L3 skycell mosaics in COSMOS (program 1049)"),
        ("r01049_p_v02002001001002_149p03x31y41_f062_cat.parquet", "0.6 MB", "REAL Roman L4 skycell catalogue, F062"),
        ("r01049_p_v02002001002001_149p03x31y41_f158_cat.parquet", "0.8 MB", "REAL Roman L4 skycell catalogue, F158"),
        ("r01049_p_v02002001001002_149p03x31y41_f062_coadd_cutout2400.fits", "23 MB", "cutout of the REAL L3 mosaic, F062 (reads ~110 MB)"),
        ("r01049_p_v02002001002001_149p03x31y41_f158_coadd_cutout2400.fits", "23 MB", "cutout of the REAL L3 mosaic, F158 (reads ~110 MB)"),
        ("gaia_dr3_cosmos.ecsv", "10 kB", "Gaia DR3 stars in the skycell (ESA Gaia archive)"),
        ("ps1_dr2_cosmos.ecsv", "0.5 MB", "Pan-STARRS1 DR2 objects in the skycell (MAST)"),
    ],
    "02": [
        ("ou2024_coadd_{Y106,J129,H158}_row17_col17.fits", "87 MB", "OpenUniverse2024 coadd blocks, layer 0 only"),
        ("Roman_WAS_obseq_11_1_23_radec.fits", "5 MB", "detector centres (shared with 00)"),
        ("Roman_WAS_index_<band>_<obsid>_<sca>.txt (x6)", "23 MB", "truth lists, 2 per band"),
        ("ou2024_galaxy_flux_check_H158_row17_col17.ecsv", "1 kB", "input-catalogue fluxes of 8 bright galaxies (reads ~11 MB remotely)"),
        ("ou2024_rubin_i_cutout_row17_col17.fits", "1 MB", "matching OpenUniverse2024 Rubin i-band coadd cutout"),
    ],
    "03": [],
}


# Small examples use individual products from 00–02. Keep the file choices
# here explicit so --only does not fetch a full image for a catalogue exercise.
F158 = helpers.COSMOS_DATASETS["F158"]
F062 = helpers.COSMOS_DATASETS["F062"]
MANIFEST["04"] = MANIFEST["05"] = [(f"{F158}_cat.parquet", "0.8 MB", "COSMOS F158 catalogue")]
MANIFEST["06"] = MANIFEST["04"] + [(f"{F062}_cat.parquet", "0.6 MB", "COSMOS F062 catalogue")]
MANIFEST["07"] = MANIFEST["04"] + [
    (f"{F158}_coadd_cutout2400.fits", "23 MB", "F158 cutout (reads ~110 MB)"),
]
MANIFEST["08"] = [("Roman_WAS_index_H158_13907_2.txt", "3.7 MB", "OpenUniverse2024 exposure truth")]
MANIFEST["09"] = [
    ("ou2024_coadd_H158_row17_col17.fits", "29 MB", "OpenUniverse2024 coadd block"),
    ("Roman_WAS_obseq_11_1_23_radec.fits", "5 MB", "detector centres"),
    ("Roman_WAS_index_H158_<obsid>_<sca>.txt (x2)", "8 MB", "overlapping truth tables"),
]


def fetch_example(nb):
    if nb in ("04", "05", "06", "07"):
        helpers.get_roman_file(f"{F158}_cat.parquet")
        if nb == "06":
            helpers.get_roman_file(f"{F062}_cat.parquet")
        if nb == "07":
            helpers.get_roman_l3_cutout(F158)
    elif nb == "08":
        helpers.get_ou_truth_file("H158", 13907, 2)
    elif nb == "09":
        helpers.ou_truth_for_block(helpers.get_ou_coadd_block(*helpers.NB00_COADD))


def list_downloads(notebooks):
    print(f"Files that would be downloaded into {helpers.DATA_DIR}:")
    print("(<dataset> = the best-centred image found by the MAST query, at the time of writing "
          "r0106001001001003001_0018_wfi02_f158)\n")
    for nb in notebooks:
        print(f"notebook {nb}:")
        if not MANIFEST[nb]:
            print("    nothing (GalSim's Roman PSF/filter files are installed with GalSim)")
        for name, size, what in MANIFEST[nb]:
            print(f"    {name:52s} {size:>7s}  {what}")
    totals = {"00": "about 260 MB (of which 215 MB is the real L2 image)",
              "01": "about 50 MB saved (about 220 MB transferred, because the cutouts are cut from 500 MB mosaics)",
              "02": "about 115 MB", "03": "0 MB", "04": "0.8 MB", "05": "0.8 MB",
              "06": "1.4 MB", "07": "24 MB saved (about 110 MB transferred)",
              "08": "3.7 MB", "09": "42 MB"}
    if sorted(notebooks) == sorted(MANIFEST):
        print("\nTotal for all notebooks: about 385 MB saved (shared files counted once).")
    else:
        for nb in notebooks:
            print(f"\nTotal for notebook {nb}: {totals[nb]}")


def folder_contents(folder):
    if not os.path.isdir(folder):
        return {}
    return {f: os.path.getsize(os.path.join(folder, f)) for f in os.listdir(folder)
            if os.path.isfile(os.path.join(folder, f)) and not f.endswith(".part")}


def main():
    parser = argparse.ArgumentParser(description="Download the data used by the Roman notebooks.")
    parser.add_argument("--list", action="store_true", help="only print what would be downloaded")
    parser.add_argument("--only", nargs="+", choices=sorted(MANIFEST), default=sorted(MANIFEST),
                        metavar="NB", help="only the data of these notebooks (00–09)")
    parser.add_argument("--outdir", default=os.path.join(HERE, "data"),
                        help="where to put the files (default: data/ next to this script)")
    parser.add_argument("--force", action="store_true", help="download again even if a file exists")
    args = parser.parse_args()

    helpers.DATA_DIR = os.path.abspath(args.outdir)
    helpers.FORCE = args.force
    if args.list:
        list_downloads(args.only)
        return 0

    before = folder_contents(helpers.DATA_DIR)
    t0 = time.time()
    failed = []
    for nb in args.only:
        print(f"\n=== notebook {nb} ===")
        try:
            if nb == "00":
                helpers.fetch_notebook00()
            elif nb == "01":
                helpers.fetch_notebook01()
            elif nb == "02":
                helpers.fetch_notebook02()
            elif nb != "03":
                fetch_example(nb)
            else:
                print("nothing to download (GalSim's Roman PSF/filter files are installed with GalSim)")
        except Exception as err:  # noqa: BLE001 - report and continue with the next notebook
            print(f"ERROR while downloading the data of notebook {nb}: {err}")
            failed.append(nb)

    after = folder_contents(helpers.DATA_DIR)
    new = sorted(f for f in after if f not in before or after[f] != before[f])
    print(f"\n=== summary ({time.time() - t0:.0f} s) ===")
    print(f"folder: {helpers.DATA_DIR}")
    print(f"{len(after)} files, {sum(after.values()) / 1e6:.1f} MB in total; "
          f"{len(new)} new or updated in this run ({sum(after[f] for f in new) / 1e6:.1f} MB)")
    for f in sorted(after):
        print(f"    {'*' if f in new else ' '} {f:60s} {helpers.human_size(after[f]):>10s}")
    if failed:
        print(f"\nFAILED for notebook(s) {' '.join(failed)}: see the error messages above and run the script again "
              "(files that are already complete are skipped).")
        return 1
    print("\nDone. The notebooks will now use these files instead of downloading them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
