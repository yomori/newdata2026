#!/usr/bin/env python
"""Download the data used by the Rubin DP2 notebooks, so they can later run offline.

Rubin DP2 is NOT public: you need either a NERSC account in the unix group
"lsst" (--source nersc, the default) or a Rubin Science Platform account and
access token (--source rsp; set RSP_TOKEN or create ~/.rsp-token first).
The --source rsp route was written from the DP2 documentation and is untested.

Usage (from this folder):
    python download_data.py                      # everything the notebooks 00-14 read, from NERSC, into data/
    python download_data.py --list               # show what would be downloaded, download nothing
    python download_data.py --only 02 11         # only the files for notebooks 02 and 11
    python download_data.py --examples           # one small example of every DP2 product described in DATA.md
    python download_data.py --source rsp         # use the RSP (TAP + SODA cutouts) instead of NERSC (untested)
    python download_data.py --outdir /some/folder
    python download_data.py --force              # delete the files of the chosen notebooks and download again

The script calls the same functions (helpers.py) with the same arguments as the
notebooks, so the file names are identical. Files that already exist are
skipped. Products that cannot be reached from the chosen route (e.g. TAP-only
tables at NERSC, or images that only the full DP2 release has) are reported as
"skipped" and listed in the final summary. DP2 files are proprietary: keep
--outdir out of public places.
"""

import argparse
import fnmatch
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers  # noqa: E402

COSMOS = helpers.COSMOS_CENTER
EDFS_A = helpers.EDFS_A
EDFS = helpers.EDFS_CENTER

SKIPPED = []      # products that cannot be reached from the chosen route (e.g. TAP-only tables at NERSC)


def step(what, function, *args, **kwargs):
    """Fetch one product; if it is not available from this route, note it and carry on."""
    try:
        return function(*args, **kwargs)
    except helpers.NotAvailable as err:
        print(f"  skipped {what}: {err}")
        SKIPPED.append(what)
        return None


# ---------------------------------------------------------------------------
# What each notebook reads. Each recipe repeats the notebook's calls (same
# arguments, so the same file names and columns).
# ---------------------------------------------------------------------------

def top_cluster():
    """The most significant SPT cluster with a spectroscopic redshift (notebooks 01 and 08)."""
    clusters = helpers.spt_clusters()
    return clusters[clusters["specz"] == 1].sort_values("xi", ascending=False).iloc[0]


def notebook_00():
    objects = helpers.cosmos_objects()
    helpers.cosmos_cutout(objects, "r")
    helpers.object_lightcurves(*COSMOS, 20, "cosmos_20arcsec_forced.parquet")


def notebook_01():
    helpers.cluster_images(top_cluster(), ["g", "r", "i"], size_arcsec=100)


def notebook_02():           # also 03, 04 (and 07 with Gaia)
    helpers.cosmos_objects_12arcmin()


def notebook_05():
    helpers.visit_detectors_near(*COSMOS, 0.15, "cosmos_visit_detector.parquet")


def notebook_06():
    helpers.cosmos_cutout(helpers.cosmos_objects(), "r")


def notebook_07():
    helpers.cosmos_objects_12arcmin()
    helpers.gaia_cone(*COSMOS, 0.2, "gaia_dr3_cosmos_12arcmin.ecsv", max_g=21)


def notebook_08():
    helpers.cluster_objects(top_cluster())


def notebook_09():
    helpers.cosmos_photoz_18arcmin()
    helpers.desi_dr1_cone(*COSMOS, 0.3, "desi_dr1_cosmos_18arcmin.parquet")


def notebook_10():
    helpers.cosmos_objects()
    helpers.photoz_cone(*COSMOS, 120, "cosmos_2arcmin_photoz.parquet")


RR_LYRAE_ID = 4831087928753242112    # the Gaia DR3 RR Lyrae star of notebook 11


