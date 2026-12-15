#!/usr/bin/env python
"""Download all the data used by the Rubin DP2 notebooks, so they can later run offline.

Rubin DP2 is NOT public: you need either a NERSC account in the unix group
"lsst" (--source nersc, the default) or a Rubin Science Platform account and
access token (--source rsp; set RSP_TOKEN or create ~/.rsp-token first).
The --source rsp route was written from the DP2 documentation and is untested.

Usage (from this folder):
    python download_data.py                      # everything, from NERSC, into data/
    python download_data.py --list               # show what would be downloaded, download nothing
    python download_data.py --only 00            # one small example of every DP2 product (see DATA.md)
    python download_data.py --only 00 03         # only the files for notebooks 00 and 03
    python download_data.py --source rsp         # use the RSP (TAP + SODA cutouts) instead of NERSC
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

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers  # noqa: E402

COSMOS = (150.119, 2.206)
EDFS_A = (59.2, -49.2)
EDFS = (61.2, -48.5)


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
# What each notebook needs. Each step mirrors a cell of the notebook (same
# arguments, so the same file names and columns).
# ---------------------------------------------------------------------------

def notebook_00():
    """One small example of every DP2 product (the same calls, in the same order, as notebook 00)."""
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


def notebook_01():
    ra, dec = COSMOS
    radius_arcmin = 12
    columns = ["objectId", "coord_ra", "coord_dec", "refBand", "refExtendedness", "refSizeExtendedness",
               "ebv", "detect_isIsolated", "r_epoch"]
    for band in helpers.BANDS:
        columns += [f"{band}_{name}" for name in ["psfFlux", "psfFluxErr", "cModelFlux", "cModelFluxErr",
                                                  "extendedness", "psfFlux_flag", "pixelFlags_saturatedCenter",
                                                  "pixelFlags_edge"]]
    helpers.object_cone(ra, dec, radius_arcmin * 60, columns, "cosmos_12arcmin_object.parquet")
    helpers.gaia_cone(ra, dec, radius_arcmin / 60, "gaia_dr3_cosmos_12arcmin.ecsv", max_g=21)


def notebook_02():
    ra, dec = COSMOS
    radius_arcmin = 18
    helpers.photoz_cone(ra, dec, radius_arcmin * 60, "cosmos_18arcmin_photoz.parquet")
    columns = ["objectId", "coord_ra", "coord_dec", "refExtendedness", "i_gaap1p0Flux", "i_gaap1p0FluxErr",
               "i_cModelFlux", "i_psfFlux_flag", "i_pixelFlags_saturatedCenter"]
    helpers.object_cone(ra, dec, radius_arcmin * 60, columns, "cosmos_18arcmin_object_pz.parquet")
    helpers.desi_dr1_cone(ra, dec, radius_arcmin / 60, "desi_dr1_cosmos_18arcmin.parquet")


def notebook_03():
    ra, dec = EDFS_A
    radius_arcsec, min_dia = 0.4 * 3600, 10
    columns = ["diaObjectId", "ra", "dec", "nDiaSources"]
    for band in ["g", "r", "i", "z"]:
        columns += [f"{band}_psfFluxMean", f"{band}_psfFluxSigma", f"{band}_psfFluxErrMean",
                    f"{band}_psfFluxMin", f"{band}_psfFluxMax", f"{band}_psfFluxNdata"]
    helpers.dia_object_cone(ra, dec, radius_arcsec, columns, "edfs_24arcmin_diaobject.parquet")
    sources = helpers.dia_sources(ra, dec, radius_arcsec, min_dia, "edfs_24arcmin_diasource_n10.parquet")
    helpers.dia_lightcurves(ra, dec, radius_arcsec, min_dia, "edfs_24arcmin_dia_forced_n10.parquet")

    # transient candidates: the same selection as notebook 03, section 3
    sources["night"] = np.floor(sources["midpointMjdTai"] - 0.5)
    stats = sources.groupby("diaObjectId").agg(
        frac_positive=("psfFlux", lambda f: np.mean(f > 0)), n_nights=("night", "nunique"),
        span_days=("midpointMjdTai", lambda t: t.max() - t.min()), max_snr=("snr", "max"),
        median_reliability=("reliability", "median"), ra=("ra", "median"), dec=("dec", "median"))
    transients = stats[(stats["frac_positive"] >= 0.9) & (stats["n_nights"] >= 5) & (stats["span_days"] > 15)
                       & (stats["span_days"] < 200) & (stats["median_reliability"] > 0.3)]
    chosen = transients.sort_values("max_snr", ascending=False).head(4)
    object_columns = ["objectId", "coord_ra", "coord_dec", "tract", "patch", "refExtendedness", "i_cModelFlux"]
    objects = helpers.object_cone(ra, dec, radius_arcsec, object_columns, "edfs_24arcmin_object.parquet")
    index, _, _ = helpers.match_radec(chosen["ra"], chosen["dec"], objects["coord_ra"], objects["coord_dec"], 3.0)
    for k, (dia_id, row) in enumerate(chosen.iterrows()):
        host = objects.iloc[index[k]]
        helpers.coadd_cutout(row["ra"], row["dec"], "i", 20, host["tract"], host["patch"],
                             f"edfs_transient_{dia_id}_i_20as.fits")

    # RR Lyrae light curves (section 4)
    rrlyrae = helpers.gaia_rrlyrae_cone(EDFS[0], EDFS[1], 2.0, "gaia_dr3_rrlyrae_edfs.ecsv").to_pandas()
    for _, star in rrlyrae[rrlyrae["phot_g_mean_mag"] > 16.5].iterrows():
        try:
            helpers.object_lightcurves(star["ra"], star["dec"], 1.5, f"edfs_rrlyrae_{star['source_id']}_forced.parquet")
        except ValueError:
            print(f"  RR Lyrae {star['source_id']} is outside DP2")


def notebook_04():
    from astropy.table import Table
    path = helpers.spt_lambda_file("spt_3g_euclid/spt3g_edfs_cluster_catalog_A25.fits")
    spt = Table.read(path).to_pandas()
    spt["iau_name"] = spt["iau_name"].str.decode("utf-8").str.strip()
    clusters = spt[spt["specz"] == 1].sort_values("xi", ascending=False).head(3).reset_index(drop=True)
    clusters["label"] = ["spt_" + name.split()[-1].lower().replace("-", "m") for name in clusters["iau_name"]]
    columns = ["objectId", "coord_ra", "coord_dec", "tract", "patch", "refExtendedness", "i_cModelFlux", "i_cModel_flag"]
    for band in ["g", "r", "i", "z"]:
        columns += [f"{band}_gaap1p0Flux", f"{band}_gaap1p0FluxErr", f"{band}_gaapFlux_flag"]
    pz_columns = ["objectId", "fzboost_z_best", "fzboost_z_err68_low", "fzboost_z_err68_high"]
    for _, cl in clusters.iterrows():
        obj = helpers.object_cone(cl["ra"], cl["dec"], 360, columns, f"{cl['label']}_6arcmin_object.parquet")
        helpers.photoz_cone(cl["ra"], cl["dec"], 360, f"{cl['label']}_6arcmin_photoz.parquet", columns=pz_columns)
        distance = helpers.sep_deg(cl["ra"], cl["dec"], obj["coord_ra"], obj["coord_dec"])
        nearest = int(np.argmin(distance))
        tract, patch = obj["tract"].iloc[nearest], obj["patch"].iloc[nearest]
        for band in ["g", "r", "i"]:
            helpers.coadd_cutout(cl["ra"], cl["dec"], band, 100, tract, patch,
                                 f"{cl['label']}_deep_coadd_{band}_100as.fits")


RECIPES = {"00": notebook_00, "01": notebook_01, "02": notebook_02, "03": notebook_03, "04": notebook_04}

# Files each notebook needs, with approximate sizes in MB (for --list and --force). "D" = DP2 (proprietary), "P" = public.
MANIFEST = {
    "00": [
        ("dp2_schema_columns.csv", 0.25, "P", "official column descriptions of all DP2 tables (lsst/sdm_schemas)"),
        ("dp2_visit_table.parquet", 3.8, "D", "Visit table, all visits"),
        ("dp2_object_skymap_order6.fits", 0.1, "D", "HATS sky map: Objects per HEALPix pixel"),
        ("cosmos_2arcmin_object.parquet", 0.5, "D", "Object table within 2' of the COSMOS centre, 63 columns"),
        ("cosmos_deep_coadd_r_<tract>_<patch>.fits", 36.2, "D", "one complete deep_coadd file (all 14 HDUs)"),
        ("cosmos_visit_detector.parquet", 0.1, "D", "VisitDetector rows (CCD images) within 0.15 deg"),
        ("cosmos_source_<visit>_<detector>.parquet", 2.9, "D", "Source table, one CCD image"),
        ("cosmos_20arcsec_forced.parquet", 0.9, "D", "ForcedSource light curves of the Objects within 20\""),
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
    "01": [
        ("cosmos_12arcmin_object.parquet", 11.5, "D", "Object table within 12' of the COSMOS centre (ugrizy)"),
        ("gaia_dr3_cosmos_12arcmin.ecsv", 0.1, "P", "Gaia DR3 sources (G < 21) in the same cone"),
    ],
    "02": [
        ("cosmos_18arcmin_photoz.parquet", 39.8, "D", "photo-z table within 18' of the COSMOS centre"),
        ("cosmos_18arcmin_object_pz.parquet", 5.6, "D", "Object columns for the photo-z comparison"),
        ("desi_dr1_cosmos_18arcmin.parquet", 0.1, "P", "DESI DR1 redshifts in the cone (reads ~50 MB of public files)"),
    ],
    "03": [
        ("edfs_24arcmin_diaobject.parquet", 0.7, "D", "DiaObject table within 0.4 deg of EDFS a"),
        ("edfs_24arcmin_diasource_n10.parquet", 3.5, "D", "DiaSources of DiaObjects with >= 10 detections"),
        ("edfs_24arcmin_dia_forced_n10.parquet", 5.6, "D", "their forced difference-image light curves"),
        ("edfs_24arcmin_object.parquet", 5.2, "D", "Object table (a few columns) in the same cone"),
        ("edfs_transient_<diaObjectId>_i_20as.fits", 0.6, "D", "20\" i-band cutouts of 4 transient candidates"),
        ("gaia_dr3_rrlyrae_edfs.ecsv", 0.01, "P", "Gaia DR3 RR Lyrae within 2 deg of EDFS"),
        ("edfs_rrlyrae_<source_id>_forced.parquet", 0.1, "D", "DP2 light curves of those RR Lyrae (G > 16.5)"),
    ],
    "04": [
        ("spt3g_edfs_cluster_catalog_A25.fits", 0.06, "P", "SPT-3G EDFS cluster catalogue (NASA LAMBDA)"),
        ("spt_<cluster>_6arcmin_object.parquet", 3.0, "D", "Object table within 6' of 3 clusters"),
        ("spt_<cluster>_6arcmin_photoz.parquet", 1.5, "D", "FlexZBoost photo-z within 6' of 3 clusters"),
        ("spt_<cluster>_deep_coadd_<band>_100as.fits", 27.4, "D", "100\" g r i cutouts of 3 clusters (9 files)"),
    ],
}


def notebook_05():
    helpers.visit_detectors_near(*COSMOS, 0.15, "cosmos_visit_detector.parquet")


def notebook_06():
    helpers.cosmos_cutout(helpers.cosmos_objects(), "r")


def notebook_07():
    helpers.object_lightcurves(*COSMOS, 20, "cosmos_20arcsec_forced.parquet")


def notebook_08():
    helpers.dia_sources(*EDFS_A, 1440, 10, "edfs_24arcmin_diasource_n10.parquet")
    helpers.dia_lightcurves(*EDFS_A, 1440, 10, "edfs_24arcmin_dia_forced_n10.parquet")


def notebook_09():
    helpers.cosmos_objects()
    helpers.photoz_cone(*COSMOS, 120, "cosmos_2arcmin_photoz.parquet")


RECIPES.update({"05": notebook_05, "06": notebook_06, "07": notebook_07,
                "08": notebook_08, "09": notebook_09})
MANIFEST.update({
    "05": [("cosmos_visit_detector.parquet", 0.14, "D", "CCD visits near COSMOS")],
    "06": [("cosmos_2arcmin_object.parquet", 0.5, "D", "COSMOS objects for tract and patch"),
           ("cosmos_deep_coadd_r_60as.fits", 1.1, "D", "r-band cutout")],
    "07": [("cosmos_20arcsec_forced.parquet", 0.9, "D", "forced COSMOS measurements")],
    "08": [("edfs_24arcmin_diasource_n10.parquet", 3.5, "D", "difference detections"),
           ("edfs_24arcmin_dia_forced_n10.parquet", 5.6, "D", "forced measurements at the same positions")],
    "09": [("cosmos_2arcmin_object.parquet", 0.5, "D", "COSMOS objects"),
           ("cosmos_2arcmin_photoz.parquet", 0.5, "D", "six HATS photo-z methods")],
})


def print_list(notebooks):
    total = 0
    for nb in notebooks:
        print(f"notebook {nb}:")
        for name, size_mb, kind, what in MANIFEST[nb]:
            total += size_mb
            label = "DP2   " if kind == "D" else "public"
            print(f"  {size_mb:7.2f} MB  {label}  {name:50s} {what}")
    print(f"approximately {total:.0f} MB in total (shared files counted once per notebook)")
    print("DP2 files are proprietary (Rubin data-rights holders only); never put them in a public place.")


def files_of(notebooks, outdir):
    """Existing files in outdir that belong to the given notebooks (used by --force)."""
    found = set()
    for nb in notebooks:
        for name, _, _, _ in MANIFEST[nb]:
            pattern = name
            for placeholder in ["<band>", "<diaObjectId>", "<source_id>", "<cluster>", "<tract>", "<patch>",
                                "<visit>", "<detector>"]:
                pattern = pattern.replace(placeholder, "*")
            found.update(p for p in outdir.iterdir() if fnmatch.fnmatch(p.name, pattern))
    return sorted(found)


def main():
    parser = argparse.ArgumentParser(description="Download the data used by the Rubin DP2 notebooks.")
    parser.add_argument("--list", action="store_true", help="only print what would be downloaded")
    parser.add_argument("--only", nargs="+", choices=sorted(RECIPES), metavar="NB",
                        help="only these notebooks, e.g. --only 00 02")
    parser.add_argument("--source", choices=["nersc", "rsp"], default="nersc",
                        help="nersc: DESC copy at NERSC (unix group lsst); rsp: Rubin Science Platform "
                             "(TAP + SODA, needs RSP_TOKEN; untested)")
    parser.add_argument("--outdir", default=str(helpers.DATA_DIR),
                        help=f"where to put the files (default: {helpers.DATA_DIR})")
    parser.add_argument("--force", action="store_true",
                        help="delete existing files of these notebooks and download again")
    args = parser.parse_args()

    notebooks = args.only if args.only else sorted(RECIPES)
    if args.list:
        print_list(notebooks)
        return

    helpers.configure(args.source)
    helpers.set_data_dir(args.outdir)
    outdir = helpers.DATA_DIR
    outdir.mkdir(parents=True, exist_ok=True)
    print(f"downloading into {outdir}")

    if args.force:
        for path in files_of(notebooks, outdir):
            print(f"removing {path.name}")
            path.unlink()

    before = {p.name for p in outdir.iterdir()}
    failed = []
    for nb in notebooks:
        print(f"\n=== notebook {nb} ===")
        start = time.time()
        try:
            RECIPES[nb]()
            print(f"notebook {nb}: done in {time.time() - start:.0f} s")
        except Exception as err:  # keep going with the other notebooks
            print(f"notebook {nb}: FAILED: {type(err).__name__}: {err}")
            failed.append(nb)

    files = sorted(p for p in outdir.iterdir() if not (p.name.endswith(".part") or p.name.startswith("tmp_")))
    new = [p for p in files if p.name not in before]
    total_mb = sum(p.stat().st_size for p in files) / 1e6
    new_mb = sum(p.stat().st_size for p in new) / 1e6
    print(f"\nsummary: {len(new)} new files ({new_mb:.1f} MB); {len(files)} files ({total_mb:.1f} MB) now in {outdir}")
    if SKIPPED:
        print(f"not available from --source {args.source} (see DATA.md, 'Access routes'): {', '.join(SKIPPED)}")
    if failed:
        print(f"these notebooks did not finish: {', '.join(failed)}. Run the script again later; "
              "files already downloaded are kept.")
        sys.exit(1)


if __name__ == "__main__":
    main()
