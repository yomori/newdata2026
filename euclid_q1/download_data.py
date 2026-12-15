#!/usr/bin/env python
"""Download all the data used by the Euclid Q1 notebooks, so they can later run offline.

Usage (from this folder):
    python download_data.py                 # everything, into data/
    python download_data.py --list          # show what would be downloaded, download nothing
    python download_data.py --only 00 03    # only the files for notebooks 00 and 03
                                            # (00 = one small example of every product in DATA.md)
    python download_data.py --outdir /some/folder
    python download_data.py --force         # delete the files of the chosen notebooks and download again

The script calls the same functions (helpers.py) as the notebooks, so the file
names are identical. Files that already exist are skipped. Network errors are
retried a few times before the script gives up with a message.
"""

import argparse
import sys
import time
from pathlib import Path

import numpy as np
from astropy.coordinates import SkyCoord
import astropy.units as u

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers  # noqa: E402


# ---------------------------------------------------------------------------
# What each notebook needs. Each step mirrors a cell of the notebook.
# ---------------------------------------------------------------------------

def notebook_00():
    target = SkyCoord(53.1625, -27.7914, unit="deg")          # Hubble Ultra Deep Field
    tile, obs = "102044185", 3025                              # its MER tile and one observation that covers it
    size = 60 * u.arcsec
    # 5. coverage and tiles
    helpers.get_q1_moc()
    helpers.get_q1_moc_official()
    helpers.q1_tiles()
    # 6. the S3 bucket
    helpers.s3_listing("q1", "s3_listing_q1.ecsv")
    helpers.s3_listing(f"q1/MER/{tile}", f"s3_listing_mer_{tile}.ecsv", recursive=True)
    helpers.s3_tree([f"q1/{p}/{tile}" for p in ["MER_SEG", "SIR", "catalogs/MER_FINAL_CATALOG", "catalogs/PHZ_PF_OUTPUT_CATALOG",
                                                "catalogs/PHZ_PF_OUTPUT_FOR_L3", "catalogs/SPE_PF_OUTPUT_CATALOG"]]
                    + [f"q1/VMPZ/{v}/{tile}" for v in ["VMPZ_HEALPIX_BIT_MASK", "VMPZ_HEALPIX_COVERAGE_MASK", "VMPZ_HEALPIX_DEPTH_MAP",
                                                       "VMPZ_HEALPIX_FOOTPRINT_MASK", "VMPZ_HEALPIX_INFO_MAP"]],
                    f"s3_listing_tile_{tile}.ecsv")
    helpers.s3_tree([f"q1/{p}/{obs}" for p in ["VIS", "NIR", "RAW", "SIR", "catalogs/VIS_CAL_CATALOG", "catalogs/NIR_CAL_CATALOG"]],
                    f"s3_listing_obs_{obs}.ecsv")
    # 7-10. MER mosaics, RMS, flags, background, PSF, segmentation map
    images = helpers.find_mer_images(target, "hudf")
    helpers.find_mer_images(SkyCoord(267.7809, 65.5308, unit="deg"), "ngc6505")
    for band in ["G", "R", "I", "Z", "VIS", "Y", "J", "H"]:
        helpers.mer_cutout(target, band, size, "hudf", images)
    helpers.mer_cutout(target, "VIS", size, "hudf", images, kind="noise")
    for band in ["VIS", "H", "G"]:
        helpers.mer_cutout(target, band, size, "hudf", images, kind="flag")
    helpers.mer_aux_cutout(target, "VIS", size, "hudf", images, "BGMOD")
    for band in ["VIS", "H"]:
        helpers.mer_psf_stamps(target, band, "hudf", images)
    helpers.segmap_cutout(target, size, "hudf", images)
    # 11-12. MER catalogues
    cat = helpers.mer_phz_cone(target, 1 * u.arcmin, "hudf_1arcmin")
    mer_cat_key = helpers.smallest_file(f"q1/catalogs/MER_FINAL_CATALOG/{tile}", "FINAL-CAT_")
    helpers.remote_structure(mer_cat_key, f"tile{tile}_mer_catalogue_structure.json", keep_headers=2)
    helpers.irsa_q1_columns()
    ids_vis = cat["object_id"][cat["vis_det"] == 1]
    helpers.table_rows("euclid_q1_mer_morphology", ids_vis, "hudf_1arcmin_morphology.ecsv")
    helpers.table_rows("euclid_q1_mer_cutouts", ids_vis, "hudf_1arcmin_cutouts.ecsv")
    # 13-14. PHZ
    galaxies = cat[(cat["phz_classification"] == 2) & (cat["vis_det"] == 1)]
    galaxies.sort("flux_detection_total", reverse=True)
    pick = [int(i) for i in galaxies["object_id"][:3]]
    helpers.esa_query_fits("SELECT object_id, phz_median, phz_pdf FROM q1.phz_photo_z WHERE object_id IN ("
                           + ", ".join(str(i) for i in pick) + ")", "hudf_phz_pdf_esa.fits")
    helpers.table_rows("euclid_q1_phz_classification", cat["object_id"], "hudf_1arcmin_phz_classification.ecsv")
    helpers.table_rows("euclid_q1_phz_galaxy_sed", pick, "hudf_galaxy_sed.ecsv")
    stars = cat["object_id"][cat["phz_classification"] == 1]
    helpers.table_rows("euclid_q1_phz_star_sed", stars, "hudf_1arcmin_star_sed.ecsv")
    helpers.table_rows("euclid_q1_phz_star_template", stars, "hudf_1arcmin_star_template.ecsv")
    helpers.table_rows("euclid_q1_phz_nir_physical_parameters", cat["object_id"], "hudf_1arcmin_nir_physparam.ecsv")
    helpers.table_rows("euclid_q1_phz_qso_physical_parameters", cat["object_id"], "hudf_1arcmin_qso_physparam.ecsv")
    helpers.esa_query_fits(
        "SELECT p.object_id, p.phz_pp_median_redshift, p.phz_pp_median_stellarmass, p.phz_pp_median_sfr "
        "FROM q1.phz_physical_parameters AS p JOIN q1.mer_catalogue AS m ON p.object_id = m.object_id "
        "WHERE 1 = CONTAINS(POINT('ICRS', m.right_ascension, m.declination), CIRCLE('ICRS', 53.1625, -27.7914, 0.016667))",
        "hudf_1arcmin_physparam_esa.fits")
    # 15-16. SPE
    spe = helpers.spe_for_objects(cat["object_id"], "hudf_1arcmin")
    spe.sort(["spe_z_prob", "object_id"], reverse=True)
    in_range = spe[(spe["spe_z"] > 0.9) & (spe["spe_z"] < 1.8)]
    files = helpers.spectrum_files(in_range["object_id"], "hudf_1arcmin")
    best_id = int(helpers.first_with_spectrum(in_range, files)["object_id"])
    helpers.table_rows("euclid_q1_spectro_zcatalog_spe_galaxy_candidates", [best_id], "hudf_best_spe_galaxy_candidates.ecsv")
    helpers.table_rows("euclid_q1_spectro_zcatalog_spe_quality", cat["object_id"], "hudf_1arcmin_spe_quality.ecsv")
    helpers.table_rows("euclid_q1_spectro_zcatalog_spe_classification", cat["object_id"], "hudf_1arcmin_spe_classification.ecsv")
    helpers.table_rows("euclid_q1_spectro_zcatalog_spe_star_candidates", cat["object_id"], "hudf_1arcmin_spe_star_candidates.ecsv")
    helpers.table_rows("euclid_q1_spectro_zcatalog_spe_qso_candidates", [best_id], "hudf_best_spe_qso_candidates.ecsv")
    helpers.esa_query_fits("SELECT object_id, spe_rank, spe_z, spe_pdf_zmin, spe_pdf_deltaz, spe_pdf "
                           f"FROM q1.spectro_zcatalog_spe_galaxy_candidates WHERE object_id = {best_id}", "hudf_best_spe_pdf_esa.fits")
    helpers.table_rows("euclid_q1_spe_lines_line_features", [best_id], "hudf_best_spe_lines.ecsv", "AND t.spe_rank = 0")
    for name in ["atomic_indices", "molecular_indices", "continuum_features"]:
        helpers.table_rows(f"euclid_q1_spe_lines_{name}", [best_id], f"hudf_best_spe_{name}.ecsv", "AND t.spe_rank = 0")
    helpers.spe_line_list()
    helpers.esa_query_fits(f"SELECT * FROM q1.spectro_model_catalog_spe_galaxy_models WHERE object_id = {best_id}",
                           "hudf_best_spe_galaxy_models_esa.fits")
    # 17-18. SIR spectra and frames
    helpers.get_spectrum(best_id, files)
    helpers.bucket_file(helpers.smallest_file(f"q1/SIR/{tile}", "COMBSPEC"))
    helpers.sir_frame_piece(target, "hudf", obs)
    # 19-22. single exposures, per-exposure catalogues, raw frames
    vis_frames = helpers.calibrated_frames(target, "euclid_DpdVisCalibratedQuadFrame", "hudf")
    helpers.calibrated_frame_piece(target, 20 * u.arcsec, "hudf", vis_frames, "VIS")
    nir_frames = helpers.calibrated_frames(target, "euclid_DpdNirCalibratedFrame", "hudf")
    helpers.calibrated_frame_piece(target, 20 * u.arcsec, "hudf", nir_frames, "H")
    helpers.bucket_file(helpers.smallest_file(f"q1/NIR/{obs}", "CAL-PSF-I_H"))
    helpers.remote_table_extension(helpers.smallest_file(f"q1/catalogs/NIR_CAL_CATALOG/{obs}", "-H-"), 1,
                                   f"obs{obs}_nir_calib_cat_H_ext1.fits")
    helpers.remote_table_extension(helpers.smallest_file(f"q1/catalogs/VIS_CAL_CATALOG/{obs}", "SWL-CAT"), 2,
                                   f"obs{obs}_vis_cal_cat_ext2.fits")
    helpers.raw_frame_piece(helpers.data_path("hudf_VIS_calframe_20as.fits"), "hudf_VIS")
    # 23-24. VMPZ masks and the HATS catalogue
    vmpz = helpers.vmpz_index(tile)
    for row in vmpz[vmpz["product"] == "DEPTH_MAP"]:
        helpers.bucket_file(row["key"])
    for product in ["FOOTPRINT_MASK", "COVERAGE_MASK", "BIT_MASK"]:
        helpers.bucket_file(vmpz[(vmpz["product"] == product) & (vmpz["filter"] == "VIS")]["key"][0])
    for info in ["PSF", "Tile"]:
        helpers.bucket_file(vmpz[vmpz["info"] == info]["key"][0])
    helpers.hats_metadata()
    # 25. access routes
    helpers.irsa_euclid_tables()
    helpers.irsa_euclid_collections()
    helpers.esa_q1_tables()
    helpers.esa_archive_demo(target, "hudf")
    vis_url = images[(images["energy_bandpassname"] == "VIS") & (images["dataproduct_subtype"] == "science")]["access_url"][0]
    helpers.partial_read_stats(str(vis_url), target, size, "hudf")
    helpers.irsa_q1_columns()