def notebook_11():
    rrlyrae = helpers.gaia_rrlyrae_cone(*EDFS, 2.0, "gaia_dr3_rrlyrae_edfs.ecsv").to_pandas()
    star = rrlyrae[rrlyrae["source_id"] == RR_LYRAE_ID].iloc[0]
    helpers.object_lightcurves(star["ra"], star["dec"], 1.5, f"edfs_rrlyrae_{star['source_id']}_forced.parquet")


def notebook_12():           # also 14
    helpers.dia_sources(*EDFS_A, 1440, 10, "edfs_24arcmin_diasource_n10.parquet")
    helpers.dia_lightcurves(*EDFS_A, 1440, 10, "edfs_24arcmin_dia_forced_n10.parquet")


def notebook_13():
    helpers.object_lightcurves(*COSMOS, 20, "cosmos_20arcsec_forced.parquet")


def examples():
    """One small example of every DP2 product described in DATA.md (the 'Example file' column there)."""
    ra, dec = COSMOS
    step("column descriptions (schema)", helpers.schema_columns)
    step("Visit table", helpers.visit_table, "dp2_visit_table.parquet")
    step("HATS sky map of Object", helpers.hats_skymap, "object_collection", 6, "dp2_object_skymap_order6.fits")
    objects = helpers.cosmos_objects()
    tract, patch = helpers.cosmos_tract_patch(objects)
    step("deep coadd (complete file)", helpers.deep_coadd_file, tract, patch, "r",
         f"cosmos_deep_coadd_r_{tract}_{patch}.fits", ra=ra, dec=dec)
    ccds = helpers.visit_detectors_near(ra, dec, 0.15, "cosmos_visit_detector.parquet")
    visit, detector = helpers.pick_ccd(ccds, ra, dec, band="r")
    step("Source (one CCD image)", helpers.source_ccd, visit, detector, "r", f"cosmos_source_{visit}_{detector}.parquet")
    helpers.object_lightcurves(ra, dec, 20, "cosmos_20arcsec_forced.parquet")
    dia_columns = ["diaObjectId", "ra", "dec", "nDiaSources", "g_psfFluxMean", "g_psfFluxSigma",
                   "r_psfFluxMean", "r_psfFluxSigma", "r_psfFluxErrMean", "r_psfFluxNdata", "i_psfFluxMean",
                   "i_psfFluxSigma"]
    helpers.dia_object_cone(ra, dec, 120, dia_columns, "cosmos_2arcmin_diaobject.parquet")
    helpers.dia_sources(ra, dec, 120, 5, "cosmos_2arcmin_diasource_n5.parquet")
    helpers.dia_lightcurves(ra, dec, 120, 5, "cosmos_2arcmin_dia_forced_n5.parquet")
    ss_objects = step("SSObject sample", helpers.ss_object_sample, "dp2_ssobject_sample.parquet")
    if ss_objects is not None:
        target = int(ss_objects.loc[ss_objects["nObs"].idxmax(), "ssObjectId"])
        step("SSSource of one asteroid", helpers.ss_sources_of, target, "dp2_sssource_most_observed.parquet")
    step("mpc_orbits (TAP only)", helpers.rsp_table_sample, "mpc_orbits", "dp2_mpc_orbits_top100.parquet")
    step("ShearObject", helpers.shear_cone, ra, dec, 120, tract, "cosmos_2arcmin_shear.parquet")
    step("IsolatedStarStellarMotions", helpers.stellar_motions_cone, ra, dec, 600, tract,
         "cosmos_10arcmin_stellar_motions.parquet")
    step("photo-z (HATS only)", helpers.photoz_cone, ra, dec, 120, "cosmos_2arcmin_photoz.parquet")
    step("visit_summary", helpers.visit_summary_table, visit, "r", f"cosmos_visit_summary_{visit}.fits")
    step("deep_coadd_input_summary", helpers.deep_coadd_inputs, tract, patch,
         f"cosmos_deep_coadd_inputs_{tract}_{patch}.parquet")
    step("CoaddPatches (TAP only)", helpers.rsp_table_sample, "CoaddPatches", "dp2_coaddpatches_top100.parquet")
    for band in ["g", "r", "i"]:
        helpers.cosmos_cutout(objects, band)
    step("visit image cutout (full DP2)", helpers.rsp_image_cutout, "lsst.visit_image", ra, dec, "r", 30,
         "cosmos_visit_image_r_30as.fits", calib_level=2)
    step("survey property map: depth", helpers.property_map_region,
         "deepCoadd_psf_maglim_consolidated_map_weighted_mean", "r", ra, dec, "cosmos_psf_maglim_r.parquet")
    step("survey property map: exposure time", helpers.property_map_region,
         "deepCoadd_exposure_time_consolidated_map_sum", "r", ra, dec, "cosmos_exposure_time_r.parquet")
    step("deblender model", helpers.scarlet_blend_sample, tract, patch, f"cosmos_scarlet_blend_{tract}_{patch}.zip",
         ra, dec)
    step("standard passbands", helpers.standard_passbands, "dp2_standard_passbands.parquet")


