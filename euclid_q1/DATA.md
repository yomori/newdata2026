# Euclid Q1: data products

Reference page for the Euclid Quick Release 1 (Q1) notebooks in this folder. A short first look at the data is
[00 · What data are there?](00_download_and_data_products.ipynb); this page lists everything in one place.
Facts are taken from the official documentation (linked in each section) or read from the files themselves
(file sizes, HDU layouts, header keywords and column lists were checked on 2026-12-14). Where something could not be verified, this page says so.

## Overview

Euclid is a European Space Agency (ESA) space telescope launched in July 2023. It has a visible camera (VIS, one broad band)
and a near-infrared instrument (NISP) that takes images in three bands and slitless spectra. Q1, released on 19 March 2025,
is one pass (about Wide-Survey depth) over the three Euclid Deep Fields plus a small field in the dark cloud LDN 1641.
It contains calibrated single exposures, raw frames, stacked mosaics with ground-based images on the same grid, catalogues of about
30 million objects with photometric and spectroscopic redshifts, 1D and 2D spectra, and HEALPix maps of depth and coverage.

| fact | value | source |
|---|---|---|
| release date | 19 March 2025 | [ESA Q1 page](https://www.cosmos.esa.int/web/euclid/euclid-q1-overview) |
| version | data set release `Q1_R1` (header keyword `DATASETR`); documentation: Data Product Description v2.0 (data model 10.0.4) | file headers; [DPDD](https://euclid.esac.esa.int/dr/q1/dpdd/) |
| area | 63.1 deg²: EDF-North 22.9, EDF-South 28.1, EDF-Fornax 12.1; plus LDN 1641 | [IRSA Q1 overview](https://irsa.ipac.caltech.edu/data/Euclid/docs/overview_q1.html), [Q1 paper](https://arxiv.org/abs/2503.15302) Table 1 |
| observations | about 7 days; EDF-N 17–19 July 2024, EDF-S 5–8 September 2024 (EDF-F: e.g. 6 August 2024 for observation 3025) | Q1 paper Sects. 3.1 and 10; file headers (`DATE-OBS`) |
| tiles | 352 MER tiles of 32′ × 32′ (19200 × 19200 pixels of 0.1″) | IRSA ObsCore; mosaic headers |
| Euclid bands | VIS $I_E$ 530–920 nm; NISP $Y_E$, $J_E$, $H_E$ within 950–2020 nm; NISP red-grism spectra | [Q1 paper](https://arxiv.org/abs/2503.15302) Sect. 2.2; [NISP paper](https://arxiv.org/abs/2405.13493) |
| ground-based bands | south (DES/DECam): $g, r, i, z$; north (UNIONS): $u, r$ (CFHT MegaCam), $g, z$ (Subaru HSC), $i$ (Pan-STARRS) | Q1 paper Sect. 3.3; SIA tables |
| depth (one tile) | median 5σ depth in a 2″ diameter aperture, tile 102044185 (EDF-F), AB: VIS 25.54; NISP Y 23.90, J 24.03, H 24.01; DECam g 25.80, r 25.30, i 24.65, z 24.03 | VMPZ depth maps (`MEDIAN` keyword) |
| pixel scale | VIS 0.1″, NISP 0.3″ (`PIXSCALE` = 0.299″ in NISP headers); all MER mosaics 0.1″ | [MER mosaic card](https://euclid.esac.esa.int/dr/q1/dpdd/merdpd/dpcards/mer_bksmosaic.html); file headers |
| objects, spectra | about 30 million objects (29,953,430 rows in IRSA's merged catalogue); one 1D spectrum per object with $H_E < 22.5$ (about 4.3 million) | Q1 paper; HATS properties file; [known issues](https://euclid.esac.esa.int/dr/q1/expsup/Ch15.S2.SS1.html) |
| formats | FITS (images, tables, spectra); VOTable from IRSA services; Parquet (IRSA merged catalogue) | files |
| data volume | about 35 TB | IRSA Q1 overview |
| access rights | public, no account needed (IRSA, S3, ESA archive); licence CC BY-NC 3.0 IGO; ESA Datalabs needs an ESA account | [ESA Q1 data access](https://www.cosmos.esa.int/web/euclid/q1-data) |

**Not in Q1:** weak-lensing shape measurements (SHE was not run), Level-3 science products, VIS/NISP stacked frames, EXT (ground-based) single frames,
calibration products, MER detection mosaics, SIR single-exposure spectra, and the MER filter-transmission, layers and bright-star-mask files
(described in the DPDD but not present in the IRSA bucket). Sources: [DPDD, products in the Q1 archive](https://euclid.esac.esa.int/dr/q1/dpdd/sasdataproducts.html), S3 listing.

How the products are made from each other:

```
raw frames (LE1) -> VIS / NISP calibrated exposures -> MER mosaics (+ ground-based EXT images) -> MER catalogue -> PHZ
                                                       -> segmentation map, RMS, flag, PSF, background
                 -> SIR dispersed frames -> SIR 1D spectra (positions from MER) -> SPE redshifts and lines
MER mosaics -> VMPZ HEALPix masks
```

### DR1-Foundation and Q2

* **DR1-Foundation** was released on 12 November 2026: about 1,900 deg² of the Wide Survey plus the Deep Fields, about 13 months of observations,
  reprocessed with newer pipelines. The complete DR1, with galaxy-clustering and weak-lensing products, is scheduled for 16 June 2027.
  DR1 DOI: [10.57780/esa-d079c51](https://doi.org/10.57780/esa-d079c51). Sources: [ESA DR1 page](https://www.cosmos.esa.int/web/euclid/data-release-dr1), [ESA DR1 contents](https://www.cosmos.esa.int/web/euclid/dr1-contents), [IRSA DR1 overview](https://irsa.ipac.caltech.edu/data/Euclid/docs/overview_dr1.html).
* What changes for users of these notebooks: IRSA tables are named `euclid_dr1_*` and are split into wide and deep versions (e.g. `euclid_dr1_mer_catalogue_wide_survey`);
  image collections are `euclid_dr1_wide_DpdMerBksMosaic`, `euclid_dr1_deep_DpdMerBksMosaic`, and new stacked frames `euclid_dr1_DpdVisStackedFrame`, `euclid_dr1_DpdNirStackedFrame` (IRSA collection list, 2026-12-14).
  IRSA states that its DR1 catalogues are being added incrementally. Do not mix Q1 and DR1 measurements of the same objects; object IDs can also change between releases ([MER catalogue card](https://euclid.esac.esa.int/dr/q1/dpdd/merdpd/dpcards/mer_finalcatalog.html)).
* **Q2** (24 June 2026) contains VIS data of the Euclid Galactic Bulge Survey (nine fields, 4.8 deg² near the Galactic centre). Source: [ESA Q2 contents](https://www.cosmos.esa.int/web/euclid/q2-contents).

## Product inventory

`--examples` = the example that `python download_data.py --examples` saves in `data/`. Sizes are for tile 102044185 or observation 3025.

| product | what it is | format | typical size | where to get it | example fetched by `--examples` |
|---|---|---|---|---|---|
| [MER mosaic](#mer-mosaics) | background-subtracted stack of one tile in one band | FITS image, 19200 × 19200 float32 | 1.5 GB | SIA `euclid_DpdMerBksMosaic`; S3 `q1/MER/<tile>/<camera>/` | `hudf_<band>_science_60as.fits.gz` (8 bands) |
| [MER RMS map](#mer-rms-and-flag-maps) | 1σ noise per mosaic pixel | FITS image, float32 | 1.5 GB | as above (`dataproduct_subtype = noise`) | `hudf_VIS_noise_60as.fits.gz` |
| [MER flag map](#mer-rms-and-flag-maps) | bit flags per mosaic pixel | FITS image, int32 | 1.5 GB | as above (file name contains `-FLAG_`) | `hudf_{VIS,H,G}_flag_60as.fits.gz` |
| [MER background model](#mer-background-model) | background subtracted by MER | FITS image, float32 | 1.5 GB | as above (`BGMOD`) | `hudf_VIS_bgmod_60as.fits.gz` |
| [MER PSF files](#mer-psf-files) | PSF stamps on a grid / per catalogue source | FITS image + table | 0.2–1.5 GB | as above (`GRID-PSF`, `CATALOG-PSF`) | `hudf_{VIS,H}_psf_stamps.fits` |
| [MER segmentation map](#mer-segmentation-map) | object ID of every mosaic pixel | FITS image, int64 | 2.9 GB | S3 `q1/MER_SEG/<tile>/` | `hudf_segmap_60as.fits.gz` |
| [MER catalogue](#mer-catalogue) | one row per object: positions, fluxes (µJy), flags | FITS table / TAP | 176 MB per tile | TAP `euclid_q1_mer_catalogue`; S3 `q1/catalogs/MER_FINAL_CATALOG/<tile>/` | `hudf_1arcmin_mer_phz.ecsv` |
| [MER morphology catalogue](#mer-morphology-catalogue) | Sérsic fits, CAS, machine-learning morphology | FITS table / TAP | 39 MB | TAP `euclid_q1_mer_morphology` | `hudf_1arcmin_morphology.ecsv` |
| [MER cutouts catalogue](#mer-cutouts-catalogue) | box corners and size of each object | FITS table / TAP | 18 MB | TAP `euclid_q1_mer_cutouts` | `hudf_1arcmin_cutouts.ecsv` |
| [PHZ photo-z catalogue](#phz-photo-z-catalogue) | photometric redshift, PDF, classification | FITS table / TAP / ESA | 488 MB (with PDFs) | TAP `euclid_q1_phz_photo_z`; ESA `q1.phz_photo_z` (with PDF) | `hudf_1arcmin_mer_phz.ecsv`, `hudf_phz_pdf_esa.fits` |
| [PHZ classification, physical parameters, SEDs](#phz-classification-physical-parameters-and-seds) | class probabilities; stellar mass, SFR; best-fit SEDs; star templates | FITS tables / TAP / ESA | 0.9–152 MB | TAP `euclid_q1_phz_*`; ESA `q1.phz_physical_parameters` | `hudf_1arcmin_phz_classification.ecsv`, `hudf_1arcmin_physparam_esa.fits`, `hudf_galaxy_sed.ecsv`, `hudf_1arcmin_{star_sed,star_template,nir_physparam,qso_physparam}.ecsv` |
| [SPE redshift catalogue](#spe-redshift-catalogue) | spectroscopic redshift solutions, classes, quality flags | FITS (5 tables) / TAP | 63 MB | TAP `euclid_q1_spectro_zcatalog_spe_*`; S3 `q1/catalogs/SPE_PF_OUTPUT_CATALOG/<tile>/` | `hudf_1arcmin_spe.ecsv`, `hudf_best_spe_galaxy_candidates.ecsv`, `hudf_1arcmin_spe_{quality,classification,star_candidates}.ecsv`, `hudf_best_spe_qso_candidates.ecsv`, `hudf_best_spe_pdf_esa.fits` |
| [SPE lines and models catalogues](#spe-lines-and-models-catalogues) | line fluxes, indices; model parameters; line list | FITS (4 + 4 tables) / TAP / ESA | 92–115 MB | TAP `euclid_q1_spe_lines_*`, `euclid_q1_spectro_model_catalog_*` | `hudf_best_spe_{lines,atomic_indices,molecular_indices,continuum_features}.ecsv`, `euclid_q1_spe_line_list.ecsv`, `hudf_best_spe_galaxy_models_esa.fits` |
| [SIR 1D spectra](#sir-1d-spectra) | combined 1D spectrum of each object | FITS (many HDUs, ≤ 1000 spectra per file); VOTable from IRSA | 4–95 MB per file | S3 `q1/SIR/<tile>/`; IRSA spectrum service; association table | `spectrum_<object_id>.xml`, `hudf_1arcmin_spectra_files.ecsv`, `EUC_SIR_W-COMBSPEC_102044185_2024-11-05T175031.462536Z.fits` |
| [SIR science frames](#sir-science-frames) | background-subtracted dispersed NISP exposure | FITS, 16 × (SCI, VAR, DQ) | 0.8 GB | S3 `q1/SIR/<obs>/` | `hudf_sir_frame_piece.fits` |
| [VIS calibrated frames](#vis-calibrated-frames) | one VIS exposure, 144 quadrants × (SCI, RMS, FLG) + background, weight, PSF | FITS | 7.3 GB (+2.4 + 2.4 GB) | SIA `euclid_DpdVisCalibratedQuadFrame`; S3 `q1/VIS/<obs>/` | `hudf_euclid_DpdVisCalibratedQuadFrame.ecsv`, `hudf_VIS_calframe_20as.fits` |
| [NISP calibrated frames](#nisp-calibrated-frames) | one NISP exposure, 16 detectors × (SCI, RMS, DQ) + background, PSF | FITS | 0.8 GB | SIA `euclid_DpdNirCalibratedFrame`; S3 `q1/NIR/<obs>/` | `hudf_euclid_DpdNirCalibratedFrame.ecsv`, `hudf_H_calframe_20as.fits`, `EUC_NIR_W-CAL-PSF-I_H-3025-0_20241001T144704.104091Z.fits` |
| [Per-exposure catalogues](#per-exposure-catalogues) | source lists of single exposures | FITS (LDAC tables) | 6–300 MB | S3 `q1/catalogs/{VIS,NIR}_CAL_CATALOG/<obs>/` | `obs3025_nir_calib_cat_H_ext1.fits`, `obs3025_vis_cal_cat_ext2.fits` |
| [Raw frames](#raw-level-1-frames) | unprocessed detector readouts | FITS, int16 | 0.2 GB (NISP), 1.3 GB (VIS) | S3 `q1/RAW/<obs>/` | `hudf_VIS_raw_piece.fits` |
| [VMPZ HEALPix masks](#vmpz-healpix-masks) | footprint, coverage, bit mask, depth, info maps per tile and band | FITS partial HEALPix tables | 0.24–0.32 MB | S3 `q1/VMPZ/<type>/<tile>/`; ESA `q1.vmpz_*` | `vmpz_102044185_index.ecsv`, 8 depth maps, 5 other `EUC_LE3_VMPZ-ID_*.fits` |
| [MOC coverage maps](#moc-coverage-maps) | sky coverage as HEALPix cells | FITS (MOC) | 75 kB | S3 `q1/MOC/`; CDS | `euclid_q1.moc.fits`, `euclid_q1_vis_moc.fits` |
| [IRSA merged-objects catalogue (HATS)](#irsa-merged-objects-catalogue-hats) | 14 MER/PHZ/SPE tables joined, one row per object | Parquet (HATS) | large | S3 `contributed/q1/merged_objects/hats/` | `euclid_q1_hats.properties`, `euclid_q1_hats_columns.ecsv`, `euclid_q1_hats_skymap.fits`, `euclid_q1_hats_partition_info.csv` |
| [Archive metadata](#access-routes) | tile centres, table and column lists, collections | TAP / ECSV | small | IRSA TAP, ESA TAP | `euclid_q1_tiles.ecsv`, `irsa_tap_euclid_tables.ecsv`, `euclid_q1_tap_columns.ecsv`, `irsa_euclid_collections.ecsv`, `esa_archive_q1_tables.ecsv`, `s3_listing_*.ecsv` |

## Products

Code snippets assume they run in this folder after `import numpy as np`, `import astropy.units as u`, `from astropy.io import fits`, `from astropy.table import Table`, `from astropy.coordinates import SkyCoord`, `import helpers`, `target = SkyCoord(53.1625, -27.7914, unit="deg")` and `images = helpers.find_mer_images(target, "hudf")`.

### Tiles and IDs

* MER products are made per **tile**. Q1 has 352 tiles (IRSA ObsCore rows for the VIS mosaics; 352 tile folders in `q1/MER/`). Each mosaic is 19200 × 19200 pixels of 0.1″ = 32′ (file headers). The DPDD gives 32′ for WIDE and 17′ for DEEP tiles; the Q1 mosaics checked here are 32′.
* Tiles overlap. The catalogue holds only objects in the tile's core area, so there are no duplicates between tiles ([MER catalogue card](https://euclid.esac.esa.int/dr/q1/dpdd/merdpd/dpcards/mer_finalcatalog.html)).
* Single exposures and raw frames are organised by **observation ID** (`OBS_ID` header keyword; e.g. 3025). `euclid.tileid_association_q1` links tiles and observations.

| ID | definition | source |
|---|---|---|
| `object_id` | sign(Dec) × (int(RA × 10⁷) × 10⁹ + int(\|Dec\| × 10⁷)); negative in the south; can change between releases | MER catalogue card |
| `segmentation_map_id` | tile index × 10⁶ + detection number; −1 outside the tile core | MER segmentation map card |
| tile of an object | floor(`segmentation_map_id` / 10⁶), or the IRSA column `tileid` | MER catalogue card; IRSA TAP |
| tile ID itself | 9-digit number, e.g. 102044185; the Q1 documentation does not explain how the number is built | – |

### File names

Pieces are separated by `_` and `-`. Fields were checked against the headers of the files named here; fields marked "not documented" are not explained in the Q1 documentation.

| product | pattern | example | notes |
|---|---|---|---|
| MER images | `EUC_MER_<type>-<camera>-<band>_TILE<tile>-<code>_<YYYYMMDDThhmmss.ffffff>Z_<version>.fits` | `EUC_MER_BGSUB-MOSAIC-NIR-H_TILE102044185-6B9B58_20241021T005749.001964Z_00.00.fits` | type: `BGSUB-MOSAIC`, `MOSAIC-…-RMS`, `MOSAIC-…-FLAG`, `BGMOD`, `GRID-PSF`, `CATALOG-PSF`; camera-band: `VIS`, `NIR-Y/J/H`, `DES-G/R/I/Z` (south), `CFIS-U/R`, `WISHES-G/Z`, `PANSTARRS-I` (north); `<code>` = short code (not documented); time = processing time (`DATE` keyword is on the same day) |
| MER segmentation map | `EUC_MER_FINAL-SEGMAP_TILE<tile>-<code>_<time>Z_00.00.fits` | `EUC_MER_FINAL-SEGMAP_TILE102044185-DC6753_20241023T110743.388404Z_00.00.fits` | |
| MER catalogues | `EUC_MER_FINAL-{CAT,MORPH-CAT,CUTOUTS-CAT}_TILE<tile>-<code>_<time>Z_00.00.fits` | `EUC_MER_FINAL-CAT_TILE102044185-CE7A67_20241023T213359.137312Z_00.00.fits` | |
| PHZ catalogues | `EUC_PHZ_<type>__<time>Z_00.00.fits` | `EUC_PHZ_PHZCAT__20241120T053112.756732Z_00.00.fits` | no tile in the name: the tile is the folder name; types `PHZCAT`, `GALAXYSED`, `STARSED` (`PHZ_PF_OUTPUT_CATALOG/`) and `CLASSCAT`, `PHYSPARAM`, `PHYSPARAMNIR`, `PHYSPARAMQSO`, `STARCLASS` (`PHZ_PF_OUTPUT_FOR_L3/`) |
| SPE catalogues | `EUC_SPE_WIDE-CAT-{Z,LIN,MOD}-<tile>_<instance>_<time>Z_<version>.fits` | `EUC_SPE_WIDE-CAT-Z-102044185_N_20241107T182305.192025Z_00.00.fits` | pattern from the [SPE card](https://euclid.esac.esa.int/dr/q1/dpdd/spedpd/dpcards/spe_spepfoutputcatalog.html) |
| SIR 1D spectra | `EUC_SIR_W-COMBSPEC_<tile>_<YYYY-MM-DDThh:mm:ss.ffffff>Z.fits` | `EUC_SIR_W-COMBSPEC_102044185_2024-11-05T17:50:31.462536Z.fits` | the `:` are removed from local copies (Windows forbids them) |
| SIR science frames | `EUC_SIR_W-SCIFRM_BKGSUB_<obs>_<pointing>_<dither>_<grism>_<tilt>_<time>Z.fits` | `EUC_SIR_W-SCIFRM_BKGSUB_3025_13387_0_RGS000_0_2024-11-01T12:39:27.138521Z.fits` | header: `OBS_ID` 3025, `PTGID` 13387, `DITHOBS` 0, `GWA_POS` RGS000, `GWA_TILT` 0 |
| VIS exposures | `EUC_VIS_SWL-{DET,BKG,WGT,CAT}-<obs, 6 digits>-<dither>-<exposure>-0000000__<time>Z.fits` | `EUC_VIS_SWL-DET-003025-01-1-0000000__20241017T053238.077720Z.fits` | header: `OBS_ID` 3025, `DITHOBS` 1, `EXPNUM` 1; exposure 2 = short exposure (89.5 s instead of 560.5 s); `GRD-PSF` files have a generic name |
| NISP exposures | `EUC_NIR_W-CAL-{IMAGE,IMAGE-BKG,PSF-I,PSF-M}_<band>-<obs>-<dither>_<time>Z.fits` (`.psf` for PSF-M) | `EUC_NIR_W-CAL-IMAGE_H-3025-0_20241001T144602.079553Z.fits` | header: `FILTER` H, `OBS_ID` 3025, `DITHOBS` 0 |
| NISP catalogues | `EUC_NIR_W-CALIB-CAT_<obs>-<band>-<dither>_<time>Z.fits` | `EUC_NIR_W-CALIB-CAT_3025-H-0_20241001T145742.307585Z.fits` | |
| raw frames | `EUC_LE1_{VIS,NISP}-<obs, 5 digits>-1-D_<time>Z_<nn>_<nn>_<nn>.<nn>.fits` | `EUC_LE1_VIS-03025-1-D_20240806T093256.000000Z_01_01_01.00.fits` | time = within seconds of `DATE-OBS`; `1-D` and the last numbers are not documented |
| VMPZ masks | `EUC_LE3_VMPZ-ID_HP<type>-<tile>_<time>Z_<software version>.fits` | `EUC_LE3_VMPZ-ID_HPDEPTHMAP-102044185_20241120T165109.998230Z_0.11.fits` | type: `BITMASK`, `COVERAGE`, `DEPTHMAP`, `FOOTPRINTMASK`, or an info map (`PSF`, `NOISE`, `EXPOSURES`, `ZODIACALLIGHT`, `GALACTICEXTINCTION`, `SAA`, `AA`, `BA`, `TILE`); the band is only in the header (`FILTER`) |

### MER mosaics

* **What:** all VIS, NISP and ground-based (EXT) images overlapping a tile, resampled to a common 0.1″ grid, stacked, and background-subtracted ([MER mosaic card](https://euclid.esac.esa.int/dr/q1/dpdd/merdpd/dpcards/mer_bksmosaic.html)).
* **How made:** the VIS and NISP pipelines' background models are subtracted before stacking; MER then subtracts a second background (the `BGMOD` file). The mosaic header records the stacking software (`SOFTNAME` = CT_SWarp, `COMBINET` = MEDIAN, `RESAMPT1` = BILINEAR).
* **Structure:** one primary HDU, 19200 × 19200 float32, TAN projection, ICRS.
* **Units:** VIS ADU/s, NISP electrons, EXT arbitrary units. Convert with $m_{AB} = -2.5\log_{10}(\mathrm{value}) + \mathrm{MAGZERO}$. `MAGZERO` in tile 102044185: VIS 24.6; NISP Y 29.8, J 30.0, H 29.9; DECam g, r, i, z 30.0.

| keyword | meaning (file comment) |
|---|---|
| `FILTER` | filter name, e.g. `VIS`, `NIR_H`, `DECAM_g` |
| `MAGZERO` | AB zero point |
| `CTYPE1/2`, `CRVAL1/2`, `CRPIX1/2`, `CD1_1` … | WCS (TAN; pixel 0.1″) |
| `RADESYS`, `EQUINOX` | ICRS, 2000 |
| `DATASETR` | data set release (`Q1_R1`) |
| `PIPDEFID`, `PSWREL`, `SOFTNAME`, `SOFTVERS` | pipeline and software versions |

```python
path = helpers.mer_cutout(target, "VIS", 60 * u.arcsec, "hudf", images)
data, header = helpers.read_image(path)
mag = -2.5 * np.log10(data.sum()) + header["MAGZERO"]
```

Caveats: low-surface-brightness features are mostly removed at the MER stage (Q1 known issues); NISP persistence streaks remain in the mosaics; the northern fields use different ground-based cameras.

### MER RMS and flag maps

* **RMS:** 1σ noise per pixel, same units as the image. VIS and NISP RMS include source photon noise; the EXT RMS does not (MER card; known issue 15.2.3.5).
* **Flags:** integer bit flags propagated from the input frames with a bitwise OR, so the meaning depends on the camera ([MER mosaic card](https://euclid.esac.esa.int/dr/q1/dpdd/merdpd/dpcards/mer_bksmosaic.html)).

```python
rms, _ = helpers.read_image(helpers.mer_cutout(target, "VIS", 60 * u.arcsec, "hudf", images, kind="noise"))
flag, _ = helpers.read_image(helpers.mer_cutout(target, "VIS", 60 * u.arcsec, "hudf", images, kind="flag"))
invalid = flag.astype(np.int64) % 2 == 1                    # VIS bit 0 = INVALID
helpers.bits_present(flag, helpers.VIS_FLAG_BITS)            # which bits occur, with names
```

#### MER flag bits

VIS flag bits ([VIS flag document](https://euclid.esac.esa.int/dr/q1/dpdd/_downloads/853cef7b4793c838c2ade9538bd55392/VIS_Flags.pdf), 2024-04-10). "Invalid" bits are combined into bit 0; any odd flag value means invalid.

| bit | value | name | invalid | meaning |
|---|---|---|---|---|
| 0 | 1 | INVALID | – | combination of the invalid bits; do not use |
| 1 | 2 | HOT | yes | hot pixel |
| 2 | 4 | COLD | yes | cold (unresponsive) pixel |
| 3 | 8 | SAT | yes | saturated |
| 4 | 16 | COSMIC | yes | cosmic ray |
| 5 | 32 | GHOST | yes | optical ghost |
| 6 | 64 | QUADEDGE | no | near a quadrant edge |
| 7 | 128 | BAD_COLUMN | yes | part of a bad column |
| 8 | 256 | BAD_CLUSTER | yes | neighbour of hot/cold pixels |
| 9 | 512 | CR_REGION | yes | region with too many cosmic rays |
| 12 | 4096 | OVRCOL | yes | next to a saturated pixel in the column |
| 15 | 32768 | CHARINJ | yes | charge-injection line |
| 17 | 131072 | SATXTALKGHOST | yes | crosstalk from a saturated pixel |
| 18 | 262144 | STARSIGNAL | no | light from a Gaia star |
| 21 | 2097152 | ADCMAX | yes | raw value at the ADC maximum (65535) |
| 22 | 4194304 | NO_DATA | yes | no data |
| 23 | 8388608 | STITCHBLOCK | no | detector stitch-block boundary (pixel size may differ) |
| 24 | 16777216 | OBJECTS | no | an object was detected here |

The same document's example output also lists bits 19 (SATURATEDSTAR) and 20 (CTICORRECTION) without describing them.

NISP flag bits ([NIR calibrated frame card](https://euclid.esac.esa.int/dr/q1/dpdd/nirdpd/dpcards/nir_calibratedframe.html), figure "NIR Data Quality Bit value"):

| bit | name | invalid | meaning | bit | name | invalid | meaning |
|---|---|---|---|---|---|---|---|
| 0 | INVALID | – | do not use | 13 | PERSIST | no | persistence |
| 1 | OBMASK | no | on-board flag | 14 | PERMODFAIL | no | persistence model failed |
| 2 | DISCONNECTED | yes | disconnected pixel | 15 | DARKNODET | no | dark current not detected |
| 3 | ZEROQE | yes | zero QE | 16 | COSMIC | yes | cosmic ray |
| 4 | BADBASE | yes | high or low baseline | 17 | FLATLH | no | flat too low or high |
| 5 | LOWQE | no | low QE | 18 | GHOST | no | ghost |
| 6 | SUPERQE | yes | QE > 110% | 19 | SCATTER | no | scattered light |
| 7 | HOT | no | hot pixel | 20 | MOVING | no | moving object |
| 8 | RTN | yes | random telegraph noise | 21 | TRANS | no | transient |
| 9 | SNOWBALL | yes | energetic charge deposit | 22 | CROSSTALK | no | crosstalk |
| 10 | SATUR | yes | saturated | 23 | FLOWER | yes | "flower" pixel in the master flat |
| 11 | NLINEAR | no | outside the linearity limits | 24 | VIGNET | no | vignetting |
| 12 | NLMODFAIL | yes | non-linearity model failed | | | | |

EXT (ground-based) flag bits are not documented in the Q1 DPDD ("There are no EXT products distributed in Q1").

### MER background model

`BGMOD` files hold the background that MER subtracted from the mosaic (one primary HDU, 19200 × 19200 float32, same units as the image). It cannot be used to restore the VIS/NISP pipeline backgrounds, which are not propagated ([MER card](https://euclid.esac.esa.int/dr/q1/dpdd/merdpd/dpcards/mer_bksmosaic.html)).

```python
bg, header = helpers.read_image(helpers.mer_aux_cutout(target, "VIS", 60 * u.arcsec, "hudf", images, "BGMOD"))
```

### MER PSF files

| file | HDU 1 | HDU 2 | example sizes (tile 102044185) |
|---|---|---|---|
| `GRID-PSF` (Euclid bands only) | `PSF image`: stamps on a regular grid, same 19200 × 19200 grid and WCS as the mosaic | `Stamps information`: `x`, `y` (mosaic pixels), `FWHM` (″) | VIS 25,590 stamps of 21 × 21 pixels; H 25,509 of 33 × 33 |
| `CATALOG-PSF` | `PSF image`: one stamp per catalogue source, packed | `Stamps information`: `x_center`, `y_center` (in the stamp image), `x`, `y` (mosaic), `RA`, `Dec` (deg), `FWHM` (″) | VIS 104,417 stamps (6804 × 6804 image); H 98,130; DECam g 16,602 (49 × 49, float64) |

Header: `STMPSIZE` = stamp size in pixels; `FWHM` = FWHM of the central stamp. The table's `x`, `y` count pixels from 1 (FITS convention): a stamp cut around (`x` − 1, `y` − 1) in 0-based array indices has its peak in the centre (checked for one VIS and one H stamp).

```python
with fits.open(helpers.mer_psf_stamps(target, "VIS", "hudf", images)) as f:   # about 10 MB read from the cloud
    stamp = f["CATALOG_PSF_STAMP"].data                                         # 21 x 21 pixels of 0.1 arcsec
    fwhm = f["CATALOG_PSF_INFO"].data["FWHM"][0]                                # arcsec
```

### MER segmentation map

Each pixel holds the `segmentation_map_id` of the object it belongs to (0 = sky). VIS detections have priority over NIR-only ones. One primary HDU, 19200 × 19200 int64, 2.9 GB. Header keywords include the WCS and `NIR_OFF` (offset of NIR-detected IDs) ([segmentation map card](https://euclid.esac.esa.int/dr/q1/dpdd/merdpd/dpcards/mer_segmentationmap.html)).

```python
seg, _ = helpers.read_image(helpers.segmap_cutout(target, 60 * u.arcsec, "hudf", images))
pixels_of_object = seg == row["segmentation_map_id"]
```

### MER catalogue

* **What:** one row per object detected in VIS or in a stack of the three NISP bands, with forced photometry in all bands ([MER catalogue card](https://euclid.esac.esa.int/dr/q1/dpdd/merdpd/dpcards/mer_finalcatalog.html), [photometry cookbook](https://euclid.esac.esa.int/dr/q1/dpdd/merdpd/merphotometrycookbook.html)).
* **File:** `EUC_MER_FINAL-CAT_…fits`, HDU 1 `EUC_MER__FINAL_CATALOG` (92,608 rows × 469 columns for tile 102044185; every column has a `TUNIT`). The IRSA table has 477 columns (8 added by IRSA, see below).
* **Fluxes:** all in µJy; $m_{AB} = -2.5\log_{10}F + 23.9$. `flux_detection_total` = Kron flux in the detection image (VIS, or the NIR stack if `vis_det` = 0); `flux_<band>_templfit` = template fitting (TPHOT; best for colours and for EXT totals); `flux_<band>_<n>fwhm_aper` = apertures of n × `fwhm` on PSF-matched images; `flux_<band>_sersic` = Sérsic model.

`det_quality_flag` bits (photometry cookbook); `flag_<band>` uses bits 0–3 only:

| bit | value | meaning |
|---|---|---|
| 0 | 1 | contaminated by close neighbours or has bad pixels |
| 1 | 2 | blended with another source (`parent_id` ≠ −1) |
| 2 | 4 | saturated |
| 3 | 8 | close to a border |
| 7 | 128 | inside the VIS bright-star mask |
| 8 | 256 | inside the NIR bright-star mask |
| 9 | 512 | inside an extended-object area |
| 10 | 1024 | skipped by the deblending (too large) |

Columns of `euclid_q1_mer_catalogue` at IRSA (477 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| group | column (pattern) | n | unit | description |
|---|---|---|---|---|
| id & position | `tileid` | 1 |  | Euclid Tile ID |
| id & position | `object_id` | 1 |  | Euclid unique source identifier |
| id & position | `ra` | 1 | deg | Source barycenter RA coordinate (SExtractor ALPHA_J2000) decimal degrees |
| id & position | `dec` | 1 | deg | Source barycenter DEC coordinate (SExtractor DELTA_J2000) decimal degrees |
| id & position | `right_ascension_psf_fitting` | 1 | deg | Source RA coordinate derived by the PSF-fitting photometry method |
| id & position | `declination_psf_fitting` | 1 | deg | Source DEC coordinate derived by the PSF-fitting photometry method |
| id & position | `segmentation_map_id` | 1 |  | Source ID in the associated segmentation map |
| detection | `kron_radius_err` | 1 | pix | Error on the major semi-axis (in pixels) of the elliptical aperture used for total (Kron) aperture photometry on the detection image |
| detection | `fluxerr_detection_total` | 1 | uJy | VIS or NIR stack band source total flux error (Kron aperture) |
| detection | `mag_stargal_sep` | 1 | mag | Magnitude used to compute POINT_LIKE_PROB |
| detection | `mu_max` | 1 | mag/arcsec**2 | Peak surface brightness above the background in the detection band (directly from SExtractor) |
| detection | `mumax_minus_mag` | 1 | mag/arcsec**2 | The difference between MU_MAX and MAG_STARGAL_SEP, valid even for NIR-only sources |
| detection | `segmentation_area` | 1 | pix | Isophotal area of the source above the analysis threshold (SExtractor ISOAREA_IMAGE) |
| detection | `kron_radius` | 1 | pix | Major semi-axis (in pixels) of the elliptical aperture used for total (Kron) aperture photometry on the detection image |
| detection | `vis_det` | 1 |  | Flag to indicate if the source is detected in the VIS mosaic (1) or is only detected in the NIR mosaic (0) |
| detection | `flux_segmentation` | 1 | uJy | VIS or NIR stack band source segmented area flux |
| detection | `fluxerr_segmentation` | 1 | uJy | VIS or NIR stack band source segmented area flux error |
| detection | `flux_detection_total` | 1 | uJy | VIS or NIR stack band source total flux (Kron aperture) |
| aperture photometry | `fluxerr_<band>_<n>fwhm_aper` | 88 | uJy | (band) source aperture photometry flux (n = 1-4 FWHM diameter) on PSF-matched images error |
| aperture photometry | `fwhm` | 1 | arcsec | FWHM (in arcsec) used in a-phot to compute colors. A-phot fluxes are computed within apertures that are multiples (1, 2, 3, 4 times) of this FWHM |
| aperture photometry | `flux_<band>_<n>fwhm_aper` | 88 | uJy | (band) source aperture photometry flux (n = 1-4 FWHM diameter) on PSF-matched images |
| template-fit photometry | `flux_<band>_templfit` | 20 | uJy | (band) source template fitting flux (TPHOT measurement) |
| template-fit photometry | `fluxerr_<band>_templfit` | 20 | uJy | (band) source template fitting flux error (TPHOT measurement) |
| template-fit photometry | `flux_vis_to_<band>_templfit` | 20 | uJy | (band) source flux on a VIS image PSF-matched to (band) (TPHOT measurement) |
| template-fit photometry | `fluxerr_vis_to_<band>_templfit` | 20 | uJy | (band) source flux error on a VIS image PSF-matched to (band) (TPHOT measurement) |
| PSF photometry | `flux_vis_psf` | 1 | uJy | VIS band source PSF-fitting photometry flux (TPHOT measurement) |
| PSF photometry | `fluxerr_vis_psf` | 1 | uJy | VIS band source PSF-fitting photometry flux error (TPHOT measurement) |
| Sersic photometry | `flux_<band>_sersic` | 21 | uJy | (band) source flux from the Sersic fit |
| Sersic photometry | `fluxerr_<band>_sersic` | 21 | uJy | (band) source flux error from the Sersic fit |
| Sersic photometry | `flux_<band>_disk_sersic` | 21 | uJy | (band) source flux from the Disk+Sersic fit |
| Sersic photometry | `fluxerr_<band>_disk_sersic` | 21 | uJy | (band) source flux error from the Disk+Sersic fit |
| Sersic photometry | `sersic_fract_<band>_disk_sersic` | 21 |  | (band) Sersic fraction |
| Sersic photometry | `sersic_fract_<band>_disk_sersic_err` | 21 |  | (band) Sersic fraction error |
| shape | `semimajor_axis` | 1 | pix | Semi-major axis of the source (from Asterism) |
| shape | `semimajor_axis_err` | 1 | pix | Semi-major axis error |
| shape | `position_angle` | 1 | deg | Position angle (CCW/x) of the source (SExtractor THETA_IMAGE) range: -90 up to +90 decimal degrees |
| shape | `position_angle_err` | 1 | deg | Position angle error |
| shape | `ellipticity` | 1 |  | A parametrization of how stretched an object is in the detection band, computed from the minor and major axes of the object itself (directly from SExt... |
| shape | `ellipticity_err` | 1 |  | Ellipticity error |
| classification & flags | `flag_<band>` | 22 |  | Objects flag keeping track of the flagged pixels in the (band) flag image |
| classification & flags | `deblended_flag` | 1 |  | Flag marking if the object was originally blended with another one |
| classification & flags | `parent_id` | 1 |  | ID of the parent sources of a deblended object |
| classification & flags | `parent_visnir` | 1 |  | ID of the parent sources of a deblended object |
| classification & flags | `blended_prob` | 1 |  | Probability that the source is blended with another source |
| classification & flags | `she_flag` | 1 |  | Flags for objects SHE might want to remove (eg. bright stars) |
| classification & flags | `variable_flag` | 1 |  | Object variability flag |
| classification & flags | `binary_flag` | 1 |  | Flag for potentially binary stars |
| classification & flags | `point_like_flag` | 1 |  | Point-like flag : flag set to 1 for VIS detections with (DET_QUALITY_FLAG==0) AND (POINT_LIKE_PROBA greater than threshold), otherwise set to NaN |
| classification & flags | `point_like_prob` | 1 |  | Probability between 0 and 1 that the source is point-like (the estimation uses a 'star probability cub' defined in the MDB). Value is set to NaN for ... |
| classification & flags | `extended_flag` | 1 |  | Extended source flag |
| classification & flags | `extended_prob` | 1 |  | Probability between 0 and 1 that the source is extended |
| classification & flags | `spurious_flag` | 1 |  | Spurious source flag |
| classification & flags | `spurious_prob` | 1 |  | Probability between 0 and 1 that the source is spurious |
| classification & flags | `det_quality_flag` | 1 |  | Detection step flags that could indicate the possible corruption of the MAG_STARGAL_SEP values |
| other measurements | `gal_ebv` | 1 | mag | Estimated galactic E(B-V) at the source centroid according to the reference Planck map |
| other measurements | `gal_ebv_err` | 1 | mag | Error on galactic E(B-V) according to the reference Planck map |
| other measurements | `gaia_id` | 1 |  | The associated GAIA source id |
| other measurements | `gaia_match_quality` | 1 |  | The quality of the GAIA match |
| other measurements | `avg_trans_wave_<band>` | 21 | Angstrom | Average filter transmission curve wavelength for the (band) |
| added by IRSA | `x` | 1 |  | Unit sphere (x,y,z) position x value |
| added by IRSA | `y` | 1 |  | Unit sphere (x,y,z) position y value |
| added by IRSA | `z` | 1 |  | Unit sphere (x,y,z) position z value |
| added by IRSA | `spt_ind` | 1 |  | Spatial (x,y,z) index key |
| added by IRSA | `htm20` | 1 |  | HTM spatial (x,y,z) index key |
| added by IRSA | `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |
| added by IRSA | `has_spectrum` | 1 |  | Flag indicating whether a combined 1-d spectrum exists for this object (1 = spectrum exists) |

```python
cat = helpers.mer_phz_cone(target, 1 * u.arcmin, "hudf_1arcmin")      # TAP query, saved as ECSV
good = (cat["spurious_prob"] < 0.1) & (cat["det_quality_flag"] == 0)
mag_h = helpers.ujy_to_abmag(cat["flux_h_templfit"])
```

Caveats (MER release notes, [Ch. 15.2.3](https://euclid.esac.esa.int/dr/q1/expsup/Ch15.S2.SS3.html)): flux offsets against Gaia of about −7% (VIS), −10% (Pan-STARRS i), −2% (DES g, r, i, z); TEMPLFIT/SERSIC fainter than APER by 4–7% for bright stars in NIR bands; EXT errors miss source photon noise; APER errors wrong in low-coverage regions; `FLUXERR_VIS_TO_<band>_TEMPLFIT` equals the flux for Y, J, H (bug; use the `FLUX_` column); Sérsic fits unreliable for 10 large galaxies (e.g. NGC 6505); NIR persistence can create false detections; some DECam fluxes of bright cluster galaxies affected by wrong flags.

### MER morphology catalogue

HDU 1 `EUC_MER__FINAL_MORPHOLOGY_CATALOG` (104 columns; 105 at IRSA). Sérsic fits (`sersic_*`), bulge+disk fits (`disk_sersic_*`), CAS parameters (`concentration`, `asymmetry`, `smoothness`), Gini, M20, and machine-learning classifications such as `has_spiral_arms_yes`, `etg_or_ltg`, `t_type` ([morphology cookbook](https://euclid.esac.esa.int/dr/q1/dpdd/merdpd/mermorphologycookbook.html)).

Columns of `euclid_q1_mer_morphology` at IRSA (105 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Euclid unique source identifier |
| `concentration` | 1 |  | This parameter, simply referred to as the concentration, is defined as the logarithm of the ratio between circular radii containing 80% and 20% of the... |
| `concentration_err` | 1 |  | Concentratrion error |
| `asymmetry` | 1 |  | The asymmetry quantifies the degree to which the galaxy flux is rotationally symmetric. It is obtained by subtracting from the original image, the fli... |
| `asymmetry_err` | 1 |  | Asymmetry error |
| `smoothness` | 1 |  | The smoothness quantifies the degree of small-scale structure of the galaxy. The image is smoothed with a box of width 0.25 rp and then subtracted fro... |
| `smoothness_err` | 1 |  | Smoothness error |
| `gini` | 1 |  | It is a statistic parameter based on the Lorentz curve that presents the cumulative distribution function of galaxy's pixel i values |
| `gini_err` | 1 |  | GINI error |
| `moment_20` | 1 |  | It is defined as a normalized second-order moment of the 20% brightest pixels of the galaxy. This parameter can trace the spatial distribution of any ... |
| `moment_20_err` | 1 |  | Moment of light error |
| `sersic_visnir_reduced_chi2` | 1 |  | Chi-square value from the VISNIR fit |
| `sersic_visnir_iterations` | 1 |  | Number of iterations from the VISNIR fit |
| `sersic_visnir_flags` | 1 |  | Flags from the VISNIR fit |
| `sersic_visnir_duration` | 1 | s | Duration of the VISNIR fit |
| `sersic_sersic_vis_radius` | 1 | arcsec | The VIS Sersic radius |
| `sersic_sersic_vis_radius_err` | 1 | arcsec | Error of the the VIS Sersic radius |
| `sersic_sersic_vis_axis_ratio` | 1 |  | VIS Axis ratio of the Sersic |
| `sersic_sersic_vis_axis_ratio_err` | 1 |  | Error of the VIS axis ratio |
| `sersic_sersic_vis_index` | 1 |  | VIS Sersic index |
| `sersic_sersic_vis_index_err` | 1 |  | Error of the VIS Sersic index |
| `sersic_sersic_nir_radius` | 1 | arcsec | The NIR Sersic radius |
| `sersic_sersic_nir_radius_err` | 1 | arcsec | Error of the the NIR Sersic radius |
| `sersic_sersic_nir_axis_ratio` | 1 |  | NIR Axis ratio of the Sersic |
| `sersic_sersic_nir_axis_ratio_err` | 1 |  | Error of the NIR axis ratio |
| `sersic_sersic_nir_index` | 1 |  | NIR Sersic index |
| `sersic_sersic_nir_index_err` | 1 |  | Error of the NIR Sersic index |
| `sersic_angle` | 1 | deg | Position angle of the VISNIR Sersic |
| `sersic_angle_err` | 1 | deg | Position angle error of the VISNIR Sersic |
| `sersic_ext_reduced_chi2` | 1 |  | Chi-square value from the EXT fit |
| `sersic_ext_iterations` | 1 |  | Number of iterations from the EXT fit |
| `sersic_ext_flags` | 1 |  | Flags from the EXT fit |
| `sersic_ext_duration` | 1 | s | Duration of the EXT fit |
| `disk_sersic_reduced_chi2` | 1 |  | Chi-square value from the fit |
| `disk_sersic_iterations` | 1 |  | Number of iterations from the fit |
| `disk_sersic_flags` | 1 |  | Flags from the fit |
| `disk_sersic_duration` | 1 | s | Duration of the fit |
| `disk_sersic_sersic_radius` | 1 | arcsec | The Sersic radius |
| `disk_sersic_sersic_radius_err` | 1 | arcsec | Error of the Sersic radius |
| `disk_sersic_sersic_axis_ratio` | 1 |  | Axis ratio of the Sersic |
| `disk_sersic_sersic_axis_ratio_err` | 1 |  | Error of the sersic axis ratio |
| `disk_sersic_sersic_index` | 1 |  | Sersic index |
| `disk_sersic_sersic_index_err` | 1 |  | Error of the Sersic index |
| `disk_sersic_disk_radius` | 1 | arcsec | Disk radius of the fit |
| `disk_sersic_disk_radius_err` | 1 | arcsec | Error of the disk radius |
| `disk_sersic_disk_axis_ratio` | 1 |  | Axis ratio of the disk |
| `disk_sersic_disk_axis_ratio_err` | 1 |  | Error of the disk axis ratio |
| `disk_sersic_angle` | 1 | deg | Position angle of Disk/Sersic |
| `disk_sersic_angle_err` | 1 | deg | Position angle error of tDisk/Sersic |
| `bar_no` | 1 |  | Dirichlet param. of question 'Does the galaxy have a bar, and if so, how strong?' Having response 'No bar' |
| `bar_strong` | 1 |  | Dirichlet param. of question 'Does the galaxy have a bar, and if so, how strong?' having response 'Strong' |
| `bar_weak` | 1 |  | Dirichlet param. of question 'Does the galaxy have a bar, and if so, how strong?' having response 'Weak' |
| `bulge_size_dominant` | 1 |  | Dirichlet param. of question 'Does the galaxy have a bulge, and if so, how visually obvious?' having response 'Dominant' |
| `bulge_size_large` | 1 |  | Dirichlet param. of question 'Does the galaxy have a bulge, and if so, how visually obvious?' having response 'Large' |
| `bulge_size_moderate` | 1 |  | Dirichlet param. of question 'Does the galaxy have a bulge, and if so, how visually obvious?' having response 'Moderate' |
| `bulge_size_none` | 1 |  | Dirichlet param. of question 'Does the galaxy have a bulge, and if so, how visually obvious?' having response 'None' |
| `bulge_size_small` | 1 |  | Dirichlet param. of question 'Does the galaxy have a bulge, and if so, how visually obvious?' having response 'Small' |
| `clump_count_any_threshold` | 1 |  | Number of clumps detected before applying confidence threshold |
| `clump_count_above_threshold` | 1 |  | Number of clumps detected after applying confidence threshold |
| `clump_count_unusual_any_threshold` | 1 |  | Number of 'unusual' (e.g. color, shape) clumps detected before applying confidence threshold |
| `clump_count_unusual_above_threshold` | 1 |  | Number of 'unusual' (e.g. color, shape) clumps detected after applying confidence threshold |
| `disk_edge_on_no` | 1 |  | Dirichlet param. of question 'Does the galaxy appear to be an edge-on-disk?' having response 'Not edge-on-disk' |
| `disk_edge_on_yes` | 1 |  | Dirichlet param. of question 'Does the galaxy appear to be an edge-on-disk?' having response 'Yes, edge-on-disk' |
| `edge_on_bulge_boxy` | 1 |  | Dirichlet param. of question 'What shape is the bulge in the edge-on disk' having response 'Boxy' |
| `edge_on_bulge_none` | 1 |  | Dirichlet param. of question 'What shape is the bulge in the edge-on disk' having response 'No bulge' |
| `edge_on_bulge_rounded` | 1 |  | Dirichlet param. of question 'What shape is the bulge in the edge-on disk' having response 'Rounded' |
| `lopsided_no` | 1 |  | Dirichlet param. of question 'Is the galaxy lopsided?' having response 'No' |
| `lopsided_yes` | 1 |  | Dirichlet param. of question 'Is the galaxy lopsided?' having response 'Yes' |
| `has_spiral_arms_no` | 1 |  | Dirichlet param. of question 'Does the galaxy have spiral arms?' having response 'No' |
| `has_spiral_arms_yes` | 1 |  | Dirichlet param. of question 'Does the galaxy have spiral arms?' having response 'Yes' |
| `how_rounded_cigar_shaped` | 1 |  | Dirichlet param. of question 'Given the galaxy is visually smooth, how round is it?' having response 'Cigar-shaped' |
| `how_rounded_completely` | 1 |  | Dirichlet param. of question 'Given the galaxy is visually smooth, how round is it?' having response 'Completely' |
| `how_rounded_in_between` | 1 |  | Dirichlet param. of question 'Given the galaxy is visually smooth, how round is it?' having response 'In-between' |
| `merging_major_disturbance` | 1 |  | Dirichlet param of question 'Is the galaxy visually disturbed or merging?' having response 'Major disturbance' |
| `merging_merger` | 1 |  | Dirichlet param of question 'Is the galaxy visually disturbed or merging?' having response 'Merger' |
| `merging_minor_disturbance` | 1 |  | Dirichlet param of question 'Is the galaxy visually disturbed or merging?' having response 'Minor disturbance' |
| `merging_none` | 1 |  | Dirichlet param of question 'Is the galaxy visually disturbed or merging?' having response 'None (no)' |
| `smooth_or_featured_artifact_star_zoom` | 1 |  | Dirichlet param. of question 'Is the galaxy smooth, featured/disk, or an artifact?' having response 'Artifact, Star, or Bad Zoom' |
| `smooth_or_featured_featured_or_disk` | 1 |  | Dirichlet param. of question 'Is the galaxy smooth, featured/disk, or an artifact?' having response 'Featured or Disk' |
| `smooth_or_featured_smooth` | 1 |  | Dirichlet param. of question 'Is the galaxy smooth, featured/disk, or an artifact?' having response 'Smooth' |
| `spiral_arm_count_1` | 1 |  | Dirichlet param. of question 'Given the galaxy has spiral arms, how many?' having response '1' |
| `spiral_arm_count_2` | 1 |  | Dirichlet param. of question 'Given the galaxy has spiral arms, how many?' having response '2' |
| `spiral_arm_count_3` | 1 |  | Dirichlet param. of question 'Given the galaxy has spiral arms, how many?' having response '3' |
| `spiral_arm_count_4` | 1 |  | Dirichlet param. of question 'Given the galaxy has spiral arms, how many?' having response '4' |
| `spiral_arm_count_cant_tell` | 1 |  | Dirichlet param. of question 'Given the galaxy has spiral arms, how many?' having response 'Can't tell' |
| `spiral_arm_count_more_than_4` | 1 |  | Dirichlet param. of question 'Given the galaxy has spiral arms, how many?' having response 'More than 4' |
| `spiral_winding_loose` | 1 |  | Dirichlet param. of question 'Given the galaxy has spiral arms, how tightly wound are they?' having response 'Loose' |
| `spiral_winding_medium` | 1 |  | Dirichlet param. of question 'Given the galaxy has spiral arms, how tightly wound are they?' having response 'Medium' |
| `spiral_winding_tight` | 1 |  | Dirichlet param. of question 'Given the galaxy has spiral arms, how tightly wound are they?' having response 'Tight' |
| `dwarf_yes` | 1 |  | Dirichlet param. of question identifying dwarf galaxies (visually, like a 'smudge') having response 'Yes' |
| `dwarf_no` | 1 |  | Dirichlet param. of question identifying dwarf galaxies (visually, like a 'smudge') having response 'No' |
| `peculiar_yes` | 1 |  | Dirichlet param. of question identifying peculiar galaxies (visually, highly disturbed or otherwise unusual, without companion) having response 'Yes' |
| `peculiar_no` | 1 |  | Dirichlet param. of question identifying peculiar galaxies (visually, highly disturbed or otherwise unusual, without companion) having response 'No' |
| `ring_yes` | 1 |  | Dirichlet param. of question 'Does the galaxy have a ring' (intended to include pseudo-ring) having response 'Yes' |
| `ring_no` | 1 |  | Dirichlet param. of question 'Does the galaxy have a ring' (intended to include pseudo-ring) having response 'No' |
| `agn_yes` | 1 |  | Dirichlet param. of question asking if the galaxy has a central PSF-like (very) bright spot, for positive response |
| `agn_no` | 1 |  | Dirichlet param. of question asking if the galaxy has a central PSF-like (very) bright spot, for negative response |
| `etg_or_ltg` | 1 |  | Binary classification between early and late types, from Dominguez Sanchez/2022 |
| `t_type` | 1 |  | T-Type regression model, from Dominguez Sanchez/2022 |
| `major_merger` | 1 |  | The probability of the galaxy classified as a major merger |
| `major_merger_uncertainty` | 1 |  | Uncertainty on the probability of the major merger classification |
| `major_merger_stage` | 1 |  | The most likely merger stage of the major merger |
| `major_merger_stage_probability` | 1 |  | The probability of the most likely merger stage |
| `major_merger_stage_uncertainty` | 1 |  | Uncertainty on the probability of the most likely merger stage |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Caveat: CAS parameters are noisy for $I_E > 23$ and depend on tile coverage (known issues 15.2.3.2).

```python
morph = helpers.table_rows("euclid_q1_mer_morphology", cat["object_id"], "my_morphology.ecsv")
radius = morph["sersic_sersic_vis_radius"]                  # arcsec
n_sersic = morph["sersic_sersic_vis_index"]
```

### MER cutouts catalogue

HDU 1 `EUC_MER__CUTOUTS_CORNERS` (25 columns; 26 at IRSA): corners of the cutout box and of the deblending box of each object, its size and orientation.

```python
boxes = helpers.table_rows("euclid_q1_mer_cutouts", cat["object_id"], "my_cutouts.ecsv")
corners_ra = [boxes[f"corner_{k}_ra"] for k in range(4)]   # deg
```

Columns of `euclid_q1_mer_cutouts` at IRSA (26 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 | NA | Euclid unique source identifier |
| `right_ascension` | 1 | deg | Source barycenter RA coordinate (SExtractor ALPHA_J2000) decimal degrees |
| `declination` | 1 | deg | Source barycenter DEC coordinate (SExtractor DELTA_J2000) decimal degrees |
| `corner_0_ra` | 1 | deg | Right ascension of the lower-right cutout corner |
| `corner_0_dec` | 1 | deg | Declination of the lower-right cutout corner |
| `corner_1_ra` | 1 | deg | Right ascension of the lower-left cutout corner |
| `corner_1_dec` | 1 | deg | Declination of the lower-left cutout corner |
| `corner_2_ra` | 1 | deg | Right ascension of the upper-left cutout corner |
| `corner_2_dec` | 1 | deg | Declination of the upper-left cutout corner |
| `corner_3_ra` | 1 | deg | Right ascension of the upper-right cutout corner |
| `corner_3_dec` | 1 | deg | Declination of the upper-right cutout corner |
| `dbl_corner_0_ra` | 1 | deg | Right ascension of the lower-right deblending corner |
| `dbl_corner_0_dec` | 1 | deg | Declination of the lower-right deblending corner |
| `dbl_corner_1_ra` | 1 | deg | Right ascension of the lower-left deblending corner |
| `dbl_corner_1_dec` | 1 | deg | Declination of the lower-left deblending corner |
| `dbl_corner_2_ra` | 1 | deg | Right ascension of the upper-left deblending corner |
| `dbl_corner_2_dec` | 1 | deg | Declination of the upper-left deblending corner |
| `dbl_corner_3_ra` | 1 | deg | Right ascension of the upper-right deblending corner |
| `dbl_corner_3_dec` | 1 | deg | Declination of the upper-right deblending corner |
| `semimajor_axis` | 1 | deg | Semi-major axis of the source (from Asterism) |
| `semiminor_axis` | 1 | deg | Semi-minor axis of the source (from Asterism) |
| `position_angle` | 1 | deg | Position angle (CCW/x) of the source (SExtractor THETA_IMAGE) range: -90 up to +90 decimal degrees |
| `parent_id` | 1 | NA | ID of the parent sources of a deblended object |
| `parent_visnir` | 1 | NA | ID of the parent sources of a deblended object |
| `flux_detection_total` | 1 | uJy | VIS or NIR stack band source total flux error (Kron aperture) |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

### PHZ photo-z catalogue

* **What:** photometric redshift PDF and summary values from fitting the MER fluxes ([PHZ output card](https://euclid.esac.esa.int/dr/q1/dpdd/phzdpd/dpcards/phz_phzpfoutputcatalog.html)).
* **File:** `EUC_PHZ_PHZCAT__…fits`: HDU 1 `PHOTOZ CATALOG` (61 columns, including `PHZ_PDF` with 601 values for z = 0–6 in steps of 0.01), HDU 2 `ZERO_POINT`. The IRSA table has no PDF column; the ESA table `q1.phz_photo_z` has `phz_pdf`.
* **Flags:** `phz_classification` = sum of 1 (star), 2 (galaxy), 4 (QSO), 8 (globular cluster); 0 = no class accepted. `phz_flags`: 0 = OK, 1 = no close neighbour, 10 = not VIS-detected, 11 = missing band, 12 = too faint.
* Galaxy and star SED catalogues (`GALAXYSED`, `STARSED`): best-fit fluxes in 100 Å boxes, 4500–10000 Å (µJy).

```python
pz = helpers.phz_for_objects(object_ids, "my_label")        # phz_median, intervals, class, flags
pdf = helpers.esa_query_fits("SELECT object_id, phz_pdf FROM q1.phz_photo_z WHERE object_id = -531508648277906785",
                             "my_pdf.fits")                 # 601 values, z = 0, 0.01, ..., 6
```

Columns of `euclid_q1_phz_photo_z` at IRSA (67 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER |
| `phz_median` | 1 |  | The median of the PHZ PDF |
| `phz_mode_1` | 1 |  | The first mode of the PHZ PDF |
| `phz_mode_1_area` | 1 |  | The total area of the first mode |
| `phz_mode_2` | 1 |  | The second mode of the PHZ PDF |
| `phz_mode_2_area` | 1 |  | The total area of the second mode |
| `bias_id` | 1 |  | The identifier to be used for retrieving the bias correction shift from the bias correction map |
| `tom_bin_id` | 1 |  | The identifier of the tomographic bin the source belongs to (Equipopulated-bins) |
| `alt_tom_bin_id` | 1 |  | The identifier of the alternate tomographic bin the source belongs to (Equidistant-bins) |
| `pos_tom_bin_id` | 1 |  | The identifier of the photometric clustering tomographic bin the source belongs to (Equipopulated-bins) |
| `flag_som_tomobin` | 1 |  | Flag telling if the source belong to a combination of SOM cell and Tom. bin which can be calibrated (=1) or not (=0). |
| `flag_som_alt_tomobin` | 1 |  | Flag telling if the source belong to a combination of SOM cell and Alt Tom. bin which can be calibrated (=1) or not (=0). |
| `flag_som_pos_tomobin` | 1 |  | Flag telling if the source belong to a combination of SOM cell and POS Tom. bin which can be calibrated (=1) or not (=0). |
| `flux_<band>_unif` | 19 | uJy | Unified flux recomputed after correction from galactic extinction and filter shifts |
| `fluxerr_<band>_unif` | 19 | uJy | (no description in the archive) |
| `photometric_system` | 1 |  | Encode the Photometric band configuration (indicating also the number of missing columns) |
| `phz_classification` | 1 |  | Classification flag: 1 if the source is accepted as star, 2 if it is accepted as a galaxy, 4 if it is accepted as a QSO, 8 if the source is acce... |
| `phz_flags` | 1 |  | An integer containing the flags of the PHZ processing. Meaning: 0 = greater than  OK, 1 = greater than  NNPZ flag: no close neighbor, 10 not VIS detected, 11 missing band, 12 t... |
| `phz_weight` | 1 |  | Probability to be a usable source at VIS MAG=23.5 |
| `best_chi2` | 1 |  | Chi2 of the best fit model or the closest neighbor |
| `phz_70_int1` | 1 |  | The smallest PHZ PDF interval containing 70% of the probability - lower value |
| `phz_70_int2` | 1 |  | The smallest PHZ PDF interval containing 70% of the probability - upper value |
| `phz_90_int1` | 1 |  | The smallest PHZ PDF interval containing 90% of the probability - lower value |
| `phz_90_int2` | 1 |  | The smallest PHZ PDF interval containing 90% of the probability - upper value |
| `phz_95_int1` | 1 |  | The smallest PHZ PDF interval containing 95% of the probability - upper value |
| `phz_95_int2` | 1 |  | (no description in the archive) |
| `ie_cuts_weights1` | 1 |  | Vector of probability to be a usable source for VIS MAG cut 20.25 |
| `ie_cuts_weights2` | 1 |  | Vector of probability to be a usable source for VIS MAG cut 21.25 |
| `ie_cuts_weights3` | 1 |  | Vector of probability to be a usable source for VIS MAG cut 22.25 |
| `ie_cuts_weights4` | 1 |  | Vector of probability to be a usable source for VIS MAG cut 24.5 |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

### PHZ classification, physical parameters and SEDs

From the "PHZ output for L3" product ([card](https://euclid.esac.esa.int/dr/q1/dpdd/phzdpd/dpcards/phz_phzpfoutputforl3.html)): `CLASSCAT` (class probabilities and thresholds), `PHYSPARAM` (78,386 rows in tile 102044185: stellar mass, SFR, age, dust, absolute magnitudes, each as median, mode and 68% interval), `PHYSPARAMNIR` and `PHYSPARAMQSO` (template fits with their own redshift PDF), `STARCLASS` (star template fit: `TEFF`, `LOGG`, `FEH`).
At IRSA: `euclid_q1_phz_classification`, `euclid_q1_phz_nir_physical_parameters`, `euclid_q1_phz_qso_physical_parameters`, `euclid_q1_phz_star_template`, `euclid_q1_phz_galaxy_sed`, `euclid_q1_phz_star_sed`. The main physical-parameter table is only in the ESA archive (`q1.phz_physical_parameters`; masses as $\log_{10}(M/M_\odot)$, SFR as $\log_{10}$(SFR / $M_\odot$ yr⁻¹)).

```python
classes = helpers.table_rows("euclid_q1_phz_classification", object_ids, "my_class.ecsv")
phys = helpers.esa_query_fits("SELECT object_id, phz_pp_median_stellarmass, phz_pp_median_sfr FROM q1.phz_physical_parameters "
                              "WHERE object_id IN (...)", "my_phys.fits")
```

Columns of `euclid_q1_phz_classification` at IRSA (14 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER |
| `configuration` | 1 |  | Encode the Photometric band configuration (indicating also the number of missing columns) |
| `phz_star_prob` | 1 |  | The probability of the object to be a star |
| `phz_gal_prob` | 1 |  | The probability of the object to be a galaxy |
| `phz_qso_prob` | 1 |  | The probability of the object to be a QSO |
| `phz_glob_cl_prob` | 1 |  | The probability of the object to be a Globular Cluster |
| `phz_classification` | 1 |  | Classification flag: +1 if the source is accepted as star, +2 if it is accepted as a galaxy +4 if it is accepted as a QSO +8 if the source is accepted as a globular Cluster |
| `vis_det` | 1 |  | Flag to indicate if the source is detected in the VIS mosaic (1) or is only detected in the NIR mosaic (0) (DPDD) |
| `missing_band` | 1 |  | (no description in the archive) |
| `star_threshold` | 1 |  | The star probability above which the object is accepted as a star |
| `galaxy_threshold` | 1 |  | The galaxy probability above which the object is accepted as a galaxy |
| `qso_threshold` | 1 |  | (no description in the archive) |
| `globc_threshold` | 1 |  | The globular cluster probability above which the object is accepted as a globular cluster |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Columns of `euclid_q1_phz_nir_physical_parameters` at IRSA (57 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `fluxerr_<band>_total_corrected` | 19 |  | (no description in the archive) |
| `flux_<band>_total_corrected` | 19 |  | (no description in the archive) |
| `high_z_prob` | 1 |  | Probability to be above z=6 |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER |
| `missing_data_flag` | 1 |  | (no description in the archive) |
| `region_index` | 1 |  | Region of the template Grid whith the best fitted model (DPDD) |
| `sed` | 1 |  | Name of the best fitted SED |
| `sed_index` | 1 |  | Index of the best fitted SED (DPDD) |
| `reddeningcurve` | 1 |  | Name of the best fitted ReddeningCurve |
| `reddeningcurve_index` | 1 |  | Index of the best fitted ReddeningCurve (DPDD) |
| `e_b_v_` | 1 |  | Value of the best fitted E(B-V) (DPDD) |
| `e_b_v__index` | 1 |  | Index of the best fitted E(B-V) (DPDD) |
| `z` | 1 |  | Value of the best fitted redshift |
| `z_index` | 1 |  | Index of the best fitted redshift (DPDD) |
| `scale` | 1 |  | Scale of the best fitted model |
| `corr` | 1 |  | (no description in the archive) |
| `reference_luminosity` | 1 |  | (no description in the archive) |
| `posterior_log` | 1 |  | Posterior-Log (DPDD) |
| `likelihood_log` | 1 |  | Likelihood-Log (DPDD) |
| `phz_1dpdf_peak_z` | 1 |  | 1DPDF-Peak-Z (DPDD) |

Columns of `euclid_q1_phz_qso_physical_parameters` at IRSA (56 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER |
| `missing_data_flag` | 1 |  | (no description in the archive) |
| `region_index` | 1 |  | Region of the template Grid whith the best fitted model (DPDD) |
| `sed` | 1 |  | Name of the best fitted SED |
| `sed_index` | 1 |  | Index of the best fitted SED (DPDD) |
| `reddeningcurve` | 1 |  | Name of the best fitted ReddeningCurve |
| `reddeningcurve_index` | 1 |  | Index of the best fitted ReddeningCurve (DPDD) |
| `e_b_v_` | 1 |  | Value of the best fitted E(B-V) (DPDD) |
| `e_b_v__index` | 1 |  | Index of the best fitted E(B-V) (DPDD) |
| `z` | 1 |  | Value of the best fitted redshift |
| `z_index` | 1 |  | Index of the best fitted redshift (DPDD) |
| `scale` | 1 |  | Scale of the best fitted model |
| `corr` | 1 |  | (no description in the archive) |
| `reference_luminosity` | 1 |  | (no description in the archive) |
| `posterior_log` | 1 |  | Posterior-Log (DPDD) |
| `likelihood_log` | 1 |  | Likelihood-Log (DPDD) |
| `phz_1dpdf_peak_z` | 1 |  | 1DPDF-Peak-Z (DPDD) |
| `flux_<band>_total_corrected` | 19 |  | (no description in the archive) |
| `fluxerr_<band>_total_corrected` | 19 |  | (no description in the archive) |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Columns of `euclid_q1_phz_star_template` at IRSA (56 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER |
| `missing_data_flag` | 1 |  | (no description in the archive) |
| `region_index` | 1 |  | Region of the template Grid whith the best fitted model (DPDD) |
| `sed` | 1 |  | Name of the best fitted SED |
| `sed_index` | 1 |  | Index of the best fitted SED (DPDD) |
| `reddeningcurve` | 1 |  | Name of the best fitted ReddeningCurve |
| `reddeningcurve_index` | 1 |  | Index of the best fitted ReddeningCurve (DPDD) |
| `e_b_v_` | 1 |  | Value of the best fitted E(B-V) (DPDD) |
| `e_b_v__index` | 1 |  | Index of the best fitted E(B-V) (DPDD) |
| `z` | 1 |  | Value of the best fitted redshift |
| `z_index` | 1 |  | Index of the best fitted redshift (DPDD) |
| `scale` | 1 |  | Scale of the best fitted model |
| `corr` | 1 |  | (no description in the archive) |
| `reference_luminosity` | 1 |  | (no description in the archive) |
| `posterior_log` | 1 |  | Posterior-Log (DPDD) |
| `likelihood_log` | 1 |  | Likelihood-Log (DPDD) |
| `phz_1dpdf_peak_z` | 1 |  | 1DPDF-Peak-Z (DPDD) |
| `flux_<band>_total_corrected` | 19 |  | (no description in the archive) |
| `fluxerr_<band>_total_corrected` | 19 |  | (no description in the archive) |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Columns of `euclid_q1_phz_galaxy_sed` at IRSA (121 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER |
| `phz_flags` | 1 |  | A 64 bit integer containing the flag: 0 = greater than  OK I = greater than  No close Neighbor |
| `flux_<wl1>_<wl2>` | 55 | uJy | Flux for the top-hat band between 4500 and 4600 A |
| `fluxerr_<wl1>_<wl2>` | 55 | uJy | Flux Error for the top-hat band between 4500 and 4600 A |
| `phz_gal_prob` | 1 |  | The probability of the object to be a galaxy (DPDD) |
| `galaxy_threshold` | 1 |  | The galaxy probability above which the object is accepted as a galaxy (DPDD) |
| `phz_star_prob` | 1 |  | The probability of the object to be a star (DPDD) |
| `star_threshold` | 1 |  | The star probability above which the object is accepted as a star (DPDD) |
| `phz_qso_prob` | 1 |  | The probability of the object to be a QSO |
| `qso_threshold` | 1 |  | (no description in the archive) |
| `phz_glob_cl_prob` | 1 |  | The probability of the object to be a Globular Cluster |
| `globc_threshold` | 1 |  | The globular cluster probability above which the object is accepted as a globular cluster |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

`euclid_q1_phz_star_sed` has the same 121 columns as the galaxy SED table.

### SPE redshift catalogue

* **What:** model fits to every 1D spectrum: up to 5 galaxy and 5 QSO redshift solutions (`spe_rank` 0 = best), one star solution, a classification, and quality flags ([SPE card](https://euclid.esac.esa.int/dr/q1/dpdd/spedpd/dpcards/spe_spepfoutputcatalog.html)).
* **File:** `EUC_SPE_WIDE-CAT-Z-…fits`: HDUs `SPE_QUALITY`, `SPE_CLASSIFICATION`, `SPE_GALAXY_CANDIDATES`, `SPE_STAR_CANDIDATES`, `SPE_QSO_CANDIDATES`. The redshift PDF (`SPE_PDF`, 80 values on a window from `spe_pdf_zmin` in steps of `spe_pdf_deltaz`) is in the files and the ESA archive, not in the IRSA tables. For the object checked (−531508648277906785) most stored values are negative and some are NaN, so their scale is not a plain probability density; the DPDD only says "PDF values".
* Recommended: `spe_error_flag` = 0, and the solver flag of the class you use (e.g. `spe_gal_error_flag`) = 0.

```python
spe = helpers.spe_for_objects(object_ids, "my_label")                     # rank-0 galaxy solutions
quality = helpers.table_rows("euclid_q1_spectro_zcatalog_spe_quality", object_ids, "my_quality.ecsv")
ok = (quality["spe_error_flag"] == 0) & (quality["spe_gal_error_flag"] == 0)
```

`spe_error_flag` bits: 0 context-stage error, 1 classification-stage error, 2 cannot read the SIR spectrum, 3 empty spectrum, 4 NaN values, 5 arrays of different size after filtering, 6 spectrum too short. Solver error codes (1–43, e.g. 9 = PEAK_NOT_FOUND_PDF) are listed in the SPE card ("AMAZED_ERROR" table).

Columns of `euclid_q1_spectro_zcatalog_spe_galaxy_candidates` at IRSA (12 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER (DPDD) |
| `spe_rank` | 1 |  | The rank of estimate (0=best candidate) |
| `spe_z` | 1 |  | The estimated spectroscopic redshift |
| `spe_z_err` | 1 |  | Uncertainty on estimated spectroscopic redshift |
| `spe_z_prob` | 1 |  | The estimated spectroscopic redshift probability |
| `spe_z_rel` | 1 |  | The reliability of estimated Z |
| `spe_subclass` | 1 |  | The galaxy sub-classification |
| `spe_cont_snr` | 1 |  | Continuum signal to noise ratio |
| `spe_pdf_zmin` | 1 |  | Minimum redshift of the window Z grid of the redshift candidate PDF |
| `spe_pdf_zmax` | 1 |  | Maxinum redshift of the window Z grid of the redshift candidate PDF |
| `spe_pdf_deltaz` | 1 |  | Redshift step of the window Z grid of the redshift candidate PDF |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Columns of `euclid_q1_spectro_zcatalog_spe_qso_candidates` at IRSA (12 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER (DPDD) |
| `spe_rank` | 1 |  | The rank of estimate (0=best candidate) |
| `spe_z` | 1 |  | The estimated spectroscopic redshift |
| `spe_z_err` | 1 |  | Uncertainty on estimated spectroscopic redshift |
| `spe_z_prob` | 1 |  | The estimated spectroscopic redshift probability |
| `spe_z_rel` | 1 |  | The reliability of estimated Z |
| `spe_subclass` | 1 |  | The QSO sub-classification |
| `spe_cont_snr` | 1 |  | Continuum signal to noise ratio |
| `spe_pdf_zmin` | 1 |  | Minimum redshift of the window Z grid of the redshift candidate PDF |
| `spe_pdf_zmax` | 1 |  | Maxinum redshift of the window Z grid of the redshift candidate PDF |
| `spe_pdf_deltaz` | 1 |  | Redshift step of the window Z grid of the redshift candidate PDF |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Columns of `euclid_q1_spectro_zcatalog_spe_star_candidates` at IRSA (9 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER (DPDD) |
| `spe_rank` | 1 |  | The rank of estimate (0=best candidate) |
| `spe_rvel` | 1 | km/s | The estimated radial velocity |
| `spe_rvel_err` | 1 | km/s | Uncertainty on estimated radial velocity error |
| `spe_model_prob` | 1 |  | The estimated star model probability |
| `spe_model_rel` | 1 |  | The reliability of estimated star model |
| `spe_subclass` | 1 |  | The star sub-classification |
| `spe_cont_snr` | 1 |  | Continuum signal to noise ratio |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Columns of `euclid_q1_spectro_zcatalog_spe_classification` at IRSA (6 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER (DPDD) |
| `spe_star_prob` | 1 |  | The probability of the object to be a star |
| `spe_gal_prob` | 1 |  | The probability of the object to be a galaxy |
| `spe_qso_prob` | 1 |  | The probability of the object to be a quasar |
| `spe_class` | 1 |  | The classification of the object related to highest probability [STAR, GALAXY, QSO, UNDEF] |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Columns of `euclid_q1_spectro_zcatalog_spe_quality` at IRSA (26 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER (DPDD) |
| `spe_error_flag` | 1 |  | Processing error flag |
| `spe_warning_flag` | 1 |  | Processing warning flag |
| `spe_context_error_flag` | 1 |  | Context error flag |
| `spe_class_error_flag` | 1 |  | Classification error flag |
| `spe_star_error_flag` | 1 |  | Star solver error flag |
| `spe_gal_error_flag` | 1 |  | Galaxy solver error flag |
| `spe_qso_error_flag` | 1 |  | QSO solver error flag |
| `spe_context_warning_flag` | 1 |  | Context warning flag |
| `spe_class_warning_flag` | 1 |  | Classification warning flag |
| `spe_star_warning_flag` | 1 |  | Star solver warning flag |
| `spe_gal_warning_flag` | 1 |  | Galaxy solver warning flag |
| `spe_qso_warning_flag` | 1 |  | QSO warning flag |
| `spe_grism` | 1 |  | The type of GRISM [BGS/RGS/BGS/RGS] |
| `spe_w_min` | 1 | Angstrom | The minimum wavelength |
| `spe_w_max` | 1 | Angstrom | The maximum wavelength |
| `spe_npix` | 1 |  | The number of pixels |
| `spe_n_dith_max` | 1 |  | Maximum number of dithers |
| `spe_n_dith_med` | 1 |  | Median number of dithers |
| `spe_n_dith_red_l` | 1 |  | Number of dithers in red computed by SPE at wavelength low |
| `spe_n_dith_red_m` | 1 |  | Number of dithers in red computed by SPE at wavelength middle |
| `spe_n_dith_red_h` | 1 |  | Number of dithers in red computed by SPE at wavelength high |
| `spe_n_dith_blue_l` | 1 |  | Number of dithers in blue computed by SPE at wavelength low |
| `spe_n_dith_blue_m` | 1 |  | Number of dithers in blue computed by SPE at wavelength middle |
| `spe_n_dith_blue_h` | 1 |  | Number of dithers in blue computed by SPE at wavelength high |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Caveat: SPE returns a redshift for every spectrum, but fewer than 10% of the 4.3 million Q1 spectra allow a real measurement; use strict cuts and look at the spectra ([known issues 15.2.1](https://euclid.esac.esa.int/dr/q1/expsup/Ch15.S2.SS1.html)).

### SPE lines and models catalogues

* `EUC_SPE_WIDE-CAT-LIN-…fits`: `SPE_LINE_FEATURES_CAT` (line measurements per solution, Gaussian fit `_gf` and direct integration `_di`), `SPE_ATOMIC_INDICES`, `SPE_MOLECULAR_INDICES`, `SPE_CONTINUUM_FEATURES`.
* `EUC_SPE_WIDE-CAT-MOD-…fits`: `SPE_LINES_CATALOG` (reference line list; in the tile-102044185 file the 128 lines are repeated 14,200 times, 1,817,600 rows), `SPE_GALAXY_MODELS`, `SPE_STAR_MODELS`, `SPE_QSO_MODELS` (template IDs, amplitudes, line amplitudes, velocity dispersions). At IRSA only the line list and the star models are tables; galaxy and QSO models are in the ESA archive (`q1.spectro_model_catalog_spe_galaxy_models`, `…_qso_models`).
* −99 in a measurement column marks a value that was not measured or is outside the observed range (seen in the IRSA table, together with quality codes 202 and −92).
* Line names: the reference line list stores `SPE_LINE_NAME` as `8A` (names cut to 8 characters, e.g. `[NII](do`; the DPDD says 12A), and for the object checked `spe_line_id` in the line measurements did not match the IDs of the reference list (ID 1 = `LyA` in one, `P_betaA` in the other). Match lines by name or wavelength.
* Line quality code (`spe_line_qual_gf`, `_di`), 3 digits: method (1 direct integration, 2 Gaussian fit, 3 Hα fit for QSOs), quality (0 not measured, 1 good, 2 low S/N < 2, 3 EW > 0 set to 0, 5 acceptable with < 15% pixels missing, 8 unreliable, 9 outside range), grism (1 blue, 2 red, 3 both; 6/7/8 = the same and "best"). `helpers.decode_line_quality()` decodes it.

```python
lines = helpers.table_rows("euclid_q1_spe_lines_line_features", object_ids, "my_lines.ecsv", "AND t.spe_rank = 0")
halpha = lines[lines["spe_line_name"] == "Halpha"]
print(helpers.decode_line_quality(halpha["spe_line_qual_gf"][0]))
```

Columns of `euclid_q1_spe_lines_line_features` at IRSA (35 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER (DPDD) |
| `spe_rank` | 1 |  | The rank of estimate (0=best candidate) |
| `spe_line_id` | 1 |  | The associated line ID in the reference line catalog |
| `spe_line_flag` | 1 |  | Flag on line measurement |
| `spe_line_name` | 1 |  | The name of detected line |
| `spe_line_n_dith` | 1 |  | Number of dithers on the line |
| `spe_line_central_wl_gf` | 1 |  | The estimated central wavelength of the detected line from Gaussian fit |
| `spe_line_central_wl_err_gf` | 1 |  | The error on estimated central wavelength from Gaussian fit |
| `spe_line_flux_gf` | 1 |  | The estimated flux of the detected line from Gaussian fit |
| `spe_line_flux_err_gf` | 1 |  | The error on estimated flux of the detected line from Gaussian fit |
| `spe_line_ew_gf` | 1 |  | The estimated equivalent width of the detected line from Gaussian fit |
| `spe_line_ew_err_gf` | 1 |  | The error on estimated equivalent width of the detected line from Gaussian fit |
| `spe_line_fwhm_gf` | 1 |  | The estimated FWHM of the detected line from Gaussian fit |
| `spe_line_fwhm_err_gf` | 1 |  | The error on estimated FWHM of the detected line from Gaussian fit |
| `spe_line_intvar_gf` | 1 |  | The integrated variance within 3-sigma of the line from Gaussian fit |
| `spe_line_snr_gf` | 1 |  | The signal-to-noise ratio of the line from Gaussian fit |
| `spe_line_cont_gf` | 1 |  | The continuum estimated under the line from Gaussian fit |
| `spe_line_cont_err_gf` | 1 |  | The error on the continuum estimated under the line from Gaussian fit |
| `spe_line_lum_gf` | 1 |  | The estimated luminosity of the line from Gaussian fit |
| `spe_line_lum_err_gf` | 1 |  | The error on the estimated luminosity of the line from Gaussian fit |
| `spe_line_qual_gf` | 1 |  | The quality of the measurements from Gaussian fit |
| `spe_line_central_wl_di` | 1 |  | The estimated central wavelength of the detected line from direct integration |
| `spe_line_central_wl_err_di` | 1 |  | The error on estimated central wavelength from direct integration |
| `spe_line_flux_di` | 1 |  | The estimated flux of the detected line from direct integration- |
| `spe_line_flux_err_di` | 1 |  | The error on estimated flux of the detected line from direct integration |
| `spe_line_ew_di` | 1 |  | The estimated equivalent width of the detected line from direct integration |
| `spe_line_ew_err_di` | 1 |  | The error on estimated equivalent width of the detected line from direct integration |
| `spe_line_snr_di` | 1 |  | The signal-to-noise ratio of the line from direct integration |
| `spe_line_cont_di` | 1 |  | The continuum estimated under the line from direct integration |
| `spe_line_cont_err_di` | 1 |  | The error on the continuum estimated under the line from direct integration |
| `spe_line_lum_di` | 1 |  | The estimated luminosity of the line from direct integration |
| `spe_line_lum_err_di` | 1 |  | The error on the estimated luminosity of the line from direct integration |
| `spe_line_qual_di` | 1 |  | The quality of the measurements from direct integration |
| `spe_line_aon` | 1 |  | The amplitude over Noise of the line, estimated as the ratio of the peak of the line divided by the average rms close to the line |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Columns of `euclid_q1_spe_lines_atomic_indices` at IRSA (7 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER (DPDD) |
| `spe_rank` | 1 |  | The rank of estimate (0=best candidate) |
| `spe_at_idx_name` | 1 |  | The name of the atomic Lick index |
| `spe_at_idx_val` | 1 |  | The estimated value of the atomic Lick index |
| `spe_at_idx_err` | 1 |  | The error on the estimated value of the atomic Lick index |
| `spe_spec_snr` | 1 |  | The estimated value of the spectrum SNR in a TBD window |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Columns of `euclid_q1_spectro_model_catalog_spe_lines_catalog` at IRSA (5 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `spe_line_id` | 1 |  | ID of the line |
| `spe_line_wl` | 1 | Angstrom | Central wavelength of the line |
| `spe_line_name` | 1 |  | Name of the line |
| `spe_line_type` | 1 |  | Type of line ("A": absorption, "E":emission) |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

Columns of `euclid_q1_spectro_model_catalog_spe_star_models` at IRSA (9 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `object_id` | 1 |  | Unique ID of the object in the survey, as set by MER |
| `spe_rank` | 1 |  | The rank of estimate (0=best candidate) |
| `spe_z` | 1 |  | The estimated spectroscopic redshift |
| `spe_cnt_tpl_id` | 1 |  | The continuum template ID |
| `spe_cnt_tpl_amp` | 1 |  | The amplitude of continuum template |
| `spe_ical_factor_b` | 1 |  | The inter-calibration factor between Red and Blue spectra |
| `spe_flux_offset_r` | 1 | erg.s**-1.cm**-2.Angstrom**-1 | The flux offset of the Red spectra |
| `spe_flux_offset_b` | 1 | erg.s**-1.cm**-2.Angstrom**-1 | The flux offset of the Blue spectra |
| `cntr` | 1 |  | row counter added by IRSA (no description in the archive) |

The molecular-indices and continuum-features tables have the same layout as the atomic-indices table.

### SIR 1D spectra

* **What:** for each MER object with $H_E < 22.5$, the spectra from all exposures (dithers) are extracted, flux-calibrated and combined ([SIR combined spectra card](https://euclid.esac.esa.int/dr/q1/dpdd/sirdpd/dpcards/sir_combinedspectra.html)). All 467 Q1 SIR science frames in the bucket are red-grism (`RGS`) frames (S3 listing, 2026-12-14).
* **File layout:** up to 1000 objects per file. Primary header: `N_OBJ`, `TILE_ID`, `LRANGE` (grism), and the mask bit definitions `MSK_FLAG_*`. For object number `m`: `m_META` (`OBJ_ID`, `RA_OBJ`, `DEC_OBJ`, `N_DITH`), `m_DITH1D_n_SIGNAL` and `m_DITH1D_n_CONTAMINANTS` for each exposure `n`, and `m_COMBINED1D_SIGNAL`.
* **Columns of `m_COMBINED1D_SIGNAL`:** `WAVELENGTH` (Å), `SIGNAL` (erg s⁻¹ cm⁻² Å⁻¹, multiply by `FSCALE` from the HDU header), `MASK` (bits), `VAR` (variance, same scaling squared), `QUALITY` (0–1 fraction of usable pixels), `NDITH` (number of exposures in the bin).
* **Finding a spectrum:** `euclid.objectid_spectrafile_association_q1` gives `path` and `hdu`; IRSA's service `…/api/spectrumdm/convert/<path>?dataset_id=euclid_combspec&hdu=<hdu>` returns a VOTable with `SIGNAL` scaled and an added `UNCERTAINTY` column.
* **Mask:** primary-header keywords give `MSK_FLAG_GOOD` 0, `NOT_USE` 1, `LOW_SNR` 2, `EXT_PRB` 4, `HIGH` 8, `LOW` 16, `REL_FLUX` 32, `ABS_FLUX` 64. IRSA's tutorial treats bins with an odd `MASK` (bit 0) or `MASK` ≥ 64 (bit 6) as unusable ([IRSA SIR tutorial](https://caltech-ipac.github.io/irsa-tutorials/euclid-intro-1d-spectra)).

```python
files = helpers.spectrum_files(object_ids, "label")                    # association table
spec = helpers.get_spectrum(object_id, files)                           # VOTable -> QTable
ok = (spec["MASK"].value % 2 == 0) & (spec["MASK"].value < 64)
```

Columns of `euclid.objectid_spectrafile_association_q1` at IRSA (7 columns; families with a `<band>` or `<n>` placeholder are collapsed into one line, `n` = number of columns in the family; descriptions are the archive's own, or from the DPDD where marked):

| column (pattern) | n | unit | description |
|---|---|---|---|
| `objectid` | 1 |  | Euclid Object ID |
| `tileid` | 1 |  | Euclid Tile ID |
| `path` | 1 |  | Relative path to combined spectrum file containing spectrum for objectid |
| `hdu` | 1 |  | HDU of combined spectrum file containing spectrum for objectid |
| `obs_publisher_did` | 1 |  | VO identifier |
| `bandpass_name` | 1 |  | Bandpass name |
| `label` | 1 |  | Label |

### SIR science frames

Background-subtracted grism exposures ([SIR science frame card](https://euclid.esac.esa.int/dr/q1/dpdd/sirdpd/dpcards/sir_scienceframe.html)): primary header + 16 detectors × (`DETxy.SCI` electrons, `DETxy.VAR`, `DETxy.DQ`), 2040 × 2040 pixels, 0.8 GB, one file per dither in `q1/SIR/<obs>/`.
The DQ bit definitions are written in each DQ header as `MSK_FLAG_<name>` = bit number. In the file checked (observation 3025): INVALID 0, NIR_INVALID 1, LOWQE 5, ZERO 8, MISSING 9, SATUR 10, SIGCONT 11, VOID 12, PERSIST 13, PERMODFAIL 14, DARKNODET 15, GHOST 18, SCATTER 19, MOVING 20, TRANS 21.
These differ from the list in the DPDD card (0 hot … 16 near charge injection); trust the file header.

```python
piece = fits.open(helpers.sir_frame_piece(target, "hudf", 3025))           # 400 x 400 pixels, ~12 MB read
bits = {k: v for k, v in piece[3].header.items() if k.startswith("MSK_FLAG")}
```

### VIS calibrated frames

* **What:** one VIS exposure, not resampled (native 0.1″ pixels, optical distortion still present), not background-subtracted, in ADU ([VIS quad frame card](https://euclid.esac.esa.int/dr/q1/dpdd/visdpd/dpcards/vis_calibratedquadframe.html)).
* **Files per exposure:** `SWL-DET` (primary + 144 quadrants × `<ccd>.<quadrant>.SCI`, `.RMS`, `.FLG`, each 2048 × 2066), `SWL-BKG` (background, 144 HDUs), `SWL-WGT` (weight map, 144 HDUs), and a `GRD-PSF` file (189 × 189 PSF image per quadrant). Quadrant names: CCD `1-1` … `6-6`, quadrant `E`, `F`, `G`, `H`.
* **Conversion:** $m_{AB} = -2.5\log_{10}(\mathrm{ADU}) + \mathrm{MAGZEROP} + 2.5\log_{10}(t_{\mathrm{exp}})$; electrons = ADU × `GAIN`.
* **Flags:** VIS bits as in [MER flag bits](#mer-flag-bits). WCS: `RA---TPV` with `PV` distortion terms.

```python
frames = helpers.calibrated_frames(target, "euclid_DpdVisCalibratedQuadFrame", "hudf")       # SIA
piece = fits.open(helpers.calibrated_frame_piece(target, 20 * u.arcsec, "hudf", frames, "VIS"))  # partial read
sci, rms, flg = piece[1].data, piece[2].data, piece[3].data
t = piece[1].header["EXPTIME"]; zp = float(piece[1].header["MAGZEROP"])
```

| keyword | meaning |
|---|---|
| `EXPTIME` | exposure time (s); nominal 560.52 s, short 89.52 s in observation 3025 |
| `MAGZEROP` | zero point (stored as a string) |
| `GAIN`, `RDNOISE` | e⁻/ADU and read noise |
| `SATURATE`, `SATLEVEL` | saturation level in ADU and e⁻ |
| `OBS_ID`, `DITHOBS`, `EXPNUM`, `PTGID` | observation, dither, exposure and pointing numbers |
| `DATE-OBS`, `MJD-OBS`, `TIMESYS` | start time (UTC) |
| `CCDID`, `QUADID` | CCD and quadrant of the HDU |

### NISP calibrated frames

* **What:** one NISP exposure, native 0.3″ pixels, not background-subtracted, in electrons ([NIR calibrated frame card](https://euclid.esac.esa.int/dr/q1/dpdd/nirdpd/dpcards/nir_calibratedframe.html)).
* **Files per exposure:** `CAL-IMAGE` (primary + 16 detectors × `DETxy.SCI`, `.RMS`, `.DQ`, 2040 × 2040; reference pixels removed), `CAL-IMAGE-BKG` (same layout), `CAL-PSF-I` (61 × 61 PSF image per detector, `DETxy.PSF`), `CAL-PSF-M` (PSFEx model, `.psf`, one `PSF_DATA` table per detector).
* **Key keywords:** `ZPAB` (AB zero point of the detector), `ZPVEGA`, `PHRELDT` (relative calibration), `GAIN`, `BUNIT` = ELECTRON, `FILTER`, `EXPTIME` (primary).
* **Flags:** DQ bits as in [MER flag bits](#mer-flag-bits) (NISP table). The DQ layer is stored with `BZERO` = 2147483648 (unsigned 32-bit).

```python
frames = helpers.calibrated_frames(target, "euclid_DpdNirCalibratedFrame", "hudf")
piece = fits.open(helpers.calibrated_frame_piece(target, 20 * u.arcsec, "hudf", frames, "H"))
sci, rms, dq = piece[1].data, piece[2].data, piece[3].data
```

### Per-exposure catalogues

Source lists extracted from each calibrated exposure, in SExtractor LDAC format ([VIS](https://euclid.esac.esa.int/dr/q1/dpdd/visdpd/dpcards/vis_calibratedframecatalog.html) and [NIR](https://euclid.esac.esa.int/dr/q1/dpdd/nirdpd/dpcards/nir_calibratedframecatalog.html) cards).
NISP: one `LDAC_OBJECTS` table per detector (16; 43 columns, e.g. 1659 rows in the first table of `EUC_NIR_W-CALIB-CAT_3025-H-0`). VIS: pairs of `LDAC_IMHEAD` (the quadrant header as text) and `LDAC_OBJECTS` tables per quadrant.
Mainly used for calibration; for science use the MER catalogue.

```python
key = helpers.smallest_file("q1/catalogs/NIR_CAL_CATALOG/3025", "-H-")
cat_det = Table.read(helpers.remote_table_extension(key, 1, "obs3025_nir_calib_cat_H_ext1.fits"), hdu=1)
```

### Raw (Level-1) frames

Unprocessed readouts in ADU, 16-bit integers ([VIS](https://euclid.esac.esa.int/dr/q1/dpdd/le1dpd/dpcards/le1_visrawframe.html), [NISP](https://euclid.esac.esa.int/dr/q1/dpdd/le1dpd/dpcards/le1_nisprawframe.html) raw frame cards).
VIS: primary + 144 quadrants (`1-1.E` …), each 2128 × 2086 pixels including 51 prescan, 29 overscan columns and 20 overscan rows. NISP: primary + 16 × (`DETxy.SCI` 2048 × 2048 int16, `DETxy.CHI2` quality, uint8).
`q1/RAW/` has one folder per observation, the same 124 observations as `q1/VIS/` and `q1/NIR/` (S3 listing). Only needed for instrument work.

```python
raw = fits.open(helpers.raw_frame_piece(helpers.data_path("hudf_VIS_calframe_20as.fits"), "hudf_VIS"))
binned, corner = raw[1].data, raw[2].data                   # whole quadrant binned 8 x 8; 256 x 256 corner
```

### VMPZ HEALPix masks

* **What:** "Level 3 internal data: photometric visibility masks" ([explanatory supplement Ch. 13](https://euclid.esac.esa.int/dr/q1/expsup/Ch13.S2.html), [VMPZ-ID cards](https://euclid.esac.esa.int/dr/q1/dpdd/le3dpd/id/vmpz-id/vmpz-idintro.html)). Only stage 1 (per tile) was run for Q1.
* **Layout:** primary header (`TELESCOP`, `INSTRUME`, `FILTER`, `TILEID`, `NSIDE_WK`, `SOFTVERS`, and `INFO`, `ZEROPT`, `DEPTHEST` where relevant) + one table HDU with `PIXEL` (HEALPix index) and `WEIGHT` (value); `NSIDE` = 16384, `ORDERING` = NESTED, `COORDSYS` = celestial. Header keywords `MIN`, `MAX`, `MEAN`, `STD`, `MEDIAN` summarise `WEIGHT`.
* **Per tile:** 64 files in tile 102044185 (8 bands each for bit mask, coverage, depth, footprint; 32 info maps).

| type (HDU name) | WEIGHT means | bands |
|---|---|---|
| `BIT_MASK` | OR of the MER flag bits in the cell | all 8 |
| `COVERAGE_MASK` | fraction of the cell observed and not flagged (0–1) | all 8 |
| `FOOTPRINT_MASK` | observed (1) | all 8 |
| `DEPTH_MAP` | 5σ limiting AB magnitude in a 2″ diameter aperture, from the RMS map: $m = -2.5\log_{10}(\mathrm{RMS}\times 5\sqrt{A_{ap}/A_{pix}}) + ZP$ | all 8 |
| `INFO_MAP` (`INFO` = PSF, Noise) | PSF FWHM; RMS noise | all 8 |
| `INFO_MAP` (Exposures, ZodiacalLight, GalacticExtinction) | exposure time, zodiacal light, Galactic extinction | Euclid bands |
| `INFO_MAP` (SAA, AA, BA, Tile) | solar aspect angle, alpha and beta angles, tile number | VIS / none |

The ESA archive lists these files in tables `q1.vmpz_healpix_*`.

```python
vmpz = helpers.vmpz_index("102044185")                       # type, band and INFO of all 64 files
row = vmpz[(vmpz["product"] == "DEPTH_MAP") & (vmpz["filter"] == "VIS")][0]
pix, depth, h1, h0 = helpers.read_healpix_partial(helpers.bucket_file(row["key"]))
ra, dec = healpy.pix2ang(h1["NSIDE"], pix, nest=True, lonlat=True)
```

### MOC coverage maps

`q1/MOC/` holds `euclid_q1.moc.fits` (and `.bin`) plus DR1 and planned-coverage MOCs. The Q1 MOC from S3 covers 89.1 deg² (order 13 cells), more than the 63.1 deg² catalogued area; the MOC published by CDS with its Q1 VIS HiPS maps (`https://alasky.cds.unistra.fr/Euclid/Q1/CDS_P_Euclid_Q1_VIS/Moc.fits`) covers 67.4 deg² and follows the VIS mosaics (areas computed from the files). How the S3 MOC was made is not documented.

```python
moc = helpers.read_moc(helpers.get_q1_moc_official())       # {order: NESTED cell numbers}
print(helpers.moc_area(moc), helpers.in_moc(moc, 53.1625, -27.7914))
```

### IRSA merged-objects catalogue (HATS)

Made by IRSA, not by the Euclid pipeline: 14 Q1 tables joined on `object_id`, one row per object, partitioned on the sky with HATS (HEALPix-based Parquet files). Properties file: 29,953,430 rows, `hats_order` 7; Parquet schema: 1594 columns, each prefixed with its source table (e.g. `mer_flux_h_templfit`, `phz_phz_median`). Folder: `s3://nasa-irsa-euclid-q1/contributed/q1/merged_objects/hats/` (with a 10″ margin catalogue and an `object_id` index). Use `lsdb` or `pyarrow`; tutorial: [IRSA HATS introduction](https://caltech-ipac.github.io/irsa-tutorials/euclid-q1-hats-intro).

```python
import lsdb   # reads only the partitions that overlap the cone
cat = lsdb.read_hats("s3://nasa-irsa-euclid-q1/contributed/q1/merged_objects/hats/euclid_q1_merged_objects-hats",
                     columns=["object_id", "ra", "dec", "phz_phz_median"], search_filter=lsdb.ConeSearch(53.16, -27.79, 60))
df = cat.compute()
```

## Access routes

| route | what | address / call | account |
|---|---|---|---|
| IRSA TAP | 21 Q1 catalogue tables (`euclid_q1_*`) plus 5 association and observation (CAOM) tables (`euclid.*_q1`) | `https://irsa.ipac.caltech.edu/TAP`; `astroquery.ipac.irsa.Irsa.query_tap`, `pyvo` | no |
| IRSA SIA | images: `euclid_DpdMerBksMosaic`, `euclid_DpdVisCalibratedQuadFrame`, `euclid_DpdNirCalibratedFrame` | `Irsa.query_sia(pos=..., collection=...)` | no |
| IRSA cutouts | server-side cutouts of MER mosaics, RMS, flag, background and segmentation maps (single-HDU files only) | `https://irsa.ipac.caltech.edu/ibe/data/euclid/q1/<path>?center=<ra>,<dec>&size=<n>arcsec` | no |
| IRSA SSA / spectra | 1D spectra | SSA collection `euclid_DpdSirCombinedSpectra`; one spectrum: `https://irsa.ipac.caltech.edu/api/spectrumdm/convert/<path>?dataset_id=euclid_combspec&hdu=<hdu>` | no |
| S3 | every Q1 file | `s3://nasa-irsa-euclid-q1/q1/` (also `https://nasa-irsa-euclid-q1.s3.amazonaws.com/q1/...`); `s3fs.S3FileSystem(anon=True)`; wget/awscli scripts in `q1/` | no |
| ESA Euclid archive | the same data from ESA; extra columns (PDFs) and tables (`q1.phz_physical_parameters`, SPE galaxy/QSO models, VMPZ lists); cutout service | [web](https://eas.esac.esa.int/sas/), `astroquery.esa.euclid.Euclid.launch_job` (schema `q1`, 57 tables) | no (an account adds storage and longer time-outs) |
| ESA Datalabs | JupyterLab next to the Q1 data | [datalabs.esa.int](https://datalabs.esa.int/) | ESA Cosmos account + approval |
| ESASky | browse a subset with HiPS maps | [sky.esa.int](https://sky.esa.int/) | no |

Live lists: `python download_data.py --examples` saves the IRSA tables, collections and the ESA tables (in `irsa_tap_euclid_tables.ecsv`, `irsa_euclid_collections.ecsv`, `esa_archive_q1_tables.ecsv`).

Gotchas: IRSA column names are lower case and RA/Dec are `ra`, `dec`; ESA uses `right_ascension`, `declination`. IRSA TAP uploads accept numeric columns only. The cutout service fails on multi-extension files (single exposures): read those with `fsspec`/`s3fs` partial reads (`helpers.calibrated_frame_piece`). Archives can be slow or down for a while; the helpers retry, and for VizieR they fall back to the CfA mirror (`vizier.cfa.harvard.edu`) when the CDS server fails.

## Units and conventions

| quantity | convention | source |
|---|---|---|
| catalogue fluxes | µJy; $m_{AB} = -2.5\log_{10}(F/\mu\mathrm{Jy}) + 23.9$ | photometry cookbook |
| MER mosaics | VIS ADU/s, NISP electrons, EXT arbitrary; $m_{AB} = -2.5\log_{10}(\mathrm{value}) + \mathrm{MAGZERO}$ | MER mosaic card |
| VIS exposures | ADU; `MAGZEROP` + $2.5\log_{10}t_{\mathrm{exp}}$; electrons = ADU × `GAIN` | VIS card |
| NISP exposures | electrons; `ZPAB` per detector | NIR card, headers |
| 1D spectra | flux density erg s⁻¹ cm⁻² Å⁻¹ × `FSCALE`; wavelength Å | SIR card |
| line fluxes, luminosities | erg s⁻¹ cm⁻²; erg s⁻¹; equivalent widths in Å | SPE card |
| surface brightness | mag arcsec⁻² (`mu_max`, `mumax_minus_mag`) | MER catalogue card |
| physical parameters | $\log_{10}(M/M_\odot)$, $\log_{10}$(SFR / $M_\odot$ yr⁻¹) | PHZ L3 card |
| coordinates | ICRS degrees (`RADESYS` = ICRS); mosaics TAN; VIS and NISP exposures TPV | headers |
| HEALPix | NESTED, celestial; VMPZ $N_{\mathrm{side}}$ = 16384; MOCs in NUNIQ coding | headers |
| times | `DATE-OBS` UTC (`TIMESYS` = UTC), `MJD-OBS` | headers |
| magnitudes | AB everywhere (VMPZ depths, `MAGZERO`, `ZPAB`) | headers |

## Known issues

From the [Q1 known issues](https://euclid.esac.esa.int/dr/q1/expsup/Ch15.S2.html) and checks made for these notebooks:

* Fewer than 10% of the Q1 spectra give a reliable redshift, but every spectrum has one; use strict cuts (15.2.1).
* Low-surface-brightness features are mostly removed in the MER mosaics; for LDN 1641 start from the calibrated frames (15.2.2).
* MER flux offsets, NIR PSF-related differences between APER and TEMPLFIT, missing photon noise in EXT errors, wrong APER errors at low coverage, a north–south difference in aperture fluxes, a TEMPLFIT error-column bug, unreliable Sérsic fits for 10 large galaxies, persistence false detections, over-aggressive DECam flags (15.2.3).
* IRSA tables have no PDF columns (photo-z and SPE); use the ESA archive or the FITS files.
* The SIR DQ bit list in the DPDD differs from the `MSK_FLAG_*` keywords in the files.
* The S3 MOC covers 89 deg², more than the catalogued 63.1 deg².
* Some IRSA column descriptions are truncated or missing (e.g. `phz_95_int1` is described as "upper value"); the DPDD cards give the full schema.
* The `TILE_ID` keyword in the SPE lines file of tile 102044185 holds a placeholder value (−9223372036854775808).
* SPE line names in the reference line list are cut to 8 characters, and `spe_line_id` does not match between the line measurements and the line list (object checked); the SPE PDF values are mostly negative with some NaN (scale undocumented).
* IRSA's `euclid_q1_spectro_model_catalog_spe_lines_catalog` repeats the 128-line list once for each of the 292 tiles with SPE results (37,376 rows); use `SELECT DISTINCT`.

## Other data used by the notebooks

| data | used in | where | size | reference |
|---|---|---|---|---|
| OzDES DR2 spectroscopic redshifts (quality flags `q_z` 3–4: more than 95% reliable; 6 = star) | 09 | VizieR `J/MNRAS/496/19` (`helpers.ozdes_redshifts`) | 0.35 MB within 1° of EDF-Fornax | [Lidman et al. 2020](https://arxiv.org/abs/2006.00449) |
| SPT-3G EDF-S cluster catalogue (`xi` = detection significance, `redshift` = −1 if unknown, `m500` in 10¹⁴ M☉/h₇₀) | 12, 13 | [NASA LAMBDA](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_info.html) `spt_3g_euclid/spt3g_edfs_cluster_catalog_A25.fits` | 0.06 MB | [Archipley et al. 2025](https://arxiv.org/abs/2506.00298) |
| SPT-3G EDF-S 150 GHz map (ZEA projection, 0.25′ pixels, CMB temperature in µK, about 1′ resolution) | 12 | NASA LAMBDA `spt_3g_euclid/coadd_map_ZEA_150GHz.fits.gz` | 37 MB | [Archipley et al. 2025](https://arxiv.org/abs/2506.00298) |

Notebooks 12 and 13 keep the SPT-3G clusters that fall inside Q1 according to the CDS MOC (see [MOC coverage maps](#moc-coverage-maps)) and have a redshift, and use the three with the highest `xi`.

## How to cite

* Q1 data (ESA text): "This work has made use of the Euclid Q1 data from the Euclid mission of the European Space Agency (ESA), 2025, https://doi.org/10.57780/esa-2853f3b." Cite the DOI [10.57780/esa-2853f3b](https://doi.org/10.57780/esa-2853f3b) ([ESA Q1 credits](https://www.cosmos.esa.int/web/euclid/q1-data-credits)).
* Data from IRSA: cite the paper and the IRSA DOI of the product (e.g. MER mosaics 10.26131/IRSA601, MER catalogue 10.26131/IRSA602, SIR 1D spectra 10.26131/IRSA616; full list on the [IRSA Q1 overview](https://irsa.ipac.caltech.edu/data/Euclid/docs/overview_q1.html)) and add "This work has made use of the Quick Release (Q1) data from the Euclid mission of the European Space Agency (ESA)."
* Papers: [Euclid Collaboration: Aussel et al. 2025, Q1 data release overview (arXiv:2503.15302)](https://arxiv.org/abs/2503.15302) and the [Q1 papers](https://www.cosmos.esa.int/web/euclid/q1-papers) for the products you use.
* ESA Datalabs users: cite Navarro et al. 2024 ([doi:10.1007/978-981-97-0041-7_1](https://doi.org/10.1007/978-981-97-0041-7_1)).
* Licence: CC BY-NC 3.0 IGO; credit "ESA Euclid/Euclid Consortium/NASA/Q1-2025".

## Official documentation

* [Q1 Data Product Description (DPDD)](https://euclid.esac.esa.int/dr/q1/dpdd/) – file and column definitions; [products in the Q1 archive](https://euclid.esac.esa.int/dr/q1/dpdd/sasdataproducts.html)
* [Q1 Explanatory Supplement](https://euclid.esac.esa.int/dr/q1/expsup/) – processing, [known issues](https://euclid.esac.esa.int/dr/q1/expsup/Ch15.S2.html), archive and Datalabs
* ESA: [Q1 release](https://www.cosmos.esa.int/web/euclid/euclid-q1-data-release), [contents](https://www.cosmos.esa.int/web/euclid/q1-contents), [data access](https://www.cosmos.esa.int/web/euclid/q1-data), [tutorials](https://www.cosmos.esa.int/web/euclid/q1-tutorials-help), [credits](https://www.cosmos.esa.int/web/euclid/q1-data-credits)
* IRSA: [Q1 overview](https://irsa.ipac.caltech.edu/data/Euclid/docs/overview_q1.html), [Euclid tutorials](https://caltech-ipac.github.io/irsa-tutorials/euclid), [cloud access tutorial](https://caltech-ipac.github.io/irsa-tutorials/euclid-cloud-access)
* Papers: [Q1 overview (arXiv:2503.15302)](https://arxiv.org/abs/2503.15302), [VIS instrument (arXiv:2405.13492)](https://arxiv.org/abs/2405.13492), [NISP instrument (arXiv:2405.13493)](https://arxiv.org/abs/2405.13493)
* DR1: [ESA DR1 page](https://www.cosmos.esa.int/web/euclid/data-release-dr1), [DR1 DPDD](https://euclid.esac.esa.int/dr/dr1/dpdd/), [IRSA DR1 overview](https://irsa.ipac.caltech.edu/data/Euclid/docs/overview_dr1.html)