def notebook_01():
    target = SkyCoord(267.7809, 65.5308, unit="deg")          # NGC 6505
    images = helpers.find_mer_images(target, "ngc6505")
    for band in ["VIS", "Y", "J", "H"]:
        helpers.mer_cutout(target, band, 120 * u.arcsec, "ngc6505", images)
    stars = helpers.mer_phz_cone(target, 2.5 * u.arcmin, "ngc6505_stars",
                                 "AND m.point_like_prob > 0.95 AND m.vis_det = 1")
    for star in helpers.pick_psf_stars(stars, target):
        position = SkyCoord(star["ra"], star["dec"], unit="deg")
        for band in ["VIS", "Y", "J", "H"]:
            helpers.mer_cutout(position, band, 6 * u.arcsec, f"star{star['object_id']}", images)
    frames = helpers.calibrated_frames(target, "euclid_DpdNirCalibratedFrame", "ngc6505")
    helpers.native_exposure_cutout(target, "H", 16 * u.arcsec, "ngc6505", frames)
    helpers.mer_phz_cone(target, 85 * u.arcsec, "ngc6505_field")


def notebook_02():
    centre = SkyCoord(53.1625, -27.7914, unit="deg")          # HUDF, in EDF-Fornax
    cone = helpers.mer_phz_cone(centre, 8 * u.arcmin, "edff_8arcmin")
    ozdes = helpers.vizier_cone("J/MNRAS/496/19", SkyCoord(53.0, -28.1, unit="deg"), 1 * u.deg,
                                "ozdes_dr2_edff_1deg.ecsv",
                                columns=["ID", "RAJ2000", "DEJ2000", "z", "q_z", "rmag", "Type"])
    reliable = ozdes[((ozdes["q_z"] == 3) | (ozdes["q_z"] == 4)) & (ozdes["z"] > 0.01)]
    match = helpers.match_to_mer(reliable["RAJ2000"], reliable["DEJ2000"], "ozdes_q34")
    helpers.phz_for_objects(match["object_id"], "ozdes_q34")
    helpers.spe_for_objects(match["object_id"], "ozdes_q34")
    h_mag = helpers.ujy_to_abmag(cone["flux_h_templfit"])
    spe = helpers.spe_for_objects(cone["object_id"][h_mag < 22.5], "edff_8arcmin_h22.5")
    confident = spe[spe["spe_z_prob"] > 0.99]
    lines = helpers.halpha_lines_for_objects(confident["object_id"], "edff_8arcmin")
    top = helpers.top_halpha_emitters(lines, spe, cone)
    files = helpers.spectrum_files(top["object_id"], "edff_halpha_top")
    for object_id in top["object_id"]:
        helpers.get_spectrum(object_id, files)