RECIPES = {"00": notebook_00, "01": notebook_01, "02": notebook_02, "03": notebook_02, "04": notebook_02,
           "05": notebook_05, "06": notebook_06, "07": notebook_07, "08": notebook_08, "09": notebook_09,
           "10": notebook_10, "11": notebook_11, "12": notebook_12, "13": notebook_13, "14": notebook_12,
           "examples": examples}
NOTEBOOKS = sorted(key for key in RECIPES if key != "examples")

# Files each notebook reads, with approximate sizes in MB (for --list and --force). "D" = DP2 (proprietary), "P" = public.
OBJECT_12 = ("cosmos_12arcmin_object.parquet", 11.2, "D", "Object table within 12' of the COSMOS centre (ugrizy)")
OBJECT_2 = ("cosmos_2arcmin_object.parquet", 0.5, "D", "Object table within 2' of the COSMOS centre")
CUTOUT_R = ("cosmos_deep_coadd_r_60as.fits", 1.1, "D", "60\" r-band deep coadd cutout (image, mask, variance, PSF)")
FORCED_20 = ("cosmos_20arcsec_forced.parquet", 0.9, "D", "ForcedSource light curves of the Objects within 20\"")
SPT = ("spt3g_edfs_cluster_catalog_A25.fits", 0.06, "P", "SPT-3G EDFS cluster catalogue (NASA LAMBDA)")
CLUSTER = ("spt_j0411m4819_6arcmin_object.parquet", 1.0, "D", "Object table within 6' of SPT-CL J0411-4819")
DIA = [("edfs_24arcmin_diasource_n10.parquet", 3.5, "D", "DiaSources of EDFS DiaObjects with >= 10 detections"),
       ("edfs_24arcmin_dia_forced_n10.parquet", 5.4, "D", "their forced difference-image light curves")]
