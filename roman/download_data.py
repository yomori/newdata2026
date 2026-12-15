#!/usr/bin/env python
"""Download the data used by the Roman notebooks, so that they can later run offline.

Usage (from this folder):
    python download_data.py               # what all notebooks use, into data/ (about 70 MB)
    python download_data.py --list        # show what would be downloaded, download nothing
    python download_data.py --only 12     # only what notebook 12 needs (choices: 00-13)
    python download_data.py --examples    # one small example of every product in DATA.md (about 350 MB)
    python download_data.py --outdir /some/where --force

The notebooks call the same functions (helpers.py), so the file names are identical
and the notebooks find the files in data/. Files that already exist are skipped.
Notebooks 09 and 10 need no downloads: GalSim's Roman PSF and filter files are installed with GalSim.
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import helpers  # noqa: E402

F158 = helpers.COSMOS_DATASETS["F158"]
F062 = helpers.COSMOS_DATASETS["F062"]

# Each item: (lines for --list: (file, size, what), function that downloads it). Sizes are approximate.
ITEMS = {
    "f158_cat": ([(f"{F158}_cat.parquet", "0.8 MB", "real COSMOS L4 catalogue, F158")],
                 lambda: helpers.cosmos_catalog_path("F158")),
    "f062_cat": ([(f"{F062}_cat.parquet", "0.6 MB", "real COSMOS L4 catalogue, F062")],
                 lambda: helpers.cosmos_catalog_path("F062")),
    "f158_image": ([(f"{F158}_coadd_cutout2400.fits", "23 MB", "2.2' cutout of the real F158 L3 mosaic (reads ~110 MB)")],
                   lambda: helpers.get_roman_l3_cutout(F158)),
    "gaia": ([("gaia_dr3_cosmos.ecsv", "10 kB", "Gaia DR3 stars in the COSMOS skycell (ESA Gaia archive)")],
             helpers.query_gaia_dr3),
    "ou_block": ([("ou2024_coadd_H158_row17_col17.fits", "29 MB", "OpenUniverse2024 simulated H158 coadd block (layer 0 only)"),
                  ("Roman_WAS_obseq_11_1_23_radec.fits", "5 MB", "simulated detector centres (to pick the truth lists)"),
                  ("Roman_WAS_index_H158_<obsid>_<sca>.txt (x2)", "8 MB", "truth lists that cover the block")],
                 helpers.fetch_ou_block),
}

# What each notebook reads.
NEEDS = {
    "00": ["f158_image", "f158_cat"],
    "01": ["f158_image", "f158_cat"],
    "02": ["f158_cat"],
    "03": ["f158_cat"],
    "04": ["f158_cat"],
    "05": ["f158_cat"],
    "06": ["f158_cat", "f062_cat"],
    "07": ["f158_image", "f158_cat"],
    "08": ["f158_cat", "gaia"],
    "09": [],
    "10": [],
    "11": ["ou_block"],
    "12": ["ou_block"],
    "13": ["ou_block"],
}

# --examples: one small example of every product described in DATA.md.
SKY = helpers.NB00_SKYCELL
EXAMPLES = [
    ("mast_query_ngc1316_1060_F158_L2.ecsv", "9 kB", "MAST query: L2 F158 images of NGC 1316 (program 1060)"),
    ("mast_products_<dataset>.ecsv", "4 kB", "MAST product list of the chosen Detector dataset"),
    ("mast_footprints_r0106001001001003001_0018.ecsv", "6 kB", "MAST: outlines of the 18 detectors of the exposure"),
    ("mast_query_ngc1316_1060_skycells_F158.ecsv", "20 kB", "MAST: skycells near NGC 1316, with outlines"),
    ("<dataset>_uncal_header.asdf", "7 kB", "L1 ramp: metadata tree only (range read of a 550 MB file)"),
    ("<dataset>_uncal_first512rows.fits", "4 MB", "L1 ramp: rows 0-511 of the first resultant"),
    (helpers.NB00_GW, "7 MB", "L1 guide-window file"),
    (helpers.NB00_FACE, "0.4 MB", "L1 FACE (attitude) file"),
    ("<dataset>_cal.asdf", "215 MB", "L2 calibrated image (whole file)"),
    ("<dataset>_wcs.asdf", "52 kB", "L2 companion: WCS file"),
    ("<dataset>_thumb.png", "47 kB", "L2 companion: thumbnail"),
    ("<dataset>_cat.parquet", "4 MB", "L4 detector source catalogue"),
    ("<dataset>_segm_labels.asdf", "0.7 MB", "L4 segmentation map: label array only (reads 0.5 MB)"),
    (f"{SKY}_coadd_cutout2400.fits", "23 MB", "L3 mosaic: central cutout (reads ~110 MB), as in notebooks 00-08"),
    (f"{SKY}_coadd_header.asdf", "0.3 MB", "L3 mosaic: metadata tree only"),
    (f"{SKY}_coadd_context.asdf", "1 MB", "L3 mosaic: context array only (reads 1 MB)"),
    (f"{SKY}_asn.json", "3 kB", "L3 association file"),
    (f"{SKY}_cat.parquet", "0.8 MB", "L4 skycell source catalogue"),
    ("mast_query_spectral_L2_examples.ecsv", "26 kB", "MAST: L2 grism/prism images (programs 1061, 1088)"),
    ("<grism>_cal_header.asdf, <grism>_thumb.png, <prism>_thumb.png", "0.2 MB", "spectroscopic L2: tree + thumbnails"),
    ("mast_query_cgi_L3_examples.ecsv, mast_products_<cgi>.ecsv", "75 kB", "MAST: Coronagraph datasets of beta Car"),
    ("<cgi>_l2b.fits", "11 MB", "Coronagraph L2b frame (FITS)"),
    ("ou2024_coadd_H158_row17_col17.fits", "29 MB", "OpenUniverse2024 coadd block, layer 0 only"),
    ("Roman_WAS_obseq_11_1_23.fits, ..._radec.fits", "6 MB", "OpenUniverse2024 pointing tables"),
    ("Roman_WAS_index_H158_<obsid>_<sca>.txt (x2)", "8 MB", "OpenUniverse2024 truth lists covering the block"),
    ("Roman_WAS_simple_model_H158_13907_2.fits.gz", "37 MB", "OpenUniverse2024 single exposure (one detector)"),
    ("pointsource_10307.parquet, ou2024_catalog_schemas.json", "2 MB", "OpenUniverse2024 input catalogues"),
]


def items_for(notebooks):
    """Item keys needed by these notebooks, each once, in a fixed order."""
    keys = []
    for nb in notebooks:
        keys += [k for k in NEEDS[nb] if k not in keys]
    return keys


def list_downloads(notebooks, examples):
    print(f"Files that would be downloaded into {helpers.DATA_DIR}:\n")
    if examples:
        print("--examples (one small example of every product in DATA.md; <dataset> = the best-centred NGC 1316 image\n"
              "found by the MAST query, at the time of writing r0106001001001003001_0018_wfi02_f158):")
        for name, size, what in EXAMPLES:
            print(f"    {name:66s} {size:>7s}  {what}")
        print("\nTotal: about 350 MB saved (about 450 MB transferred).")
        return
    for nb in notebooks:
        print(f"notebook {nb}:")
        if not NEEDS[nb]:
            print("    nothing (GalSim's Roman PSF and filter files are installed with GalSim)")
        for key in NEEDS[nb]:
            for name, size, what in ITEMS[key][0]:
                print(f"    {name:66s} {size:>7s}  {what}")
    keys = items_for(notebooks)
    saved = sum({"f158_cat": 0.8, "f062_cat": 0.6, "f158_image": 23, "gaia": 0.01, "ou_block": 42}[k] for k in keys)
    note = " (the F158 cutout is cut from a 500 MB mosaic: about 110 MB are read once)" if "f158_image" in keys else ""
    print(f"\nTotal for notebook(s) {' '.join(notebooks)}: about {saved:.0f} MB saved{note}.")


def folder_contents(folder):
    if not os.path.isdir(folder):
        return {}
    return {f: os.path.getsize(os.path.join(folder, f)) for f in os.listdir(folder)
            if os.path.isfile(os.path.join(folder, f)) and not f.endswith(".part")}


def main():
    parser = argparse.ArgumentParser(description="Download the data used by the Roman notebooks.")
    parser.add_argument("--list", action="store_true", help="only print what would be downloaded")
    parser.add_argument("--only", nargs="+", choices=sorted(NEEDS), default=None, metavar="NB",
                        help="only the data of these notebooks (00-13)")
    parser.add_argument("--examples", action="store_true",
                        help="one small example of every product described in DATA.md (about 350 MB)")
    parser.add_argument("--outdir", default=os.path.join(HERE, "data"),
                        help="where to put the files (default: data/ next to this script)")
    parser.add_argument("--force", action="store_true", help="download again even if a file exists")
    args = parser.parse_args()

    notebooks = sorted(NEEDS) if args.only is None else args.only
    helpers.DATA_DIR = os.path.abspath(args.outdir)
    helpers.FORCE = args.force
    if args.list:
        list_downloads(notebooks, args.examples)
        return 0

    before = folder_contents(helpers.DATA_DIR)
    t0 = time.time()
    failed = []
    if args.examples:
        print("\n=== one example of every product (DATA.md) ===")
        try:
            helpers.fetch_examples(full_l2_file=True)
        except Exception as err:  # noqa: BLE001 - report and finish with the summary
            print(f"ERROR while downloading the examples: {err}")
            failed.append("--examples")
    else:
        for key in items_for(notebooks):
            users = " ".join(nb for nb in notebooks if key in NEEDS[nb])
            print(f"\n=== {ITEMS[key][0][0][0]} (notebook {users}) ===")
            try:
                ITEMS[key][1]()
            except Exception as err:  # noqa: BLE001 - report and continue with the next file
                print(f"ERROR while downloading {ITEMS[key][0][0][0]}: {err}")
                failed.append(key)

    after = folder_contents(helpers.DATA_DIR)
    new = sorted(f for f in after if f not in before or after[f] != before[f])
    print(f"\n=== summary ({time.time() - t0:.0f} s) ===")
    print(f"folder: {helpers.DATA_DIR}")
    print(f"{len(after)} files, {sum(after.values()) / 1e6:.1f} MB in total; "
          f"{len(new)} new or updated in this run ({sum(after[f] for f in new) / 1e6:.1f} MB)")
    for f in sorted(after):
        print(f"    {'*' if f in new else ' '} {f:60s} {helpers.human_size(after[f]):>10s}")
    if failed:
        print(f"\nFAILED: {' '.join(failed)}. See the error messages above and run the script again "
              "(files that are already complete are skipped).")
        return 1
    print("\nDone. The notebooks will now use these files instead of downloading them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