def notebook_03():
    moc = helpers.read_moc(helpers.get_q1_moc())
    sz = helpers.spt_sz_catalog()
    helpers.spt_ecs_catalog()
    helpers.spt_lambda_file("sptpol_500d/SPTpol_500d_catalog_tablevOct3.fits")
    helpers.spt_lambda_file("spt_3gsz/spt3g_main_field_5yr_clusters_070126.fits")
    spt3g_file = helpers.spt_lambda_file("spt_3g_euclid/spt3g_edfs_cluster_catalog_A25.fits")
    helpers.spt_lambda_file("spt_3g_euclid/coadd_map_ZEA_150GHz.fits.gz")
    edfs_centre = SkyCoord(61.24, -48.42, unit="deg")
    near_edfs = SkyCoord(sz["RAJ2000"], sz["DEJ2000"], unit="deg").separation(edfs_centre) < 5 * u.deg
    helpers.count_mer_near(sz["RAJ2000"][near_edfs], sz["DEJ2000"][near_edfs], "spt_sz_near_edfs")
    from astropy.table import Table
    for row in helpers.top_spt3g_clusters_in_q1(Table.read(spt3g_file), moc):
        label = helpers.cluster_label(row["iau_name"])
        centre = SkyCoord(row["ra"], row["dec"], unit="deg")
        images = helpers.find_mer_images(centre, label)
        for band in ["VIS", "Y", "H"]:
            helpers.mer_cutout(centre, band, 180 * u.arcsec, label, images)
        helpers.mer_phz_cone(centre, 8 * u.arcmin, label, "AND m.vis_det = 1 AND m.flux_detection_total > 0.91")