MANIFEST = {
    "00": [OBJECT_2, CUTOUT_R, FORCED_20],
    "01": [SPT, CLUSTER, ("spt_j0411m4819_deep_coadd_<band>_100as.fits", 8.9, "D", "100\" g r i cutouts of the cluster")],
    "02": [OBJECT_12],
    "03": [OBJECT_12],
    "04": [OBJECT_12],
    "05": [("cosmos_visit_detector.parquet", 0.07, "D", "VisitDetector rows (CCD images) within 0.15 deg of COSMOS")],
    "06": [OBJECT_2, CUTOUT_R],
    "07": [OBJECT_12, ("gaia_dr3_cosmos_12arcmin.ecsv", 0.1, "P", "Gaia DR3 sources (G < 21) in the same cone")],
    "08": [SPT, CLUSTER],
    "09": [("cosmos_18arcmin_photoz.parquet", 39.8, "D", "photo-z table (6 methods) within 18' of COSMOS"),
           ("cosmos_18arcmin_object_pz.parquet", 5.6, "D", "Object columns for the photo-z comparison"),
           ("desi_dr1_cosmos_18arcmin.parquet", 0.14, "P", "DESI DR1 redshifts in the cone (reads ~50 MB of public files)")],
    "10": [OBJECT_2, ("cosmos_2arcmin_photoz.parquet", 0.5, "D", "photo-z table within 2' (6 methods)")],
    "11": [("gaia_dr3_rrlyrae_edfs.ecsv", 0.003, "P", "Gaia DR3 RR Lyrae within 2 deg of EDFS"),
           (f"edfs_rrlyrae_{RR_LYRAE_ID}_forced.parquet", 0.02, "D", "DP2 light curve of one RR Lyrae star")],
    "12": DIA,
    "13": [FORCED_20],
    "14": DIA,
    "examples": [
        ("dp2_schema_columns.csv", 0.25, "P", "official column descriptions of all DP2 tables (lsst/sdm_schemas)"),
        ("dp2_visit_table.parquet", 3.8, "D", "Visit table, all visits"),
        ("dp2_object_skymap_order6.fits", 0.1, "D", "HATS sky map: Objects per HEALPix pixel"),
        OBJECT_2,
        ("cosmos_deep_coadd_r_<tract>_<patch>.fits", 36.2, "D", "one complete deep_coadd file (all 14 HDUs)"),
        ("cosmos_visit_detector.parquet", 0.07, "D", "VisitDetector rows (CCD images) within 0.15 deg"),
        ("cosmos_source_<visit>_<detector>.parquet", 2.9, "D", "Source table, one CCD image"),
        FORCED_20,
        ("cosmos_2arcmin_diaobject.parquet", 0.02, "D", "DiaObject table within 2'"),
        ("cosmos_2arcmin_diasource_n5.parquet", 0.2, "D", "DiaSources of DiaObjects with >= 5 detections"),
        ("cosmos_2arcmin_dia_forced_n5.parquet", 0.8, "D", "ForcedSourceOnDiaObject of the same DiaObjects"),
        ("dp2_ssobject_sample.parquet", 1.4, "D", "every 50th SSObject row + the most observed asteroid"),
        ("dp2_sssource_most_observed.parquet", 0.3, "D", "SSSource rows of the most observed asteroid"),
        ("dp2_mpc_orbits_top100.parquet", 0.05, "D", "mpc_orbits, 100 rows (TAP only: --source rsp)"),
        ("cosmos_2arcmin_shear.parquet", 0.9, "D", "ShearObject within 2'"),
        ("cosmos_10arcmin_stellar_motions.parquet", 0.2, "D", "IsolatedStarStellarMotions within 10'"),
        ("cosmos_2arcmin_photoz.parquet", 0.5, "D", "photo-z table within 2' (6 methods)"),
        ("cosmos_visit_summary_<visit>.fits", 0.2, "D", "visit_summary: per-CCD table of one visit"),
        ("cosmos_deep_coadd_inputs_<tract>_<patch>.parquet", 0.03, "D", "deep_coadd_input_summary of one patch"),
        ("dp2_coaddpatches_top100.parquet", 0.05, "D", "CoaddPatches, 100 rows (TAP only: --source rsp)"),
        ("cosmos_deep_coadd_<band>_60as.fits", 3.3, "D", "60\" deep coadd cutouts in g r i (image, mask, variance, PSF)"),
        ("cosmos_visit_image_r_30as.fits", 0.2, "D", "visit image cutout (full DP2, --source rsp only)"),
        ("cosmos_psf_maglim_r.parquet", 0.3, "D", "survey property map: r-band depth near COSMOS"),
        ("cosmos_exposure_time_r.parquet", 0.3, "D", "survey property map: r-band exposure time near COSMOS"),
        ("cosmos_scarlet_blend_<tract>_<patch>.zip", 0.1, "D", "one deblender (scarlet) blend, original zip layout"),
        ("dp2_standard_passbands.parquet", 0.1, "D", "the six standard passbands"),
    ],
}


def label(key):
    return "--examples (one small example of every DP2 product in DATA.md)" if key == "examples" else f"notebook {key}"