RECIPES = {"00": notebook_00, "01": notebook_01, "02": notebook_02, "03": notebook_03}

# Files each notebook needs, with approximate sizes in MB (for --list and --force).
MANIFEST = {
    "00": [
        ("euclid_q1_vis_moc.fits", 0.06, "Q1 coverage map (MOC) from CDS"),
        ("euclid_q1.moc.fits", 0.08, "Q1 coverage map (MOC) from the S3 bucket"),
        ("euclid_q1_tiles.ecsv", 0.02, "centres of the 352 MER tiles (IRSA ObsCore)"),
        ("s3_listing_q1.ecsv", 0.01, "listing of the top folder of the S3 bucket"),
        ("s3_listing_mer_<tile>.ecsv", 0.01, "listing of one MER tile folder (tile 102044185)"),
        ("s3_listing_tile_<tile>.ecsv", 0.03, "listing of the other folders of that tile"),
        ("s3_listing_obs_<obs>.ecsv", 0.02, "listing of the folders of observation 3025"),
        ("hudf_mer_images.ecsv", 0.03, "SIA search result: MER mosaics covering the HUDF"),
        ("ngc6505_mer_images.ecsv", 0.03, "SIA search result for an EDF-North tile (northern band names)"),
        ("hudf_<band>_science_60as.fits.gz", 10.8, "60\" MER mosaic cutouts in G R I Z VIS Y J H (8 files)"),
        ("hudf_VIS_noise_60as.fits.gz", 1.2, "60\" VIS RMS map cutout"),
        ("hudf_<band>_flag_60as.fits.gz", 0.25, "60\" flag map cutouts in VIS, H and G (3 files)"),
        ("hudf_VIS_bgmod_60as.fits.gz", 1.2, "60\" cutout of the VIS background model"),
        ("hudf_<band>_psf_stamps.fits", 0.04, "PSF stamps (GRID-PSF, CATALOG-PSF) for VIS and H (reads ~20 MB, keeps 40 kB)"),
        ("hudf_segmap_60as.fits.gz", 0.02, "60\" segmentation map cutout"),
        ("hudf_1arcmin_mer_phz.ecsv", 0.08, "MER + PHZ catalogue within 1' of the HUDF"),
        ("tile<tile>_mer_catalogue_structure.json", 0.13, "HDU list and headers of the tile's MER catalogue file (headers only)"),
        ("hudf_1arcmin_morphology.ecsv", 0.3, "MER morphology rows of those objects"),
        ("hudf_1arcmin_cutouts.ecsv", 0.1, "MER cutouts-catalogue rows"),
        ("hudf_phz_pdf_esa.fits", 0.03, "photo-z PDFs of 3 galaxies (ESA archive)"),
        ("hudf_1arcmin_phz_classification.ecsv", 0.05, "PHZ classification rows"),
        ("hudf_galaxy_sed.ecsv", 0.03, "PHZ galaxy SED rows (3 galaxies)"),
        ("hudf_1arcmin_star_sed.ecsv", 0.03, "PHZ star SED rows"),
        ("hudf_1arcmin_star_template.ecsv", 0.01, "PHZ star-template rows"),
        ("hudf_1arcmin_nir_physparam.ecsv", 0.04, "PHZ NIR physical-parameter rows"),
        ("hudf_1arcmin_qso_physparam.ecsv", 0.01, "PHZ QSO physical-parameter rows"),
        ("hudf_1arcmin_physparam_esa.fits", 0.02, "PHZ physical parameters within 1' (ESA archive)"),
        ("hudf_1arcmin_spe.ecsv", 0.01, "SPE rank-0 galaxy redshifts"),
        ("hudf_1arcmin_spectra_files.ecsv", 0.01, "which file/HDU holds each 1D spectrum"),
        ("hudf_best_spe_galaxy_candidates.ecsv", 0.01, "all SPE galaxy solutions of one object"),
        ("hudf_1arcmin_spe_quality.ecsv", 0.1, "SPE quality rows"),
        ("hudf_1arcmin_spe_classification.ecsv", 0.01, "SPE classification rows"),
        ("hudf_1arcmin_spe_star_candidates.ecsv", 0.01, "SPE star solutions"),
        ("hudf_best_spe_qso_candidates.ecsv", 0.01, "SPE QSO solutions of one object"),
        ("hudf_best_spe_pdf_esa.fits", 0.01, "SPE redshift PDFs of one object (ESA archive)"),
        ("hudf_best_spe_lines.ecsv", 0.01, "SPE line measurements of one object"),
        ("hudf_best_spe_<index>.ecsv", 0.01, "SPE atomic, molecular and continuum indices (3 files)"),
        ("euclid_q1_spe_line_list.ecsv", 0.01, "SPE reference line list"),
        ("hudf_best_spe_galaxy_models_esa.fits", 0.02, "SPE galaxy-model rows (ESA archive)"),
        ("spectrum_<object_id>.xml", 0.11, "one 1D spectrum (IRSA spectrum service)"),
        ("EUC_SIR_W-COMBSPEC_<tile>_<time>Z.fits", 3.8, "the smallest SIR combined-spectra file of the tile"),
        ("hudf_sir_frame_piece.fits", 2.6, "400 x 400 pixels of one SIR science frame (reads ~12 MB)"),
        ("hudf_euclid_DpdVisCalibratedQuadFrame.ecsv", 0.01, "SIA search result: single VIS exposures"),
        ("hudf_euclid_DpdNirCalibratedFrame.ecsv", 0.01, "SIA search result: single NISP exposures"),
        ("hudf_<band>_calframe_20as.fits", 1.4, "pieces of one VIS and one NISP H exposure (reads ~75 MB, takes several minutes)"),
        ("EUC_NIR_W-CAL-PSF-I_<band>-<obs>-<time>Z.fits", 0.33, "one NISP PSF file"),
        ("obs<obs>_nir_calib_cat_H_ext1.fits", 0.4, "one detector table of a NISP per-exposure catalogue"),
        ("obs<obs>_vis_cal_cat_ext2.fits", 0.7, "one quadrant table of a VIS per-exposure catalogue"),
        ("hudf_VIS_raw_piece.fits", 0.6, "the raw version of the VIS quadrant (reads ~15 MB)"),
        ("vmpz_<tile>_index.ecsv", 0.01, "band and type of the 64 VMPZ files of the tile (headers only)"),
        ("EUC_LE3_VMPZ-ID_<type>-<tile>_<time>Z_0.11.fits", 3.3, "13 VMPZ HEALPix masks (8 depth maps + 5 others)"),
        ("euclid_q1_hats.properties", 0.001, "properties of IRSA's merged HATS catalogue"),
        ("euclid_q1_hats_partition_info.csv", 0.002, "its partition list"),
        ("euclid_q1_hats_skymap.fits", 1.6, "its object counts per HEALPix cell"),
        ("euclid_q1_hats_columns.ecsv", 0.05, "its 1594 column names and types"),
        ("irsa_tap_euclid_tables.ecsv", 0.01, "live list of IRSA's Euclid TAP tables"),
        ("euclid_q1_tap_columns.ecsv", 0.2, "every column of every Q1 TAP table (also used for DATA.md)"),
        ("irsa_euclid_collections.ecsv", 0.001, "IRSA's Euclid SIA and SSA collections"),
        ("esa_archive_q1_tables.ecsv", 0.01, "tables of the ESA archive schema q1"),
        ("hudf_esa_archive_q1_mer.ecsv", 0.01, "tiny ESA-archive query result"),
        ("hudf_partial_read_stats.json", 0.001, "numbers from the cloud partial-read test (reads ~60 MB, keeps 1 kB)"),
    ],
    "01": [
        ("ngc6505_mer_images.ecsv", 0.03, "SIA search result: MER mosaics covering NGC 6505"),
        ("ngc6505_<band>_science_120as.fits.gz", 21.0, "120\" MER cutouts in VIS Y J H (4 files)"),
        ("ngc6505_stars_mer_phz.ecsv", 0.02, "point-like objects near NGC 6505"),
        ("star<object_id>_<band>_science_6as.fits.gz", 0.3, "6\" cutouts of 5 stars in 4 bands (20 files)"),
        ("ngc6505_euclid_DpdNirCalibratedFrame.ecsv", 0.01, "SIA search result: single NISP exposures"),
        ("ngc6505_H_native_exposure_16as.fits", 0.02, "16\" piece of one NISP H exposure (reads ~2 MB)"),
        ("ngc6505_field_mer_phz.ecsv", 0.17, "MER + PHZ catalogue of the 2' field"),
    ],
    "02": [
        ("edff_8arcmin_mer_phz.ecsv", 4.7, "MER + PHZ catalogue within 8' of the HUDF (about 20,000 objects)"),
        ("ozdes_dr2_edff_1deg.ecsv", 0.35, "OzDES DR2 spectroscopic redshifts within 1 deg (VizieR)"),
        ("ozdes_q34_mer_match.ecsv", 0.23, "OzDES objects matched to the MER catalogue (1\")"),
        ("ozdes_q34_phz.ecsv", 0.12, "photo-z of the matched objects"),
        ("ozdes_q34_spe.ecsv", 0.18, "Euclid spectroscopic redshifts of the matched objects"),
        ("edff_8arcmin_h22.5_spe.ecsv", 0.19, "Euclid spectroscopic redshifts of the H < 22.5 objects"),
        ("edff_8arcmin_halpha.ecsv", 0.04, "H-alpha line measurements"),
        ("edff_halpha_top_spectra_files.ecsv", 0.01, "file/HDU of the chosen spectra"),
        ("spectrum_<object_id>.xml", 0.22, "two 1D spectra"),
    ],
    "03": [
        ("euclid_q1_vis_moc.fits", 0.06, "Q1 sky coverage map (MOC), shared with notebook 00"),
        ("spt_sz_2500d_bocquet2019.ecsv", 0.03, "SPT-SZ 2500d clusters (VizieR)"),
        ("spt_ecs_bleem2020.ecsv", 0.02, "SPTpol ECS cluster candidates (VizieR)"),
        ("SPTpol_500d_catalog_tablevOct3.fits", 0.1, "SPTpol 500d clusters (LAMBDA)"),
        ("spt3g_main_field_5yr_clusters_070126.fits", 2.6, "SPT-3G 5-year Main-field clusters (LAMBDA)"),
        ("spt3g_edfs_cluster_catalog_A25.fits", 0.06, "SPT-3G EDF-S clusters (LAMBDA)"),
        ("coadd_map_ZEA_150GHz.fits.gz", 37.2, "SPT-3G EDF-S 150 GHz temperature map (LAMBDA)"),
        ("spt_sz_near_edfs_mer_counts.ecsv", 0.01, "TAP coverage check of SPT-SZ clusters near EDF-S"),
        ("spt_j04xx_mer_images.ecsv", 0.06, "SIA search results for 3 clusters"),
        ("spt_j04xx_<band>_science_180as.fits.gz", 109.0, "180\" MER cutouts in VIS Y H of 3 clusters (9 files)"),
        ("spt_j04xx_mer_phz.ecsv", 3.4, "MER + PHZ catalogues within 8' of 3 clusters"),
    ],
}