def print_list(keys):
    seen = {}
    for key in keys:
        print(f"{label(key)}:")
        for name, size_mb, kind, what in MANIFEST[key]:
            seen[name] = size_mb
            kind_label = "DP2   " if kind == "D" else "public"
            print(f"  {size_mb:7.2f} MB  {kind_label}  {name:50s} {what}")
    print(f"approximately {sum(seen.values()):.0f} MB in total (shared files counted once)")
    print("DP2 files are proprietary (Rubin data-rights holders only); never put them in a public place.")


def files_of(keys, outdir):
    """Existing files in outdir that belong to the given notebooks (used by --force)."""
    found = set()
    for key in keys:
        for name, _, _, _ in MANIFEST[key]:
            pattern = name
            for placeholder in ["<band>", "<tract>", "<patch>", "<visit>", "<detector>"]:
                pattern = pattern.replace(placeholder, "*")
            found.update(p for p in outdir.iterdir() if fnmatch.fnmatch(p.name, pattern))
    return sorted(found)


def main():
    parser = argparse.ArgumentParser(description="Download the data used by the Rubin DP2 notebooks.")
    parser.add_argument("--list", action="store_true", help="only print what would be downloaded")
    parser.add_argument("--only", nargs="+", choices=NOTEBOOKS, metavar="NN",
                        help="only these notebooks, e.g. --only 02 11")
    parser.add_argument("--examples", action="store_true",
                        help="one small example of every DP2 product described in DATA.md (~50 MB)")
    parser.add_argument("--source", choices=["nersc", "rsp"], default="nersc",
                        help="nersc: DESC copy at NERSC (unix group lsst); rsp: Rubin Science Platform "
                             "(TAP + SODA, needs RSP_TOKEN; untested)")
    parser.add_argument("--outdir", default=str(helpers.DATA_DIR),
                        help=f"where to put the files (default: {helpers.DATA_DIR})")
    parser.add_argument("--force", action="store_true",
                        help="delete existing files of the chosen notebooks and download again")
    args = parser.parse_args()

    keys = list(args.only or [])
    if args.examples:
        keys.append("examples")
    if not keys:
        keys = list(NOTEBOOKS)
    if args.list:
        print_list(keys)
        return

    helpers.configure(args.source)
    helpers.set_data_dir(args.outdir)
    outdir = helpers.DATA_DIR
    outdir.mkdir(parents=True, exist_ok=True)
    print(f"downloading into {outdir}")

    if args.force:
        for path in files_of(keys, outdir):
            print(f"removing {path.name}")
            path.unlink()

    before = {p.name for p in outdir.iterdir()}
    failed = []
    done = set()
    for key in keys:
        if RECIPES[key] in done:            # notebooks that read the same files (02/03/04, 12/14)
            continue
        done.add(RECIPES[key])
        print(f"\n=== {label(key)} ===")
        start = time.time()
        try:
            RECIPES[key]()
            print(f"{label(key)}: done in {time.time() - start:.0f} s")
        except Exception as err:  # keep going with the other notebooks
            print(f"{label(key)}: FAILED: {type(err).__name__}: {err}")
            failed.append(key)

    files = sorted(p for p in outdir.iterdir() if not (p.name.endswith(".part") or p.name.startswith("tmp_")))
    new = [p for p in files if p.name not in before]
    total_mb = sum(p.stat().st_size for p in files) / 1e6
    new_mb = sum(p.stat().st_size for p in new) / 1e6
    print(f"\nsummary: {len(new)} new files ({new_mb:.1f} MB); {len(files)} files ({total_mb:.1f} MB) now in {outdir}")
    if SKIPPED:
        print(f"not available from --source {args.source} (see DATA.md, 'Access routes'): {', '.join(SKIPPED)}")
    if failed:
        print(f"these did not finish: {', '.join(failed)}. Run the script again later; files already downloaded are kept.")
        sys.exit(1)


if __name__ == "__main__":
    main()