RECIPES.update({
    "04": lambda: helpers.hudf_vis(with_noise=True),
    "05": helpers.hudf_vis,
    "06": helpers.ngc6505_vis,
    "07": helpers.fornax_cone,
    "08": helpers.fornax_cone,
    "09": helpers.halpha_example,
})
MANIFEST["05"] = [
    ("hudf_mer_images.ecsv", 0.03, "MER images covering the HUDF"),
    ("hudf_VIS_science_60as.fits.gz", 1.35, "VIS image"),
    ("hudf_segmap_60as.fits.gz", 0.02, "segmentation map"),
]
MANIFEST["04"] = MANIFEST["05"] + [
    ("hudf_VIS_noise_60as.fits.gz", 1.15, "VIS noise"),
    ("hudf_VIS_flag_60as.fits.gz", 0.11, "VIS flags"),
]
MANIFEST["06"] = [
    ("ngc6505_mer_images.ecsv", 0.03, "MER images covering NGC 6505"),
    ("ngc6505_VIS_science_120as.fits.gz", 5.35, "VIS image"),
]
MANIFEST["07"] = MANIFEST["08"] = [
    ("edff_8arcmin_mer_phz.ecsv", 4.7, "8 arcmin MER + PHZ sample"),
]
MANIFEST["09"] = MANIFEST["07"] + [
    ("edff_8arcmin_h22.5_spe.ecsv", 0.19, "spectroscopic redshifts"),
    ("edff_8arcmin_halpha.ecsv", 0.04, "line fits"),
    ("edff_halpha_top_spectra_files.ecsv", 0.01, "spectrum file and HDU lookup"),
    ("spectrum_<object_id>.xml", 0.11, "one combined spectrum"),
]


def print_list(notebooks):
    total = 0
    for nb in notebooks:
        print(f"notebook {nb}:")
        for name, size_mb, what in MANIFEST[nb]:
            total += size_mb
            print(f"  {size_mb:8.2f} MB  {name:45s} {what}")
    print(f"approximately {total:.0f} MB in total (shared files are counted once per notebook)")


def _pattern(name):
    """Turn a MANIFEST name with <placeholders> into a shell-style pattern."""
    for placeholder in ["<tile>", "<band>", "<object_id>", "<obs>", "<time>", "<type>", "<index>"]:
        name = name.replace(placeholder, "*")
    return name.replace("spt_j04xx", "spt_j04*")


def files_of(notebooks, outdir):
    """Existing files in outdir that belong to the given notebooks (used by --force).

    A pattern that is also used by a notebook that was not chosen (for example the
    1D spectra, shared by 00 and 02) is left alone, so --force never removes files
    that another notebook needs.
    """
    import fnmatch
    chosen = set(notebooks)
    found = []
    for path in outdir.iterdir():
        users = {nb for nb, entries in MANIFEST.items()
                 if any(fnmatch.fnmatch(path.name, _pattern(name)) for name, _, _ in entries)}
        if users and users <= chosen:
            found.append(path)
    return sorted(found)


def main():
    parser = argparse.ArgumentParser(description="Download the data used by the Euclid Q1 notebooks.")
    parser.add_argument("--list", action="store_true", help="only print what would be downloaded")
    parser.add_argument("--only", nargs="+", choices=sorted(RECIPES), metavar="NB",
                        help="only these notebooks, e.g. --only 00 02")
    parser.add_argument("--outdir", default=str(helpers.DATA_DIR),
                        help=f"where to put the files (default: {helpers.DATA_DIR})")
    parser.add_argument("--force", action="store_true",
                        help="delete existing files of these notebooks and download again "
                             "(files shared with notebooks you did not choose are kept)")
    args = parser.parse_args()

    notebooks = args.only if args.only else sorted(RECIPES)
    if args.list:
        print_list(notebooks)
        return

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
        except Exception as err:
            print(f"notebook {nb}: FAILED: {err}")
            failed.append(nb)

    files = sorted(p for p in outdir.iterdir() if not (p.name.endswith(".part") or p.name.startswith("tmp_")))
    new = [p for p in files if p.name not in before]
    total_mb = sum(p.stat().st_size for p in files) / 1e6
    new_mb = sum(p.stat().st_size for p in new) / 1e6
    print(f"\nsummary: {len(new)} new files ({new_mb:.1f} MB); "
          f"{len(files)} files ({total_mb:.1f} MB) now in {outdir}")
    if failed:
        print(f"these notebooks did not finish: {', '.join(failed)}. Run the script again later; "
              "files already downloaded are kept.")
        sys.exit(1)


if __name__ == "__main__":
    main()
