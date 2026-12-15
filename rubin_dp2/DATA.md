# Rubin Data Preview 2: data products

Reference page for the notebooks in `rubin_dp2/`. Notebook [00](00_download_and_data_products.ipynb) gives a short overview,
and `python download_data.py --examples` fetches one small example of each product; this page lists the details. Facts come from the official documentation ([dp2.lsst.io](https://dp2.lsst.io), the
schema browser [sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html), Rubin technical notes) or from the files
themselves (marked "in the file"). DP2 is proprietary: this page quotes no numbers measured from DP2 data.

## Overview

The Vera C. Rubin Observatory images the southern sky with the 3.2-gigapixel camera LSSTCam in six filters (u g r i z y).
Data Preview 2 (DP2) is the first large LSSTCam data set: commissioning observations from April 2025 to January 2026,
processed with the LSST Science Pipelines v30. It has deep coadded images and catalogues of objects over about 3,000 deg²,
and catalogues of single-visit detections, light curves and asteroids over about 15,000 deg². Only Rubin data-rights holders
may use it.

| Property | Value |
|---|---|
| Release dates | Early DP2 (EDP2): 27 July 2026. Full DP2: planned for 15 December 2026 ([RTN-011](https://rtn-011.lsst.io) v10, [announcement](https://www.rubin.community/t/rtn-011-v10-rubin-early-science-program/12968)) |
| Version | LSST Science Pipelines v30; schema `dp2` version 1.1.1 |
| Observations | LSSTCam, April 2025 – January 2026; 28,698 visits on 131 nights ([observations](https://dp2.lsst.io/overview/observations.html)) |
| Area | ~3,000 deg² with deep coadds and Object; ~15,000 deg² with single-epoch catalogues |
| Fields | wide-fast-deep-like region (RA ≈ 240° → 0° → 30°, ~20° in Dec), 6 deep drilling fields, 12 small fields |
| Bands | u g r i z y; effective wavelengths 372.4, 480.7, 622.1, 755.9, 868.0, 975.3 nm ([LSSTCam](https://lsstcam.lsst.io/#filters)) |
| Depth | mean single-visit 5σ PSF limit (all visits): u 23.37, g 24.12, r 23.58, i 23.32, z 22.65, y 21.68 mag; deep-coadd 5σ PSF depth at the deep-field centres about 25.5–26.7 mag in g, r and i ([Tables 6–7](https://dp2.lsst.io/overview/observations.html)) |
| Seeing | mean PSF FWHM over all visits 1.18″–1.36″ depending on band ([Table 5](https://dp2.lsst.io/overview/observations.html)) |
| Pixel scale | 0.2″ (LSSTCam and the deep coadds) |
| Formats | FITS (images, new LSST layout), Parquet (Butler catalogues), HATS/Parquet (LSDB), HealSparse FITS (maps), zip of JSON (deblender models) |
| Data volume | not stated in the DP2 documentation |
| Access rights | Rubin data-rights holders only ([data policy](https://rubinobservatory.org/for-scientists/data-products/data-policy)) |

**Status on 14 December 2026.** The full DP2 (visit, difference, template and raw images; calibration frames) was not yet released.
The NERSC copy (checked that day) holds the EDP2 catalogues and deep coadds and none of those images.

## Product inventory

"Example file" is what `python download_data.py --examples` writes to `data/` (NERSC route). "–" means no example can be fetched
at NERSC.

| Product | What it is | Format | Typical size | Where to get it | Example file |
|---|---|---|---|---|---|
| [Deep coadd](#deep-coadd-images) | stack of many visits, one patch and band | FITS, 14 HDUs | ~35 MB per file | Butler `deep_coadd`, SIA/SODA; NERSC | `cosmos_deep_coadd_r_9813_45.fits`, `cosmos_deep_coadd_{g,r,i}_60as.fits` |
| [Visit, difference, template, raw images](#full-dp2-images) | single CCD images and templates | FITS | not checked | full DP2 only: Butler, SIA/SODA | – (RSP route, untested) |
| [Object](#object) | objects detected on coadds, 6-band measurements | TAP, Parquet, HATS | 1,248 columns | TAP `dp2.Object`; HATS `object_collection` | `cosmos_2arcmin_object.parquet` |
| [Source](#source) | detections on visit images | TAP, Parquet | ~150–400 MB per visit (Butler) | TAP `dp2.Source`; Butler `source` | `cosmos_source_<visit>_<detector>.parquet` |
| [ForcedSource](#forcedsource) | Object positions measured on every visit/difference image | TAP, Parquet, HATS (nested) | 26 columns | TAP `dp2.ForcedSource`; HATS `objectForcedSource` | `cosmos_20arcsec_forced.parquet` |
| [DiaObject](#diaobject) | variable/transient objects (grouped DiaSources) | TAP, Parquet, HATS | 64 columns | TAP `dp2.DiaObject`; HATS `dia_object_collection` | `cosmos_2arcmin_diaobject.parquet` |
| [DiaSource](#diasource) | detections on difference images | TAP, Parquet, HATS (nested) | 90 columns | TAP `dp2.DiaSource`; HATS `diaSource` | `cosmos_2arcmin_diasource_n5.parquet` |
| [ForcedSourceOnDiaObject](#forcedsourceondiaobject) | DiaObject positions measured on every visit/difference image | TAP, Parquet, HATS (nested) | 26 columns | TAP; HATS `diaObjectForcedSource` | `cosmos_2arcmin_dia_forced_n5.parquet` |
| [SSObject, SSSource](#ssobject-and-sssource) | known asteroids and their detections | TAP, Parquet | 57 MB / 2.4 GB (one Butler file each) | TAP `dp2.SSObject`, `dp2.SSSource` | `dp2_ssobject_sample.parquet`, `dp2_sssource_most_observed.parquet` |
| [MPC tables](#mpc-tables) | copies of Minor Planet Center tables | TAP only | 53 / 10 / 9 columns | TAP `dp2.mpc_orbits`, ... | – (RSP route, untested) |
| [ShearObject](#shearobject) | weak-lensing shapes (metadetection) | TAP, Parquet | up to ~400 MB per tract (Butler) | TAP `dp2.ShearObject`; Butler `object_shear_all` | `cosmos_2arcmin_shear.parquet` |
| [IsolatedStarStellarMotions](#isolatedstarstellarmotions) | proper motions and parallaxes | TAP, Parquet | up to a few MB per tract (Butler) | TAP; Butler `isolated_star_stellar_motions` | `cosmos_10arcmin_stellar_motions.parquet` |
| [Visit](#visit) | one row per visit | TAP, Parquet | 3.8 MB (one file) | TAP `dp2.Visit`; Butler `visit_table` | `dp2_visit_table.parquet` |
| [VisitDetector](#visitdetector) | one row per CCD image | TAP, Parquet | 1.3 GB (one file) | TAP `dp2.VisitDetector`; NERSC `public-files/visit_detector.parquet` | `cosmos_visit_detector.parquet` |
| [visit_summary](#visit_summary) | per-visit table with PSF, WCS, calibration of each CCD | FITS (Butler only) | ~40 MB per visit | Butler `visit_summary` | `cosmos_visit_summary_<visit>.fits` (table HDU only) |
| [CoaddPatches](#coaddpatches) | centre and outline of each patch | TAP only | 5 columns | TAP `dp2.CoaddPatches` | – (RSP route, untested) |
| [deep_coadd_input_summary](#deep_coadd_input_summary) | which CCD images went into each coadd | Parquet (Butler only) | 197 MB (one file) | Butler | `cosmos_deep_coadd_inputs_9813_45.parquet` |
| [Survey property maps](#survey-property-maps) | depth, exposure time, PSF ... maps of the coadds | HealSparse FITS (Butler only) | 0.6–6 GB per map and band | Butler | `cosmos_psf_maglim_r.parquet`, `cosmos_exposure_time_r.parquet` |
| [Photometric redshifts](#photometric-redshifts) | 6 photo-z methods per Object | HATS only | 51 columns | HATS `object_photoz` | `cosmos_2arcmin_photoz.parquet` |
| [Deblender models](#deblender-models) | scarlet models of blends | zip of JSON (Butler only) | ~17 MB per patch | Butler `object_scarlet_models` | `cosmos_scarlet_blend_9813_45.zip` |
| [Standard passbands](#standard-passbands) | throughput vs wavelength, ugrizy | Parquet (Butler only) | 0.7 MB per band | Butler `standard_passband` | `dp2_standard_passbands.parquet` |
| [Sky map](#sky-map) | tract/patch/cell grid `lsst_cells_v2` | Butler `skyMap` | – | Butler; geometry in every coadd file | (inside the deep coadd file) |
| [HiPS maps](#hips-maps-and-filter-transformations) | zoomable colour images | HiPS | – | RSP Portal | – |
| Column descriptions | official schema of all TAP tables | YAML → CSV | 0.25 MB | GitHub `lsst/sdm_schemas` (public) | `dp2_schema_columns.csv` |
| HATS sky map | Object rows per HEALPix pixel | FITS | 0.1 MB | HATS `object_collection` | `dp2_object_skymap_order6.fits` |

Typical sizes of Butler files were read from the NERSC copy.

## Products

### Sky map

* Coadds use the sky map `lsst_cells_v2` (not the DP1 one). It tiles the sky in **tracts** of ~1.66° × 1.66° (2.8 deg²),
  each a 30000 × 30000-pixel tangent-plane grid at 0.2″ (in the file).
* Each tract has 10 × 10 **patches** (~122 arcmin² each); patch number = `10 × row + column` (in the file: patch 45 has
  index [4, 5]). Patch numbers repeat in every tract: always use (tract, patch).
* Each patch is coadded in 22 × 22 **cells** of 150 × 150 pixels. A coadd file covers the 3000 × 3000-pixel inner patch plus
  one cell (150 pixels) on each side: 3300 × 3300 pixels.
* Tracts and patches overlap slightly. An object belongs to the patch whose inner region contains it.
* Access: Butler dataset `skyMap` (needs `lsst.skymap`); patch outlines in TAP table [`CoaddPatches`](#coaddpatches); the geometry of
  one patch is in the `JSON` HDU of each deep coadd file (`patch`, `sky_projection`).

Sources: [skymap](https://dp2.lsst.io/products/maps/skymap.html), [coaddition](https://dp2.lsst.io/processing/coaddition/index.html).

### Deep coadd images

**What.** The inverse-variance-weighted mean of the calibrated, background-subtracted visit images of one patch in one band.
Coadds are built cell by cell: a visit contributes to a 150-pixel cell only if it covers the whole cell, so the PSF is
constant within a cell. Input visits need PSF FWHM < 1.7″, ellipticity < 0.2 and effective exposure time ≥ 0.75 × the real one
([coaddition](https://dp2.lsst.io/processing/coaddition/index.html)).

**Access.** Butler dataset type `('deep_coadd', {band, skymap, tract, patch}, CellCoadd)`; SIA/TAP `ivoa.ObsCore` with
`dataproduct_subtype = 'lsst.deep_coadd'`, calibration level 3; SODA cutouts (`cutout-sync-maskedimage`).
NERSC: `/global/cfs/cdirs/lsst/shared/rubin/rucio/dp2/LSSTCam/runs/DRP/DP2/v30_0_8/DM-55060/deep_coadd_rewrite/20260618T031503Z/deep_coadd/<tract>/<patch>/<band>/`.
925,460 Butler datasets ([deep coadd page](https://dp2.lsst.io/products/images/deep_coadd.html)).

**File name** (Butler files):
`deep_coadd_<tract>_<patch>_<band>_lsst_cells_v2_<run>.fits`, where `<run>` is the processing collection with `/` replaced by `_`
(e.g. `LSSTCam_runs_DRP_DP2_v30_0_8_DM-55060_deep_coadd_rewrite_20260618T031503Z`).

**Structure** (in the file; FITS "new LSST image format", [description](https://dp2.lsst.io/products/images/new_lsst_image_format.html)).
The image planes are tile-compressed (astropy decompresses them and can read sub-regions with `.section`).

| HDU | Name | Shape / rows | Type | Content |
|---|---|---|---|---|
| 0 | `PRIMARY` | – | header only | provenance keywords (below) |
| 1 | `IMAGE` | 3300 × 3300 | float32 | sky flux, `BUNIT = nJy` per pixel, background subtracted; TAN WCS |
| 2 | `MASK` | 3300 × 3300 | int32 | bit mask (table below); bit names in `MSKNnnnn`, values `MSKMnnnn`, meanings `MSKDnnnn` |
| 3 | `VARIANCE` | 3300 × 3300 | float32 | noise² per pixel, `BUNIT = nJy2` |
| 4 | `MASK_FRACTIONS/REJECTED` | 3300 × 3300 | float32 | summed weights of the input pixels that had the named input mask condition (lsst.images schema: "an image of the weights sums of that plane") |
| 5 | `NOISE_REALIZATIONS/0` | 3300 × 3300 | float32 | a simulated noise image (noise realization) of the coadd; inaccurate in DP2, see known issues |
| 6 | `PSF` | 22 × 22 × 35 × 35 | float64 | one 35 × 35-pixel PSF image per cell (normalised to a sum of ~1) |
| 7 | `APERTURE_CORRECTIONS/TABLE` | 484 rows × 64 | table | per cell (`cell_i`, `cell_j`), the aperture correction of each photometry algorithm |
| 8 | `PROVENANCE/INPUTS` | one row per input CCD image | table | `visit`, `detector`, `day_obs`, polygon (`n_vertices`, `x_vertices`, `y_vertices` in tract pixels) |
| 9 | `PROVENANCE/CONTRIBUTIONS` | one row per (cell, input) | table | `cell_i`, `cell_j`, `visit`, `detector`, `overlaps_center`, `overlap_fraction`, `unmasked_fraction`, `weight`, `psf_shape_xx/yy/xy` (pixel²), `psf_shape_flag` |
| 10 | `BACKGROUND/FIELDS/PRETTY/DATA` | 52 × 52 | float32 | "pretty" background model (for colour pictures; not for measurements) |
| 11 | `BACKGROUND/FIELDS/OBJECT/DATA` | 26 × 26 | float32 | part of the "object" background that was subtracted |
| 12 | `JSON` | 1 row | bytes | JSON description of the whole file (keys below) |
| 13 | `INDEX` | one row per HDU | table | byte offsets of every HDU (`EXTNAME`, `HDRADDR`, `DATADDR`, `DATSIZE`, ...) |

Primary header keywords (in the file):

| Keyword | Meaning |
|---|---|
| `FMTVER` | FITS container layout version |
| `INDXADDR`, `INDXSIZE` | byte offset and size of the `INDEX` HDU |
| `JSONADDR`, `JSONSIZE` | byte offset and size of the `JSON` HDU |
| `TELESCOP`, `INSTRUME`, `ORIGIN` | `Rubin:Simonyi`, `LSSTCam`, `NSF-DOE Vera C. Rubin Observatory` |
| `DATE` | UTC date the HDU was written |
| `LSST BUTLER DATASETTYPE`, `LSST BUTLER DATAID BAND/PATCH/SKYMAP/TRACT` | what the file is (HIERARCH keywords) |
| `LSST BUTLER RUN`, `LSST BUTLER ID`, `LSST BUTLER INPUT n ...` | processing collection, unique dataset ID and inputs |
| `DATAMODL` | URL of the data-model schema, e.g. `https://images.lsst.io/schemas/cell_coadd-1.0.0` |

Image header (WCS) keywords: `CTYPE1/2 = RA---TAN / DEC--TAN` (gnomonic projection), `CRVAL1/2` (RA, Dec of the reference point,
deg), `CRPIX1/2` (reference pixel, 1-based), `PC1_1`, `PC2_2` (±5.5556 × 10⁻⁵ deg = 0.2″ per pixel), `CUNIT = deg`, `RADESYS = ICRS`.
A second, linear WCS (`CTYPE1A = LINEAR`, `CRVAL1A`, `CRVAL2A`) gives the position of the file in tract pixels.

`JSON` tree, top-level keys (in the file): `butler_info` (dataset ID, data ID, run, inputs), `image`, `mask` (incl. the list of
planes with descriptions), `variance`, `sky_projection` (tract frame and exact pixel-to-sky mapping), `mask_fractions`,
`noise_realizations`, `band`, `psf` (cell grid), `aperture_corrections`, `patch` (`id`, `index`, `inner_bbox`, cell bbox and shape),
`provenance` (column descriptions of the provenance tables, `physical_filter`), `backgrounds` (descriptions; `subtracted = object`).

Mask planes of deep and template coadds ([mask planes](https://dp2.lsst.io/products/masks/deep_coadd_mask_planes.html); bit values
as in the DP2 deep coadd headers; "bit values are assigned dynamically and may change", so always read them from the header):

| Bit value | Plane (legacy name) | Meaning |
|---|---|---|
| 1 | `NO_DATA` | no data for this pixel (patch edges, no input, or all inputs masked); ignore these pixels |
| 2 | `INTERPOLATED` (`INTRP`) | value interpolated from nearby good pixels |
| 4 | `COSMIC_RAY` (`CR`) | a cosmic ray affected this pixel on at least one input (and was interpolated) |
| 8 | `SATURATED` (`SAT`) | more than 10 % of the potential inputs were saturated here; implies REJECTED |
| 16 | `DETECTION_EDGE` (`EDGE`) | too close to the patch edge for detection |
| 32 | `CLIPPED` | probable artefact found by comparing warps, excluded here; implies REJECTED |
| 64 | `REJECTED` | at least one input visit was left out at this pixel because of masking; implies INEXACT_PSF |
| 128 | `DETECTED` | part of a detected source footprint |
| 256 | `INEXACT_PSF` | the inputs at this pixel differ from those of the cell PSF; covers a large area, not a good general cut |

Template (non-cell) coadds also carry `BAD`, `SUSPECT`, `CROSSTALK`, `DETECTED_NEGATIVE`, `NOT_DEBLENDED`, `UNMASKED_NAN` and
`SENSOR_EDGE` (provisional list, not verified against released data, per the same page).

**Read it.**

```python
from astropy.io import fits
from astropy.wcs import WCS
with fits.open("data/cosmos_deep_coadd_r_9813_45.fits") as hdul:
    hdul.info()
    image = hdul["IMAGE"].section[1000:1300, 1000:1300]          # nJy, reads only these pixels
    wcs = WCS(hdul["IMAGE"].header)
    bits = {hdul["MASK"].header[k]: hdul["MASK"].header[k.replace("MSKN", "MSKM")]
            for k in hdul["MASK"].header if k.startswith("MSKN")}
```

**Caveats.** The subtracted "object" background is fitted on small scales (128-pixel bins) and removes some light of large
objects; background is also oversubtracted in dense regions. `INEXACT_PSF` covers a large fraction of each coadd. Some cells are empty.
15 visibly bad visits went into coadds. The noise realizations are inaccurate where pixels are `CLIPPED`
([known issues](https://dp2.lsst.io/overview/known_issues.html#coadds)).

### Full DP2 images

Visit, difference, template and raw images, and calibration frames, are part of the full DP2 release (planned for
15 December 2026). They were **not** in EDP2 and are **not** in the NERSC copy (checked 14 December 2026); their
file names and headers could therefore not be checked.

| Product | What | Butler dataset type {dimensions}, storage class | SIA `dataproduct_subtype`, calib level | Pixels | Butler datasets |
|---|---|---|---|---|---|
| `visit_image` | one processed, calibrated CCD image of one visit ("science" or "direct" image) | `visit_image` {band, instrument, day_obs, detector, physical_filter, visit}, `VisitImage` | `lsst.visit_image`, 2 | image nJy, variance nJy², mask | 4,988,654 |
| `difference_image` | visit image minus the warped, PSF-matched, scaled template | `difference_image` {same as visit_image}, `DifferenceImage` | `lsst.difference_image`, 3 | image nJy, variance nJy², mask | 3,552,364 |
| `template_coadd` | coadd of the best-seeing visits, per patch and band | `template_coadd` {band, skymap, tract, patch}, `ExposureF` | `lsst.template_coadd`, 3 | image nJy, variance nJy², mask | 890,585 |
| `raw` | camera readout of one CCD, unprocessed | `raw` {band, instrument, day_obs, detector, group, physical_filter, exposure}, `Exposure` | `lsst.raw`, 1 | image only, ADU | 5,339,820 |
| calibrations | bias, dark, flat, defects, crosstalk, linearizer, PTC, brighter-fatter kernel | e.g. `bias` {instrument, detector}, `flat` {band, instrument, detector, physical_filter} | – | – | – |

Notes from the product pages ([images](https://dp2.lsst.io/products/images/index.html)): visit images are rotated (x, y are not
aligned with RA, Dec) and their pixel scale varies with position; difference images contain positive and negative residuals;
raw images should not be used for science. The visit/difference-image mask-plane page "will be updated when the full DP2 is released".
`helpers.rsp_image_cutout()` requests a cutout of any of these through SODA (untested).

### Object

**What.** One row per astrophysical object detected (S/N > 5) on the deep coadds of any band, with forced measurements in all six
bands at the reference-band position. Only deblended "children" are listed. Fluxes are calibrated but not corrected for Milky Way dust.
TAP `dp2.Object`: 1,248 columns, 786,420,720 rows. Butler `('object', {skymap, tract}, ArrowAstropy)`, one Parquet file per tract
(2,174 files). HATS `object_collection` (adds `{band}_kronMag(Err)`; per-band `ra/dec` and `epoch` stored as float32)
([Object page](https://dp2.lsst.io/products/catalogs/object.html), [HATS changes](https://docs.lsdb.io/en/latest/tutorials/rubin_dp2_release.html)).

**Column families** (`{band}` = u, g, r, i, z, y):

| Family | Columns | Unit | Meaning |
|---|---|---|---|
| IDs, position | `objectId`, `parentObjectId`, `tract`, `patch`, `coord_ra`, `coord_dec` (+ errors), `refBand`, `{band}_ra`, `{band}_dec` | deg | position from the reference band (priority i, r, z, y, g, u) |
| PSF flux | `{band}_psfFlux`, `{band}_psfFluxErr`, `{band}_psfMag` | nJy, mag | point-source flux; use for stars and quasars |
| Unforced PSF flux | `{band}_free_psfFlux` | nJy | measured independently in each band (not at the reference position) |
| CModel | `{band}_cModelFlux`, `{band}_cModelMag`, `{band}_cModel_devFlux`, `{band}_cModel_expFlux`, `{band}_cModel_fracDev`, `{band}_free_cModelFlux` | nJy | exponential + de Vaucouleurs galaxy model; total galaxy flux |
| Kron | `{band}_kronFlux`, `{band}_kronRad` | nJy, pixel | flux in an ellipse of 2.5 Kron radii |
| GAaP | `{band}_gaapPsfFlux`, `{band}_gaap0p7Flux`, `{band}_gaap1p0Flux` | nJy | Gaussian-aperture fluxes after matching the PSF in all bands; good for colours |
| Apertures | `{band}_ap03Flux` … `{band}_ap70Flux` (radii 3, 6, 9, 12, 17, 25, 35, 50, 70 pixels) | nJy | circular aperture fluxes |
| Sérsic, exponential (multi-band fits) | `{band}_sersicFlux`, `{band}_exponentialFlux`, `sersic_*`, `exponential_*` (positions, sizes, index) | nJy, deg, pixel | multi-band galaxy model fits |
| Shapes | `shape_xx/yy/xy`, `{band}_ixx/iyy/ixy`, `{band}_hsmShapeRegauss_e1/e2`, `{band}_moments_*` | pixel² | second moments and shape measurements |
| Star/galaxy | `refExtendedness`, `{band}_extendedness` (0 or 1), `{band}_sizeExtendedness`, `{band}_model_extendedness`, `griz_model_extendedness` (0–1) | – | point-like (0) or extended (1); not validated for star/galaxy separation |
| Deblending | `detect_isIsolated`, `deblend_blendNChild`, `deblend_*`, `{band}_blendedness` | – | blend information |
| Conditions | `ebv`, `{band}_epoch`, `{band}_inputCount`, `{band}_psfModel_TwoGaussian_*` | mag, d | SFD98 E(B−V); mean epoch (MJD TAI); number of inputs; PSF model |
| Flags | `{band}_psfFlux_flag`, `{band}_cModel_flag`, `{band}_kronFlux_flag`, `{band}_gaapFlux_flag`, `{band}_pixelFlags_*`, `{band}_invalidPsfFlag`, `calib_*` | bool | True = problem (below) |

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). Key columns (all 1,248: schema browser):

| Column | Unit | Type | Description |
|---|---|---|---|
| `objectId` |  | long | Unique id. Unique ObjectID |
| `parentObjectId` |  | long | Unique ID of parent source. Reference band. |
| `coord_ra` | deg | double | Fiducial ICRS Right Ascension of centroid used for database indexing |
| `coord_dec` | deg | double | Fiducial ICRS Declination of centroid used for database indexing |
| `tract` |  | long | Skymap tract ID |
| `patch` |  | long | Skymap patch ID |
| `refBand` |  | char | Reference band - parameters measured on coadds of this band were used for multi-band forced photometry |
| `ebv` | mag | float | E(B-V) at coord_ra/coord_dec per Schlegel, Finkbeiner & Davis (1998) |
| `r_psfFlux` | nJy | float | Flux derived from using the PSF model as a weight function. Forced on r-band. |
| `r_psfFluxErr` | nJy | float | Flux uncertainty derived from using the PSF model as a weight function. Forced on r-band. |
| `r_psfMag` | mag | float | AB magnitude of the r-band psfFlux. |
| `r_free_psfFlux` | nJy | float | Flux derived from using the PSF model as a weight function. Measured on r-band. |
| `r_cModelFlux` | nJy | float | Flux from the final CModel fit. Forced on r-band. |
| `r_kronFlux` | nJy | float | Flux measured within an elliptical aperture 2.5 times the Kron radius. Measured on r-band. |
| `r_gaap1p0Flux` | nJy | float | GAaP Flux with 1.0 arcsec aperture after reconvolving the image to a Gaussian PSF larger than the original by a factor of 1.15. Forced on r-band. |
| `r_ap12Flux` | nJy | float | Flux within 12.0-pixel radius aperture. Forced on r-band. |
| `r_sersicFlux` | nJy | float | r-band flux from the multiband Gaussian mixture Sersic approximation model fit. |
| `refExtendedness` |  | float | Flux-ratio measure of whether an object is point-like (0) or extended (1). Reference band. |
| `r_extendedness` |  | float | PSF to cModel flux-ratio measure of whether an object is point-like (0) or extended (1). Measured on r-band; values are either 0 or 1. |
| `r_sizeExtendedness` |  | float | Moments-based comparison of source size to the local PSF to estimate whether an object is point-like (0) or extended (1). Measured on r-band; values range from 0 to 1. |
| `griz_model_extendedness` |  | float | Gaussian mixture Sersic approximation model flux- and size-based estimate of whether the object is extended (resolved) or not, from 0 (compact) to 1 (extended). Uses griz-band fluxes; values range from 0 to 1. |
| `r_epoch` | d | double | Mean epoch of the object in the r-band coadd in MJD TAI |
| `r_inputCount` |  | int | Number of images contributing at center, not including any clipping. Forced on r-band. |
| `detect_isIsolated` |  | boolean | This source is not a part of a blend. |
| `deblend_blendNChild` |  | int | Number of children in the deconvolved parent source that this source was deblended from. |
| `shape_xx` | pixel\*\*2 | float | Gaussian-weighted adaptive moments. Reference band. |
| `r_psfFlux_flag` |  | boolean | General Failure Flag. Forced on r-band. |
| `r_cModel_flag` |  | boolean | Flag set if the final CModel fit (or any previous fit) failed. Forced on r-band. |
| `r_invalidPsfFlag` |  | boolean | This object has an invalid PSF (usually no inputs). Measured on r-band. |
| `r_pixelFlags_saturatedCenter` |  | boolean | Saturated pixels were rjected from near this object's center, but would otherwise have contributed more than 10% of at least one pixel. Measured on r-band. |
| `r_pixelFlags_nodata` |  | boolean | No pixel data was available in this band for this object. Measured on r-band. |

**Flags** ([flag definitions](https://dp2.lsst.io/products/flags/flag_definitions.html)). True means the condition occurred.
`pixelFlags_X` is set if any footprint pixel has mask bit X; `pixelFlags_XCenter` if a pixel in the central 3 × 3 box has it.

| Flag | Meaning when True |
|---|---|
| `{band}_psfFlux_flag`, `{band}_cModel_flag`, `{band}_kronFlux_flag`, `{band}_gaapFlux_flag`, `{band}_apNNFlux_flag` | that measurement failed; do not use it |
| `{band}_free_psfFlux_flag`, `{band}_free_cModelFlux_flag` | the unforced measurement failed |
| `{band}_invalidPsfFlag` | invalid PSF model; exclude |
| `{band}_pixelFlags_saturated(Center)` | saturated pixels (more than 10 % of inputs) |
| `{band}_pixelFlags_cr(Center)`, `_interpolated(Center)` | cosmic ray / interpolated pixels |
| `{band}_pixelFlags_clipped(Center)` | artefact rejection removed inputs |
| `{band}_pixelFlags_inexact_psf(Center)` | PSF discontinuous here; covers a large area, not a general cut |
| `{band}_pixelFlags_nodata` | no pixel data in this band |
| `{band}_extendedness_flag`, `{band}_sizeExtendedness_flag` | classifier failed (`model_extendedness` has no flag) |
| `shape_flag`, `coord_flag`, `sersic_*_flag`, `exponential_*_flag` | shape / centroid / model fit failed |
| `{band}_inputCount_flag` | could not count the inputs |

Deprecated in Object (do not cut on them): `pixelFlags_bad`, `pixelFlags_edge`, `pixelFlags_suspect(Center)`, `pixelFlags_offimage`,
`pixelFlags_sensor_edge(Center)`. Suggested cuts ([flag usage](https://dp2.lsst.io/products/flags/flag_usage.html)):
`{band}_inputCount > 0`, `{band}_psfFlux_flag = 0` (or the flag of your flux), `{band}_invalidPsfFlag = 0`,
`{band}_pixelFlags_saturatedCenter = 0`, `{band}_pixelFlags_interpolatedCenter = 0`.

**Read it.**

```python
import helpers
helpers.configure("nersc")
cat = helpers.open_hats("object_collection", columns=["objectId", "coord_ra", "coord_dec", "r_psfFlux", "r_cModelFlux"],
                        ra=150.119, dec=2.206, radius_arcsec=60)
objects = helpers.compute(cat)                                   # pandas DataFrame
objects["r_mag"] = helpers.njy_to_abmag(objects["r_psfFlux"])
```

**Caveats** ([known issues](https://dp2.lsst.io/overview/known_issues.html)): wrong reference band for some blended objects
(affects `coord_*`, shapes, `refExtendedness` and the forced fluxes; `refBand = 'i'` is likely unaffected; unforced and Sérsic fluxes
are not affected); `{band}_inputCount` counts all overlapping visits, not those used; `{band}_blendedness` and some `deblend_*` values
are wrong (use `deblend_blendNChild == 1 | detect_isIsolated`); `sersic_reff_*` and `exponential_reff_*` are too small by 2 ln 2;
`{band}_ap12FluxErr` is sometimes NaN; galaxy RA has a magnitude-dependent bias; rare duplicates or missing objects at patch borders;
AB offsets (see [Units](#units-and-conventions)).

### Source

**What.** One row per detection (S/N > 5) on a visit image, measured with PSF and Gaussian models. TAP `dp2.Source`: 154 columns,
17,566,180,086 rows. Butler `('source', {band, instrument, day_obs, physical_filter, visit}, ArrowAstropy)`: one Parquet file per visit
(28,589 files; ~150–400 MB each at NERSC). The Butler file has 156 columns: `coord_ra`, `coord_dec` duplicate `ra`, `dec` and are
omitted from TAP ([Source page](https://dp2.lsst.io/products/catalogs/source.html)).

File name: `source_LSSTCam_<band>_<physical_filter>_<visit>_<run>.parq`, in `.../stage4/<time stamp>/source/<day_obs>/<band>/<physical_filter>/<visit>/`.

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). Key columns (all 154: schema browser):

| Column | Unit | Type | Description |
|---|---|---|---|
| `sourceId` |  | long | Unique id. Unique Source ID. Primary Key. |
| `visit` |  | long | Id of the visit where this source was measured. |
| `detector` |  | short | Id of the detector where this source was measured. |
| `band` |  | char | Name of the band used to take the exposure where this source was measured. Abstract filter that is not associated with a particular instrument |
| `physical_filter` |  | char | ID of physical filter, the filter associated with a particular instrument. |
| `ra` | deg | double | Position in right ascension. |
| `dec` | deg | double | Position in declination. |
| `x` | pixel | double | Centroid from Sdss Centroid algorithm |
| `y` | pixel | double | Centroid from Sdss Centroid algorithm |
| `parentSourceId` |  | long | Unique ID of parent source |
| `psfFlux` | nJy | double | Flux derived from linear least-squares fit of psf model forced on the calexp |
| `psfFluxErr` | nJy | double | Uncertainty on the flux derived from linear least-squares fit of psf model forced on the calexp |
| `calibFlux` | nJy | double | Flux within 12.0-pixel radius aperture |
| `gaussianFlux` | nJy | double | Flux from Gaussian Flux algorithm |
| `ap12Flux` | nJy | double | Flux within 12.0-pixel radius aperture |
| `apFlux_12_0_instFlux` | count | double | Flux within 12.0-pixel radius aperture |
| `extendedness` |  | double | PSF to cModel flux-ratio measure of whether an object is point-like (0) or extended (1); values are either 0 or 1. |
| `sizeExtendedness` |  | double | Moments-based measure of a source to be a galaxy. |
| `ixx` | pixel\*\*2 | double | HSM moments |
| `sky_source` |  | boolean | Sky objects quasi-randomly placed with no detection footprints or bad pixels within an 8-pixel radius. Used for measurement of background and noise properties. |
| `psfFlux_flag` |  | boolean | Failure to derive linear least-squares fit of psf model forced on the calexp |
| `centroid_flag` |  | boolean | General Failure Flag |
| `pixelFlags_edge` |  | boolean | Source is on the edge of an exposure region (masked EDGE) |
| `pixelFlags_saturatedCenter` |  | boolean | Saturated pixel in the Source center |
| `pixelFlags_bad` |  | boolean | Bad pixel in the Source footprint |
| `invalidPsfFlag` |  | boolean | Source has an invalid psf. |
| `calib_photometry_used` |  | boolean | Set if source was used in photometric calibration |
| `calib_psf_used` |  | boolean | Flag set if the source was actually used for PSF determination, as determined by the |

```python
import pandas as pd
sources = pd.read_parquet("data/cosmos_source_2025121800210_95.parquet")
sources = sources[~sources["sky_source"] & ~sources["psfFlux_flag"]]
```

**Caveats.** `sky_source = True` rows are empty-sky positions for noise measurement, not sources. `*_instFlux` columns are in counts
(uncalibrated); the others are nJy. `pixelFlags_edge`, `pixelFlags_bad`, `pixelFlags_suspect` are valid here (unlike in Object).
Query TAP with a spatial constraint or `sourceId`.

### ForcedSource

**What.** Forced PSF photometry at the position of every Object on every visit image (`psfFlux`) and difference image
(`psfDiffFlux`), whether or not anything was detected. No deblending on visit images. TAP `dp2.ForcedSource`: 44,727,948,693 rows.
Butler `('object_forced_source', {skymap, tract, patch}, ArrowAstropy)`, sharded by patch (192,147 files). HATS: nested column
`objectForcedSource` of `object_collection`, with extra `coord_ra/dec`, `midpointMjdTai`, `psfMag(Err)` and
`psf(Diff)FluxErr_corrected(_flag)` (errors rescaled so that non-variable objects have reduced χ² ≈ 1; Malanchev et al. 2026)
([ForcedSource page](https://dp2.lsst.io/products/catalogs/forced_source.html)).

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). All columns:

| Column | Unit | Type | Description |
|---|---|---|---|
| `objectId` |  | long | Unique Object ID. Primary Key of the Object Table |
| `parentObjectId` |  | long | Unique ObjectId of the parent of the ObjectId in context of the deblender. |
| `visit` |  | long | Id of the visit where this source was measured. |
| `detector` |  | short | Id of the detector where this source was measured. |
| `band` |  | char | Abstract filter that is not associated with a particular instrument |
| `psfFlux` | nJy | float | Flux derived from linear least-squares fit of psf model forced on the calexp |
| `psfFluxErr` | nJy | float | Uncertainty on the flux derived from linear least-squares fit of psf model forced on the calexp |
| `psfFlux_flag` |  | boolean | Failure to derive linear least-squares fit of psf model forced on the calexp |
| `psfDiffFlux` | nJy | float | Flux derived from linear least-squares fit of psf model forced on the image difference |
| `psfDiffFluxErr` | nJy | float | Uncertainty on the flux derived from linear least-squares fit of psf model forced on the image difference |
| `psfDiffFlux_flag` |  | boolean | Failure to derive linear least-squares fit of psf model forced on the image difference |
| `diff_PixelFlags_nodataCenter` |  | boolean | Source center is outside usable region on image difference (masked NO_DATA) |
| `pixelFlags_bad` |  | boolean | Bad pixel in the Source footprint |
| `pixelFlags_cr` |  | boolean | Cosmic ray in the Source footprint |
| `pixelFlags_crCenter` |  | boolean | Cosmic ray in the Source center |
| `pixelFlags_edge` |  | boolean | Source is on the edge of an exposure region (masked EDGE) |
| `pixelFlags_interpolated` |  | boolean | Interpolated pixel in the Source footprint |
| `pixelFlags_interpolatedCenter` |  | boolean | Interpolated pixel in the Source center |
| `pixelFlags_nodata` |  | boolean | Source is outside usable exposure region (masked NO_DATA) |
| `pixelFlags_saturated` |  | boolean | Saturated pixel in the Source footprint |
| `pixelFlags_saturatedCenter` |  | boolean | Saturated pixel in the Source center |
| `pixelFlags_suspect` |  | boolean | Sources footprint includes suspect pixels |
| `pixelFlags_suspectCenter` |  | boolean | Sources center is close to suspect pixels |
| `invalidPsfFlag` |  | boolean | Source has an invalid PSF. |
| `tract` |  | long | Skymap tract ID |
| `patch` |  | long | Skymap patch ID |

```python
lc = helpers.object_lightcurves(150.119, 2.206, 20, "cosmos_20arcsec_forced.parquet")   # one row per (object, visit)
lc = lc[helpers.good_forced(lc)]
```

**Caveats.** On TAP, query by `objectId`, never by position (no coordinates in TAP). About 3 % of visit images in the coadd area
have no ForcedSources. Per-measurement cuts: `psfFlux_flag = 0`, `invalidPsfFlag = 0`, `pixelFlags_saturatedCenter = 0`; for
difference fluxes also `psfDiffFlux_flag = 0`, `diff_PixelFlags_nodataCenter = 0`.

### DiaObject

**What.** Transient or variable objects: DiaSources associated within 1″, with per-band summaries of their difference-image fluxes.
Created only in the inner tract/patch regions. TAP `dp2.DiaObject`: 64 columns, 232,004,216 rows. Butler `('dia_object', {skymap, tract})`.
HATS `dia_object_collection` (adds `tract`; nested `diaSource` and `diaObjectForcedSource`)
([DiaObject page](https://dp2.lsst.io/products/catalogs/dia_object.html)).

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). Per-band columns collapsed to `{band}_...`:

| Column | Unit | Type | Description |
|---|---|---|---|
| `diaObjectId` |  | long | Unique identifier of this DiaObject. |
| `ra` | deg | double | Right Ascension coordinate of the position of the DiaObject. |
| `dec` | deg | double | Declination coordinate of the position of the DiaObject. |
| `nDiaSources` |  | long | Total number of DiaSources associated with this DiaObject. |
| `{band}_psfFluxMean` | nJy | double | Weighted mean point-source model magnitude for {band} filter. |
| `{band}_psfFluxMeanErr` | nJy | double | Standard error of u_psfFluxMean. |
| `{band}_psfFluxSigma` | nJy | double | Standard deviation of the distribution of u_psfFlux. |
| `{band}_psfFluxNdata` |  | int | The number of {band}-band data points. |
| `{band}_scienceFluxMean` | nJy | double | Weighted mean forced photometry flux for {band} filter. |
| `{band}_scienceFluxMeanErr` | nJy | double | Standard error of u_scienceFluxMean. |
| `{band}_psfFluxMin` | nJy | double | Minimum observed {band} band fluxes. |
| `{band}_psfFluxMax` | nJy | double | Maximum observed {band} band fluxes. |
| `{band}_psfFluxMaxSlope` | nJy/d | double | Maximum slope between {band} band flux obsevations max(delta_flux/delta_time). |
| `{band}_psfFluxErrMean` | nJy | float | Mean of the {band} band flux errors. |

**Caveats.** DiaObject densities show grid patterns from PSF discontinuities at chip gaps, and detections in bright-star halos and diffraction spikes are often bogus.

### DiaSource

**What.** Detections (S/N > 5) on difference images: PSF-fit and forced PSF fluxes on the difference image, aperture and trailed-source
fluxes, and forced flux on the visit image (`scienceFlux`). No cut on `reliability` was applied. TAP `dp2.DiaSource`: 90 columns,
1,000,825,975 rows. Butler `('dia_source', {skymap, tract})`. HATS: nested `diaSource` in `dia_object_collection` (excludes DiaSources
without a DiaObject, e.g. those of asteroids) ([DiaSource page](https://dp2.lsst.io/products/catalogs/dia_source.html)).

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). Key columns:

| Column | Unit | Type | Description |
|---|---|---|---|
| `diaSourceId` |  | long | Unique identifier of this DiaSource. |
| `diaObjectId` |  | long | Id of the diaObject this source was associated with, if any. If not, it is set to 0 |
| `ssObjectId` |  | long | Id of the ssObject this source was associated with, if any. If not, it is set to 0 |
| `visit` |  | long | Id of the visit where this diaSource was measured. |
| `detector` |  | short | Id of the detector where this diaSource was measured. |
| `band` |  | char | Filter band this source was observed with. |
| `midpointMjdTai` | d | double | Effective mid-visit time for this diaSource, expressed as Modified Julian Date, International Atomic Time. |
| `ra` | deg | double | Right ascension coordinate of the center of this diaSource. |
| `dec` | deg | double | Declination coordinate of the center of this diaSource. |
| `psfFlux` | nJy | float | Flux for Point Source model. Note this actually measures the flux difference between the template and the visit image. |
| `psfFluxErr` | nJy | float | Uncertainty of psfFlux. |
| `scienceFlux` | nJy | float | Forced photometry flux for a point source model measured on the visit image centered at DiaSource position. |
| `scienceFluxErr` | nJy | float | Estimated uncertainty of scienceFlux. |
| `templateFlux` | nJy | float | Forced photometry flux for a point source model measured on the template image centered at the DiaSource position. |
| `apFlux` | nJy | float | Flux in a 12 pixel radius aperture on the difference image. |
| `trailLength` | arcsec | double | Maximum likelihood fit of trail length. |
| `snr` |  | double | The signal-to-noise ratio at which this source was detected in the difference image. |
| `reliability` |  | float | Probability (0-1) that the diaSource is astrophysical, derived from a machine learning model. |
| `extendedness` |  | double | A measure of extendedness, computed by comparing an object's moment-based trace radius to the PSF moments. extendedness = 1 implies a high degree of confidence that the source is extended. extendedness = 0 implies a high degree of confidence that the source is point-like. |
| `isDipole` |  | boolean | Source well fit by a dipole. |
| `isNegative` |  | boolean | Source was detected as significantly negative. |
| `glint_trail` |  | boolean | This flag is set if the source is part of a glint trail. |
| `psfFlux_flag` |  | boolean | Failure to derive linear least-squares fit of psf model. Another psfFlux flag field should also be set to provide more information. |
| `pixelFlags_streak` |  | boolean | Streak in the DiaSource footprint. |
| `pixelFlags_saturatedCenter` |  | boolean | Saturated pixel in the 3x3 region around the centroid. |
| `centroid_flag` |  | boolean | General centroid algorithm failure flag; set if anything went wrong when fitting the centroid. Another centroid flag field should also be set to provide more information. |

**Caveats.** `reliability` (machine-learned real/bogus, 0–1) used the v0.1 (DP1) model; it scores detections on Gaia stars low and has a
spurious peak near 0.3. Suggested cuts: `isDipole = 0`, `psfFlux_flag = 0`, `pixelFlags_saturatedCenter = 0`, optionally
`glint_trail = 0`, `isNegative = 0`. In the Butler file `coord_ra/dec` are empty: use `ra`, `dec`.

### ForcedSourceOnDiaObject

**What.** Forced PSF photometry at every DiaObject position on all visit and difference images. TAP `dp2.ForcedSourceOnDiaObject`:
24,259,599,059 rows. Butler `('dia_object_forced_source', {skymap, tract, patch})`. HATS: nested `diaObjectForcedSource`
([page](https://dp2.lsst.io/products/catalogs/dia_forced_source.html)).

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). All columns:

| Column | Unit | Type | Description |
|---|---|---|---|
| `diaObjectId` |  | long | Id of the DiaObject that this DiaForcedSource was associated with. |
| `parentObjectId` |  | long | Unique ObjectId of the parent of the ObjectId in context of the deblender. |
| `visit` |  | long | Id of the visit where this forced source was measured. |
| `detector` |  | short | Id of the detector where this forced source was measured. |
| `band` |  | char | Abstract filter that is not associated with a particular instrument |
| `psfDiffFlux` | nJy | float | Flux derived from linear least-squares fit of psf model forced on the image difference |
| `psfDiffFluxErr` | nJy | float | Uncertainty on the flux derived from linear least-squares fit of psf model forced on the image difference |
| `psfDiffFlux_flag` |  | boolean | Failure to derive linear least-squares fit of psf model forced on the image difference |
| `psfFlux` | nJy | float | Flux derived from linear least-squares fit of psf model forced on the calexp |
| `psfFluxErr` | nJy | float | Uncertainty on the flux derived from linear least-squares fit of psf model forced on the calexp |
| `psfFlux_flag` |  | boolean | Failure to derive linear least-squares fit of psf model forced on the calexp |
| `diff_PixelFlags_nodataCenter` |  | boolean | Source center is outside usable region on image difference (masked NO_DATA) |
| `pixelFlags_bad` |  | boolean | Bad pixel in the Source footprint |
| `pixelFlags_cr` |  | boolean | Cosmic ray in the Source footprint |
| `pixelFlags_crCenter` |  | boolean | Cosmic ray in the Source center |
| `pixelFlags_edge` |  | boolean | Source is on the edge of an exposure region (masked EDGE) |
| `pixelFlags_interpolated` |  | boolean | Interpolated pixel in the Source footprint |
| `pixelFlags_interpolatedCenter` |  | boolean | Interpolated pixel in the Source center |
| `pixelFlags_nodata` |  | boolean | Source is outside usable exposure region (masked NO_DATA) |
| `pixelFlags_saturated` |  | boolean | Saturated pixel in the Source footprint |
| `pixelFlags_saturatedCenter` |  | boolean | Saturated pixel in the Source center |
| `pixelFlags_suspect` |  | boolean | Sources footprint includes suspect pixels |
| `pixelFlags_suspectCenter` |  | boolean | Sources center is close to suspect pixels |
| `invalidPsfFlag` |  | boolean | Forced source has an invalid PSF. |
| `tract` |  | long | Skymap tract ID |
| `patch` |  | long | Skymap patch ID |

**Caveats.** Query TAP by `diaObjectId`. Filter per row (`psfDiffFlux_flag = 0`, `diff_PixelFlags_nodataCenter = 0`, `invalidPsfFlag = 0`).

### SSObject and SSSource

**What.** `SSSource`: one row per DiaSource associated (within 1″) with the predicted position of a small body known to the MPC on
2026 March 13, with predicted ephemeris quantities (from Sorcha) and measured − predicted offsets. `SSObject`: one row per such body,
with observation counts, arcs, per-band H (G12 fixed at 0.5), MOID and Tisserand parameter. No comets. TAP `dp2.SSSource`
(39 columns, 8,136,150 rows) and `dp2.SSObject` (80 columns, 299,343 rows); Butler `ss_source`, `ss_object` (one Parquet file each)
([SSObject](https://dp2.lsst.io/products/catalogs/ss_object.html), [SSSource](https://dp2.lsst.io/products/catalogs/ss_source.html)).

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). SSObject (per-band columns collapsed):

| Column | Unit | Type | Description |
|---|---|---|---|
| `ssObjectId` |  | long | Unique identifier. |
| `designation` |  | char | The unpacked primary provisional designation for this object. |
| `nObs` |  | int | Total number of LSST observations of this object. |
| `arc` | d | float | Timespan ("arc") of all LSST observations, t_{last} - t_{first} |
| `firstObservationMjdTai` | d | double | The time of the first LSST observation of this object (could be precovered), TAI. |
| `MOIDEarth` | AU | float | Minimum orbit intersection distance to Earth. |
| `MOIDEarthDeltaV` | km/s | float | DeltaV at the MOID point. |
| `MOIDEarthEclipticLongitude` | deg | float | Ecliptic longitude of the MOID point (Earth's orbit). |
| `MOIDEarthTrueAnomaly` | deg | float | True anomaly of the MOID point on Earth's orbit. |
| `MOIDEarthTrueAnomalyObject` | deg | float | True anomaly of the MOID point on the object's orbit. |
| `tisserand_J` |  | float | Tisserand parameter with respect to Jupiter (T_J). |
| `extendednessMax` |  | float | Maximum `extendedness` value from the DiaSource. |
| `extendednessMedian` |  | float | Median `extendedness` value from the DiaSource. |
| `extendednessMin` |  | float | Minimum `extendedness` value from the DiaSource. |
| `{band}_nObs` |  | int | Total number of data points ({band} band). |
| `{band}_H` | mag | float | Best fit absolute magnitude ({band} band). |
| `{band}_HErr` | mag | float | Error in the estimate of H ({band} band). |
| `{band}_G12` |  | float | Best fit G12 slope parameter ({band} band). |
| `{band}_G12Err` |  | float | Error in the estimate of G12 ({band} band). |
| `{band}_H_{band}_G12_Cov` | mag\*\*2 | float | H–G12 covariance ({band} band). |
| `{band}_nObsUsed` |  | int | The number of data points used to fit the phase curve ({band} band). |
| `{band}_Chi2` |  | float | Chi^2 statistic of the phase curve fit ({band} band). |
| `{band}_phaseAngleMin` | deg | float | Minimum phase angle observed ({band} band). |
| `{band}_phaseAngleMax` | deg | float | Maximum phase angle observed ({band} band). |
| `{band}_slope_fit_failed` |  | boolean | G12 fit failed in {band} band. G12 contains a fiducial value used to fit H. |

SSSource, all columns:

| Column | Unit | Type | Description |
|---|---|---|---|
| `diaSourceId` |  | long | Unique identifier of the observation (matching DiaSource.diaSourceId). |
| `ssObjectId` |  | long | Unique LSST identifier of the Solar System object. |
| `designation` |  | char | The unpacked primary provisional designation for this object. |
| `eclLambda` | deg | double | Ecliptic longitude, converted from the observed coordinates. |
| `eclBeta` | deg | double | Ecliptic latitude, converted from the observed coordinates. |
| `galLon` | deg | double | Galactic longitude, converted from the observed coordinates. |
| `galLat` | deg | double | Galactic latitude, converted from the observed coordinates. |
| `elongation` | deg | float | Solar elongation of the object at the time of observation. |
| `phaseAngle` | deg | float | Phase angle between the Sun, object, and observer. |
| `topoRange` | AU | float | Topocentric distance (delta) at light-emission time. |
| `topoRangeRate` | km/s | float | Topocentric radial (line-of-sight) velocity (deldot); positive values indicate motion away from the observer. |
| `helioRange` | AU | float | Heliocentric distance (r) at light-emission time. |
| `helioRangeRate` | km/s | float | Heliocentric radial velocity (rdot); positive values indicate motion away from the Sun. |
| `ephRa` | deg | double | Predicted ICRS right ascension from the orbit in mpc_orbits. |
| `ephDec` | deg | double | Predicted ICRS declination from the orbit in mpc_orbits. |
| `ephVmag` | mag | float | Predicted magnitude in V band, computed from mpc_orbits data including the mpc_orbits-provided (H, G) estimates |
| `ephRate` | deg/d | float | Total predicted on-sky angular rate of motion. |
| `ephRateRa` | deg/d | float | Predicted on-sky angular rate in the R.A. direction (includes the cos(dec) factor). |
| `ephRateDec` | deg/d | float | Predicted on-sky angular rate in the declination direction. |
| `ephOffset` | arcsec | float | Total observed versus predicted angular separation on the sky. |
| `ephOffsetRa` | arcsec | double | Offset between observed and predicted position in the R.A. direction (includes cos(dec) term). |
| `ephOffsetDec` | arcsec | double | Offset between observed and predicted position in declination. |
| `ephOffsetAlongTrack` | arcsec | float | Offset between observed and predicted position in the along-track direction on the sky. |
| `ephOffsetCrossTrack` | arcsec | float | Offset between observed and predicted position in the cross-track direction on the sky. |
| `helio_x` | AU | float | Cartesian heliocentric X coordinate at light-emission time (ICRS). |
| `helio_y` | AU | float | Cartesian heliocentric Y coordinate at light-emission time (ICRS). |
| `helio_z` | AU | float | Cartesian heliocentric Z coordinate at light-emission time (ICRS). |
| `helio_vx` | km/s | float | Cartesian heliocentric X velocity at light-emission time (ICRS). |
| `helio_vy` | km/s | float | Cartesian heliocentric Y velocity at light-emission time (ICRS). |
| `helio_vz` | km/s | float | Cartesian heliocentric Z velocity at light-emission time (ICRS). |
| `helio_vtot` | km/s | float | The magnitude of the heliocentric velocity vector, sqrt(vx\*vx + vy\*vy + vz\*vz). |
| `topo_x` | AU | float | Cartesian topocentric X coordinate at light-emission time (ICRS). |
| `topo_y` | AU | float | Cartesian topocentric Y coordinate at light-emission time (ICRS). |
| `topo_z` | AU | float | Cartesian topocentric Z coordinate at light-emission time (ICRS). |
| `topo_vx` | km/s | float | Cartesian topocentric X velocity at light-emission time (ICRS). |
| `topo_vy` | km/s | float | Cartesian topocentric Y velocity at light-emission time (ICRS). |
| `topo_vz` | km/s | float | Cartesian topocentric Z velocity at light-emission time (ICRS). |
| `topo_vtot` | km/s | float | The magnitude of the topocentric velocity vector, sqrt(vx\*vx + vy\*vy + vz\*vz). |
| `diaDistanceRank` |  | short | The rank of the diaSourceId-identified source in terms of its closeness to the predicted SSO position. If diaSourceId is the nearest DiaSource to this SSO prediction, diaSourceDistanceRank=1 would be set. If it is the second nearest, it would be 2, etc. |

**Caveats.** `ephRa/ephDec` are predictions; `diaDistanceRank` is always 1 (not a quality metric). Fluxes and quality flags are in
DiaSource (join `diaSourceId`). Sparse H fits: compare `{band}_nObsUsed` with `{band}_nObs`. MOID and `tisserand_J` come from MPC
elements and are not hazard assessments.

### MPC tables

TAP-only copies (2026 March 13 snapshot) of Minor Planet Center tables, not computed from DP2: `dp2.mpc_orbits` (orbital elements;
1,505,545 rows, 53 columns), `dp2.current_identifications` (links between provisional designations), `dp2.numbered_identifications`
(permanent numbers ↔ designations). DP2 adds a `designation` column for joins; prefer integer `ssObjectId` joins
([mpc_orbits](https://dp2.lsst.io/products/catalogs/mpc_orbits.html)). Known issues: missing semimajor axes, wrong numbers of
oppositions/observations, wrong arcs, missing orbit types. `epoch_mjd` is in TT, not TAI.

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). current_identifications and numbered_identifications:

| Column | Unit | Type | Description |
|---|---|---|---|
| `id` |  | int | Internal ID (generally not seen/used by the user) |
| `packed_primary_provisional_designation` |  | char | The primary provisional designation in packed form (e.g. K08A00B) |
| `packed_secondary_provisional_designation` |  | char | The secondary provisional designation in packed form (e.g. K08A00B). May be the same-as (A=A) or different-to (A=B) the primary provisional designation |
| `unpacked_primary_provisional_designation` |  | char | The primary provisional designation in unpacked form (e.g. 2008 AB) |
| `unpacked_secondary_provisional_designation` |  | char | The secondary provisional designation in unpacked form (e.g. 2008 AB). May be the same-as (A=A) or different-to (A=B) the primary provisional designation |
| `published` |  | boolean | Has this been published yet? i.e. has it been released to the public? |
| `object_type` |  | int | Integer to indicate the object type. To be linked (foreign key) to object_type lookup table |
| `numbered` |  | boolean | Has the object been numbered and hence does it appear in the numbered_objects table? |
| `created_at` |  | timestamp | When this row was created |
| `updated_at` |  | timestamp | When this row was updated |

| Column | Unit | Type | Description |
|---|---|---|---|
| `id` |  | int | Internal ID (generally not seen/used by the user) |
| `packed_primary_provisional_designation` |  | char | The primary provisional designation in packed form (e.g. K08A00B) |
| `unpacked_primary_provisional_designation` |  | char | The primary provisional designation in unpacked form (e.g. 2008 AB) |
| `permid` |  | char | Permanent designation (number) |
| `iau_designation` |  | text | IAU-approved designation (not filled at the moment) |
| `iau_name` |  | char | IAU-approved name (not filled at the moment) |
| `naming_credit` |  | text | Credit for suggesting the name |
| `created_at` |  | timestamp | When this row was created |
| `updated_at` |  | timestamp | When this row was updated |

### ShearObject

**What.** Weak-lensing shape catalogue from metadetection on the coadds: detection and Gaussian-weighted moment measurements are
repeated on the original image (`metaStep = 'ns'`) and four artificially sheared copies (`1p`, `1m`, `2p`, `2m`); the shear response
is computed from them. Independent of Object (no `objectId`, no deblending). TAP `dp2.ShearObject`: 67 columns, 2,530,178,491 rows.
Butler `('object_shear_all', {skymap, tract})` ([ShearObject page](https://dp2.lsst.io/products/catalogs/object_shear.html)).

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). Per-band columns (g r i z) collapsed:

| Column | Unit | Type | Description |
|---|---|---|---|
| `shearObjectId` |  | long | Unique identifier for a ShearObject, specific to a single metacalibration counterfactual image. |
| `tract` |  | long | Skymap tract ID |
| `patch` |  | long | Skymap patch ID |
| `cell_x` |  | int | Column of the cell within the patch on which this measurement was made. |
| `cell_y` |  | int | Row of the cell within the patch on which this measurement was made. |
| `metaStep` |  | char | Type of artificial shear applied to image. One of 'ns', '1p', '1m', '2p', '2m'. |
| `image_flags` |  | int | Flags for the image on which this measurement was made. |
| `x` |  | float | Centroid (tract, x-axis) of the detected ShearObject. |
| `y` |  | float | Centroid (tract, y-axis) of the detected ShearObject. |
| `ra` | deg | double | Detected Right Ascension of the ShearObject. |
| `dec` | deg | double | Detected Declination of the ShearObject. |
| `psfOriginal_flags` |  | int | Flags for the original PSF measurement, ORed over the shear bands. |
| `psfOriginal_g1` |  | float | Reduced-shear g1 of the original PSF from adaptive moments, averaged over the shear bands. |
| `psfOriginal_g2` |  | float | Reduced-shear g2 of the original PSF from adaptive moments, averaged over the shear bands. |
| `psfOriginal_T` | arcsec\*\*2 | float | Trace (\<x^2\> + \<y^2\>) measurement of the original PSF from adaptive moments, averaged over the shear bands. |
| `bmask_flags` |  | int | bmask flags for the ShearObject. |
| `ormask_flags` |  | int | ored mask flags for the ShearObject. |
| `mfrac` |  | float | Gaussian-weighted masked fraction for the ShearObject. |
| `gauss_psfReconvolved_flags` |  | int | Flags for reconvolved PSF (measured with gauss algorithm). |
| `gauss_psfReconvolved_g1` |  | float | Reduced-shear g1 of the reconvolved PSF (measured with gauss algorithm). |
| `gauss_psfReconvolved_g2` |  | float | Reduced-shear g2 of the reconvolved PSF (measured with gauss algorithm). |
| `gauss_psfReconvolved_T` | arcsec\*\*2 | float | Trace (\<x^2\> + \<y^2\>) of the reconvolved PSF (measured with gauss algorithm). |
| `gauss_g1` |  | float | Reduced-shear g1 measurement of the ShearObject (measured with gauss algorithm). |
| `gauss_g2` |  | float | Reduced-shear g2 measurement of the ShearObject (measured with gauss algorithm). |
| `gauss_g1_g1_Cov` |  | float | Auto-covariance of g1 measurement of the ShearObject (measured with gauss algorithm). |
| `gauss_g1_g2_Cov` |  | float | Cross-covariance of g1 and g2 measurement of the ShearObject (measured with gauss algorithm). |
| `gauss_g2_g2_Cov` |  | float | Auto-covariance of g2 measurement of the ShearObject (measured with gauss algorithm). |
| `gauss_snr` |  | float | Signal-to-noise ratio measure of the ShearObject (measured with gauss algorithm). |
| `gauss_T` | arcsec\*\*2 | float | Trace (\<x^2\> + \<y^2\>) measurement of the ShearObject (measured with gauss algorithm). |
| `gauss_TErr` | arcsec\*\*2 | float | Uncertainty in the trace measurement of the ShearObject (measured with gauss algorithm). |
| `gauss_shape_flags` |  | int | Flags for the second moments measurement of the ShearObject (measured with gauss algorithm). |
| `gauss_object_flags` |  | int | Flags for the ShearObject measurement (measured with gauss algorithm). |
| `gauss_flags` |  | int | Overall flags for gauss measurement algorithm. |
| `pgauss_snr` |  | float | Signal-to-noise ratio measure of the ShearObject (measured with pgauss algorithm). |
| `pgauss_T` | arcsec\*\*2 | float | Trace (\<x^2\> + \<y^2\>) measurement of the ShearObject (measured with pgauss algorithm). |
| `pgauss_TErr` | arcsec\*\*2 | float | Uncertainty in the trace measurement of the ShearObject (measured with pgauss algorithm). |
| `pgauss_shape_flags` |  | int | Flags for the second moments measurement of the ShearObject (measured with pgauss algorithm). |
| `pgauss_object_flags` |  | int | Flags for the ShearObject measurement (measured with pgauss algorithm). |
| `pgauss_flags` |  | int | Overall flags for pgauss measurement algorithm. |
| `{band}_gaussFlux_flags` |  | int | Flags set for flux in {band} band measured with gauss algorithm. |
| `{band}_gaussFlux` | nJy | float | Flux in {band} band (measured with gauss algorithm). |
| `{band}_gaussFluxErr` | nJy | float | Flux uncertainty in {band} band (measured with gauss algorithm). |
| `{band}_pgaussFlux_flags` |  | int | Flags set for flux in {band} band measured with pgauss algorithm. |
| `{band}_pgaussFlux` | nJy | float | Flux in {band} band (measured with pgauss algorithm). |
| `{band}_pgaussFluxErr` | nJy | float | Flux uncertainty in {band} band (measured with pgauss algorithm). |
| `is_cell_inner` |  | boolean | Whether the object peak is within the inner cell boundary . |
| `is_patch_inner` |  | boolean | Whether the object is within the inner patch boundary. |
| `is_tract_inner` |  | boolean | Whether the object is within the inner tract boundary. |
| `is_primary` |  | boolean | Whether this object is to be selected after de-duplication. |

**Caveats.** Rows differ from Object: `object_shear_all` includes rows with `is_tract_inner = False` but not `is_patch_inner = False`.
Use `is_primary` to de-duplicate. Raw `gauss_g1/g2` are not shears until calibrated with the response.

### IsolatedStarStellarMotions

**What.** Position, proper motion (mas/yr) and parallax (mas) at a reference epoch for isolated stars (unblended, point-like,
8 < S/N < 1000, no neighbour within 2″), fitted jointly to their single-visit measurements, with Gaia DR3 values where matched.
TAP `dp2.IsolatedStarStellarMotions`: 28 columns, 318,429,415 rows. Butler `('isolated_star_stellar_motions', {instrument, skymap, tract})`
([page](https://dp2.lsst.io/products/catalogs/isolated_star_stellar_motions.html)).

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). All columns:

| Column | Unit | Type | Description |
|---|---|---|---|
| `isolated_star_id` |  | long | Unique id of isolated star |
| `ra` | deg | double | Position in right ascension at the reference epoch. |
| `dec` | deg | double | Position in declination at the reference epoch. |
| `raPM` | mas/yr | double | Proper motion in right ascension. |
| `decPM` | mas/yr | double | Proper motion in declination. |
| `parallax` | mas | double | Parallax |
| `epoch` | d | double | Epoch in MJD to which the position corresponds. |
| `raErr` | deg | double | Angular error in right ascension (∂RA\*cos(Dec)) at the reference epoch. |
| `decErr` | deg | double | Error in declination at the reference epoch. |
| `raPMErr` | mas/yr | double | Error in proper motion in right ascension. |
| `decPMErr` | mas/yr | double | Error in proper motion in declination. |
| `parallaxErr` | mas | double | Error in parallax. |
| `ra_dec_Cov` | deg\*\*2 | double | Covariance between right ascension (RA\*cos(Dec)) and declination. |
| `ra_raPM_Cov` | deg\*mas/yr | double | Covariance between right ascension and proper motion in right ascension. |
| `ra_decPM_Cov` | deg\*mas/yr | double | Covariance between right ascension and proper motion in declination. |
| `ra_parallax_Cov` | deg\*mas | double | Covariance between right ascension and parallax. |
| `dec_raPM_Cov` | deg\*mas/yr | double | Covariance between declination and proper motion in right ascension. |
| `dec_decPM_Cov` | deg\*mas/yr | double | Covariance between declination and proper motion in declination. |
| `dec_parallax_Cov` | deg\*mas | double | Covariance between declination and parallax. |
| `raPM_decPM_Cov` | mas\*\*2/yr\*\*2 | double | Covariance between proper motion in right ascension and proper motion in declination. |
| `raPM_parallax_Cov` | mas\*\*2/yr | double | Covariance between proper motion in right ascension and parallax. |
| `decPM_parallax_Cov` | mas\*\*2/yr | double | Covariance between proper motion in declination and parallax. |
| `referenceId` |  | long | ID of the reference object if available, from Gaia DR3. |
| `ref_ra` | deg | double | Position of the reference object in right ascension at the reference epoch. |
| `ref_dec` | deg | double | Position of the reference object in declination at the reference epoch. |
| `ref_raPM` | mas/yr | double | Proper motion of the reference object in right ascension. |
| `ref_decPM` | mas/yr | double | Proper motion of the reference object in declination. |
| `ref_parallax` | mas | double | Parallax of the reference object |

**Caveats.** `raPM` includes cos(Dec). In the Butler file `ra` runs from −180° to +180° (TAP: 0–360°).

### Visit

**What.** One row per visit (full focal plane): band, filter, boresight position, time, airmass. TAP `dp2.Visit`: 15 columns,
28,698 rows. Butler `('visit_table', {instrument})`: one Parquet file with 17 columns (adds `visitId`, `decl`)
([Visit page](https://dp2.lsst.io/products/catalogs/visit.html)).

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). All columns:

| Column | Unit | Type | Description |
|---|---|---|---|
| `visit` |  | long | Unique identifier. |
| `physical_filter` |  | char | ID of physical filter, the filter associated with a particular instrument. |
| `band` |  | char | Name of the band used to take the visit where this source was measured. Abstract filter that is not associated with a particular instrument. |
| `ra` | deg | double | Right Ascension of focal plane center. |
| `dec` | deg | double | Declination of focal plane center |
| `skyRotation` | deg | double | Sky rotation angle. |
| `azimuth` | deg | double | Azimuth of focal plane center at the middle of the visit. |
| `altitude` | deg | double | Altitude of focal plane center at the middle of the visit. |
| `zenithDistance` | deg | double | Zenith distance at the middle of the visit. |
| `airmass` |  | double | Airmass of the observed line of sight. |
| `expTime` | s | double | Spatially-averaged duration of visit, accurate to 10ms. |
| `expMidpt` |  | timestamp | Midpoint time for exposure at the fiducial center of the focal plane array. TAI, accurate to 10ms. |
| `expMidptMJD` | d | double | Midpoint time for exposure at the fiducial center of the focal plane array in MJD. TAI, accurate to 10ms. |
| `obsStart` |  | timestamp | Start time of the visit at the fiducial center of the focal plane array, TAI, accurate to 10ms. |
| `obsStartMJD` | d | double | Start of the exposure in MJD, TAI, accurate to 10ms. |

### VisitDetector

**What.** One row per CCD image (visit, detector) with conditions measured on the image: PSF size, seeing, sky, zero point, limiting
magnitude, effective time. TAP `dp2.VisitDetector`: 56 columns, 5,150,198 rows. Butler `('visit_detector_table', {instrument})`.
NERSC also has `public-files/visit_detector.parquet` (1.3 GB, 59 columns; keyed by `visitId` and `detectorId`/`ccdVisitId`,
[HATS notes](https://docs.lsdb.io/en/latest/tutorials/rubin_dp2_release.html)).

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)). All columns:

| Column | Unit | Type | Description |
|---|---|---|---|
| `physical_filter` |  | char | ID of physical filter, the filter associated with a particular instrument. |
| `band` |  | char | Name of the band used to take the visit where this source was measured. Abstract filter that is not associated with a particular instrument. |
| `ra` | deg | double | Right Ascension of Ccd center. |
| `dec` | deg | double | Declination of Ccd center. |
| `pixelScale` | arcsec/pixel | float | Measured detector pixel scale. |
| `zenithDistance` | deg | float | Zenith distance at observation mid-point. |
| `expTime` | s | double | Spatially-averaged duration of visit, accurate to 10ms. |
| `zeroPoint` | mag | float | Zero-point for the Ccd, estimated at Ccd center. |
| `psfSigma` | pixel | float | PSF model second-moments determinant radius (center of chip) |
| `skyBg` | adu | float | Average sky background. |
| `skyNoise` | adu | float | RMS noise of the sky background. |
| `astromOffsetMean` | arcsec | double | Mean offset of astrometric calibration matches (arcsec) |
| `astromOffsetStd` | arcsec | double | Standard deviation of offsets of astrometric calibration matches (arcsec) |
| `nPsfStar` |  | int | Number of stars used for PSF model |
| `psfStarDeltaE1Median` |  | double | Median E1 residual (starE1 - psfE1) for psf stars |
| `psfStarDeltaE2Median` |  | double | Median E2 residual (starE2 - psfE2) for psf stars |
| `psfStarDeltaE1Scatter` |  | double | Scatter (via MAD) of E1 residual (starE1 - psfE1) for psf stars |
| `psfStarDeltaE2Scatter` |  | double | Scatter (via MAD) of E2 residual (starE2 - psfE2) for psf stars |
| `psfStarDeltaSizeMedian` | pixel | double | Median size residual (starSize - psfSize) for psf stars (pixel) |
| `psfStarDeltaSizeScatter` | pixel | double | Scatter (via MAD) of size residual (starSize - psfSize) for stars (pixel) |
| `psfStarScaledDeltaSizeScatter` |  | double | Scatter (via MAD) of size residual scaled by median size squared |
| `psfTraceRadiusDelta` | pixel | double | Delta (max - min) of model psf trace radius values evaluated on a grid of unmasked pixels (pixel) |
| `psfApFluxDelta` |  | double | Delta (max - min) of model psf aperture flux (with aperture radius of max(2, 3\*psfSigma)) values evaluated on a grid of unmasked pixels |
| `psfApCorrSigmaScaledDelta` |  | double | Delta (max - min) of psf flux aperture correction factors scaled (divided) by the psfSigma evaluated on a grid of unmasked pixels |
| `maxDistToNearestPsf` | pixel | double | Maximum distance of an unmasked pixel to its nearest model psf star (pixel) |
| `starEMedian` |  | double | Median ellipticity (sqrt(starE1\*\*2.0 + starE2\*\*2.0)) of the stars used in the PSF model. |
| `starUnNormalizedEMedian` | pixel\*\*2 | double | Median un-normalized ellipticity (sqrt((starXX - starYY)\*\*2.0 + (2.0\*starXY)\*\*2.0)) of the stars used in the PSF model. |
| `visitId` |  | long | Reference to the corresponding entry in the Visit table. |
| `detector` |  | long | Detector ID. A detector associated with a particular instrument (not an observation of that detector). |
| `seeing` | arcsec | double | Mean measured FWHM of the PSF. |
| `skyRotation` | deg | double | Sky rotation angle. |
| `expMidpt` |  | timestamp | Midpoint time for exposure at the fiducial center of the focal plane array. TAI, accurate to 10ms. |
| `expMidptMJD` | d | double | Midpoint time for exposure at the fiducial center of the focal plane array in MJD. TAI, accurate to 10ms. |
| `obsStart` |  | timestamp | Start of the visit, TAI, accurate to 10ms. |
| `obsStartMJD` | d | double | Start of the exposure in MJD, TAI, accurate to 10ms. |
| `darkTime` | s | double | Average dark current accumulation time, accurate to 10ms. |
| `xSize` | pixel | long | Number of columns in the image. |
| `ySize` | pixel | long | Number of rows in the image. |
| `llcra` | deg | double | Right Ascension of lower left corner. |
| `llcdec` | deg | double | Declination of lower left corner. |
| `ulcra` | deg | double | Right Ascension of upper left corner. |
| `ulcdec` | deg | double | Declination of upper left corner. |
| `urcra` | deg | double | Right Ascension of upper right corner. |
| `urcdec` | deg | double | Declination of upper right corner. |
| `lrcra` | deg | double | Right Ascension of lower right corner. |
| `lrcdec` | deg | double | Declination of lower right corner. |
| `effTime` | s | double | Effective time metric |
| `effTimePsfSigmaScale` |  | double | Effective time metric -- PSF size component |
| `effTimeSkyBgScale` |  | double | Effective time metric -- Sky background component |
| `effTimeZeroPointScale` |  | double | Effective time metric -- Throughput component |
| `magLim` | mag | double | 5-sigma limiting magnitude |
| `wcsCornerMaxOffset` | arcsec | double | Maximum distance between the preliminary and final WCS at the corners of the detector. The WCS is set to null if this exceeds 0.5". |
| `wcsDetectorPointingResidual` | arcsec | double | Maximum difference (on the pointing-fit grid) between the final WCS position and the position predicted by camera geometry, after re-pointing using the final WCS for this detector only. The detector is rejected from the pointing fit if this exceeds 10". |
| `wcsVisitPointingResidual` | arcsec | double | Maximum difference (on the pointing-fit grid) between the final WCS position and the position predicted by camera geometry, after re-pointing using the final WCS of all non-rejected detectors in the visit. The WCS is set to null if this exceeds 60". |
| `wcsPreliminaryDetectorPointingResidual` | arcsec | double | Maximum difference (on the pointing-fit grid) between the preliminary WCS position and the position predicted by camera geometry, after re-pointing using the prelimnary WCS for this detector only. The detector is rejected from the pointing fit if this exceeds 10". |
| `wcsPreliminaryVisitPointingResidual` | arcsec | double | Maximum difference (on the pointing-fit grid) between the preliminary WCS position and the position predicted by camera geometry, after re-pointing using the preliminary WCS of all non-rejected detectors in the visit. The WCS is set to null if this exceeds 60". |

### visit_summary

**What.** Butler-only FITS catalogue per visit, one row per processed detector, with metadata, statistics, the PSF model, photometric
calibration and full WCS (`('visit_summary', {band, instrument, day_obs, physical_filter, visit}, ExposureCatalog)`, 28,698 files;
[page](https://dp2.lsst.io/products/catalogs/visit_summary.html)). Structure (in the file): HDU 1 is the summary table (62 columns,
e.g. `id` = detector number, `bbox_*`, `psfSigma`, `psfArea`, `raCorners`, `decCorners`, `zeroPoint`, `skyBg` (ADU), `skyNoise`,
`effTime`, `magLim`, ...); columns `wcs`, `psf`, `photoCalib`, `apCorrMap`, `validPolygon`, `visitInfo`, `transmissionCurve`,
`detector` are pointers into the following archive HDUs (`ARCHIVE_INDEX`, `SkyWcs`, `PhotoCalib`, `PiffPsf`,
`ChebyshevBoundedField`, `ApCorrMap`, `Polygon`, `VisitInfo`, ...), readable with the LSST software (`lsst.afw.table.ExposureCatalog`).
`helpers.visit_summary_table()` keeps only HDU 1.

```python
from astropy.io import fits
ccds = fits.getdata("data/cosmos_visit_summary_2025121800210.fits", 1)
print(ccds["id"], ccds["psfSigma"], ccds["raCorners"][0])
```

### CoaddPatches

**What.** TAP-only table of the patches of the sky map that have coadds: `lsst_tract`, `lsst_patch`, centre `s_ra`, `s_dec` and the
outline `s_region`. 197,105 rows ([page](https://dp2.lsst.io/products/catalogs/coadd_patches.html)).

Column descriptions are copied from the official schema, dp2 1.1.1 (w.2026.50) ([sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html)).

| Column | Unit | Type | Description |
|---|---|---|---|
| `lsst_tract` |  | long | ID number of the top level, 'tract', within the standard LSST skymap |
| `lsst_patch` |  | long | ID number of the second level, 'patch', within the standard LSST skymap |
| `s_ra` | deg | double | Central Spatial Position in ICRS; Right ascension |
| `s_dec` | deg | double | Central Spatial Position in ICRS; Declination |
| `s_region` |  | string | Sky region covered by the coadd (expressed in ICRS frame) |

### deep_coadd_input_summary

**What.** Butler-only Parquet table (one file, 7 columns, 21,235,500 rows) with one row per (visit detector image, deep coadd patch)
it contributed to: `tract`, `patch`, `visit`, `detector`, `weight` (dimensionless weight in the weighted mean), `goodpix` (pixels of
the CCD image overlapping the patch), `band`. It does not say which cells each image contributed to (that is in the coadd file's
`PROVENANCE` HDUs) ([page](https://dp2.lsst.io/products/catalogs/deep_coadd_input_summary.html)).

### Survey property maps

**What.** HealSparse maps (nside 32768, ~6″ pixels; coverage nside 32, in the file) that summarise the visits in the deep coadds,
per band: 14 map types × 6 bands = 84 files ([page](https://dp2.lsst.io/products/maps/sp_maps.html)). Butler `('<map_name>', {band, skymap}, HealSparseMap)`;
format: [HealSparse FITS](https://healsparse.readthedocs.io/en/1.9.0/filespec.html) with HDU `COV` (coverage index) and `SPARSE` (values,
tile-compressed). Header keywords `DESCRIPTION`, `UNIT`, `OPERATION`, `NSIDE`, `SENTINEL` (empty pixels). Files are 0.6–6 GB (NERSC).

| Map name | Meaning | Unit |
|---|---|---|
| `deepCoadd_exposure_time_consolidated_map_sum` | total exposure time | s |
| `deepCoadd_epoch_consolidated_map_min` / `max` / `mean` | earliest / latest / mean epoch | MJD |
| `deepCoadd_psf_size_consolidated_map_weighted_mean` | PSF width (determinant radius) | pixel |
| `deepCoadd_psf_e1_consolidated_map_weighted_mean`, `..._psf_e2_...` | PSF ellipticity | – |
| `deepCoadd_psf_maglim_consolidated_map_weighted_mean` | 5σ PSF magnitude limit | mag (AB) |
| `deepCoadd_sky_background_consolidated_map_weighted_mean` | sky background | nJy |
| `deepCoadd_sky_noise_consolidated_map_weighted_mean` | standard deviation of the sky | nJy |
| `deepCoadd_dcr_dra_...`, `deepCoadd_dcr_ddec_...` | differential chromatic refraction shift in RA / Dec (proportionality factor) | – |
| `deepCoadd_dcr_e1_...`, `deepCoadd_dcr_e2_...` | DCR change in PSF ellipticity (proportionality factor) | – |

```python
import healsparse, hpgeom
m = healsparse.HealSparseMap.read(path_to_hsp, pixels=[hpgeom.angle_to_pixel(32, 150.119, 2.206)])   # one coarse pixel
values = m.get_values_pos(150.119, 2.206, lonlat=True)
```

### Photometric redshifts

**What.** A user-generated product of the Rubin photo-z science unit ([RTN-124](https://rtn-124.lsst.io), "highly preliminary"):
six RAIL algorithms (BPZ, DNF, FlexZBoost, GPz, kNN, TPZ), 4- or 6-band depending on u and y coverage. Served only as the HATS catalogue
`object_photoz` (51 columns: `objectId`, `ra`, `dec`, and for each method `<m>_z_mode`, `_z_mean`, `_z_median`, `_z_best`,
`_z_err68_low/high`, `_z_err95_low/high`; prefixes `bpz`, `dnf`, `fzboost`, `gpz`, `knn`, `tpz`) ([photo-z page](https://dp2.lsst.io/products/user/photoz.html)).
Training used reference redshifts including DESI DR1 and COSMOS compilations; tests in those fields are not independent.

### Deblender models

**What.** `object_scarlet_models`: Butler-only archive of the scarlet-lite deblender models, one zip file per patch (195,366 files;
`('object_scarlet_models', {skymap, tract, patch}, LsstScarletModelData)`) ([page](https://dp2.lsst.io/products/deblender_products/index.html)).
Structure (in the file): members `version`, `metadata` (`bands` in the order used by `spectrum`: alphabetical g, i, r, u, y, z;
`model_psf` 15 × 15; `psf` 6 × 35 × 35) and one JSON per parent footprint, named by `parentObjectId`. A multi-source parent has
`blend_type = 'hierarchical'`, `children` (sub-blends with `origin` [y, x] in tract pixels, `shape`) and `sources` keyed by
`objectId`, each with `components` holding `spectrum` (one amplitude per band) and `morph` (flattened `shape` image). Model of a
source in band b = `spectrum[b] × morph`, in a deconvolved frame (Gaussian PSF σ = 0.8 pixel). Isolated objects store only their
footprint (`span_array`).

### Standard passbands

**What.** Butler-only `('standard_passband', {band, instrument}, ArrowAstropy)`, six Parquet files: full-system transmission vs
wavelength used as the photometric reference ([bandpasses](https://dp2.lsst.io/products/bandpasses/index.html)). Columns (in the file):
`wavelength` (nm, bin centres) and `throughput` (%). NERSC: `.../rucio/dp2/LSSTCam/calib/fgcmcal/DM-50154/standard_passband/<band>/`.

### HiPS maps and filter transformations

* HiPS colour maps of the coadds, viewable in the RSP Portal ([HiPS](https://dp2.lsst.io/products/maps/hips.html)).
* Transformations between DP2 and DP1, DES DR2, Pan-STARRS DR2, SDSS DR18, Gaia DR3, Euclid Q1 and Johnson-Cousins: [RTN-125](https://rtn-125.lsst.io).

## HATS format

| Collection | Main catalogue | Margin (5″) | Index | Nested columns |
|---|---|---|---|---|
| `object_collection` | `object_lc` | `object_lc_5arcs` | `object_lc_objectId` | `objectForcedSource` |
| `dia_object_collection` | `dia_object_lc` | `dia_object_lc_5arcs` | `dia_object_lc_diaObjectId`, `dia_object_lc_diaSource.diaSourceId` | `diaSource`, `diaObjectForcedSource` |
| `object_photoz` | `object_photoz` | `object_photoz_5arcs` | `object_photoz_objectId` | – |

Each catalogue folder holds `dataset/Norder=K/Dir=D/Npix=N.parquet` (one file per HEALPix pixel of order K), `partition_info.csv`,
`hats.properties`, `skymap.fits` (rows per order-8 pixel) and `skymap.2/4/6.fits`, `README.md` (in the files). Plus
`public-files/visit_detector.parquet`. Changes relative to the Rubin tables: added magnitude columns, `midpointMjdTai` and corrected
flux errors in nested light curves, float32 per-band positions and epochs ([About the EDP2 HATS catalogs](https://docs.lsdb.io/en/latest/tutorials/rubin_dp2_release.html)).

## Identifiers and joins

| Key | Unique in | Also in |
|---|---|---|
| `objectId` | Object | ForcedSource, photo-z, scarlet model `sources`; `parentObjectId` names the parent blend |
| `diaObjectId` | DiaObject | DiaSource (0 if none), ForcedSourceOnDiaObject |
| `diaSourceId` | DiaSource | SSSource |
| `ssObjectId` | SSObject | SSSource, DiaSource (0 if none), mpc_orbits |
| `sourceId` | Source | – |
| `visit` | Visit | Source, ForcedSource, DiaSource, ForcedSourceOnDiaObject, VisitDetector (`visitId`), visit_summary, coadd provenance |
| (`visit`, `detector`) | VisitDetector | Source, ForcedSource, deep_coadd_input_summary, visit_summary (`id`) |
| (`tract`, `patch`) | CoaddPatches (`lsst_tract`, `lsst_patch`) | Object, ForcedSource, DiaObject, ShearObject, coadd files |
| `shearObjectId` | ShearObject | – (no link to Object) |

In DP2 the first 8 digits of a visit number are the observing night `day_obs` (YYYYMMDD), as in the Butler folder names.
IAU designations: `LSST-DP2-O-<objectId>`, `-S-<sourceId>`, `-DO-<diaObjectId>`, `-DS-<diaSourceId>`, `-SSO-<ssObjectId>`
([how to cite](https://dp2.lsst.io/cite/index.html)).

## Data rights and running the notebooks

* **Who may use DP2.** "Only Rubin data rights holders may have an account in the Rubin Science Platform (RSP) and access to
  Data Preview 2. All scientists and students in the US and Chile, plus named members of international in-kind teams, have
  Rubin data rights" ([dp2.lsst.io](https://dp2.lsst.io); [data policy](https://rubinobservatory.org/for-scientists/data-products/data-policy)).
* **Two routes.** Every notebook calls `helpers.configure("nersc")` or `helpers.configure("rsp")`.
  `"nersc"` needs a NERSC account in the unix group `lsst` (LSST DESC members) and reads the DESC copy (HATS catalogues and deep
  coadd FITS files, below); **this is the route the notebooks were run with.** `"rsp"` needs an RSP account
  (https://data.lsst.cloud) and a personal access token (scopes `read:tap`, `read:image`) in the environment variable
  `RSP_TOKEN` or the file `~/.rsp-token`; never write a token into a notebook. It uses TAP and SODA cutouts; the photo-z
  (notebooks 09 and 10) are HATS-only and need the RSP Notebook Aspect. **The RSP route was written from the official
  documentation and API tutorials 102.1–102.3 and has not been tested.**
* **No outputs on GitHub.** The repository is public and DP2 is proprietary, so the committed notebooks have no outputs and their
  text quotes no DP2 measurements. Executed copies live only at NERSC in `rubin_dp2/executed/` (git-ignored); `data/` is
  git-ignored too. Both inherit the group permissions of the repository folder: restrict them (`chmod -R go-rwx`) if that
  group includes people without Rubin data rights. Execute with `jupyter nbconvert --to notebook --execute
  --ExecutePreprocessor.kernel_name=newdata2026 --output-dir executed NN_name.ipynb`, and before committing run
  `jupyter nbconvert --clear-output --inplace rubin_dp2/*.ipynb`.
* **Packages.** Besides the shared environment: `lsdb` (with `hats`, `nested-pandas`) and `healsparse` (see `EXTRA_PACKAGES.txt`);
  inside the RSP Notebook Aspect, `lsdb`, `pyvo` and the token are already available.
* **Caveats for the exercises.** The DP2 photo-z were trained on spectroscopic samples that include DESI DR1, so notebook 09 is a
  consistency check, not an independent test ([RTN-124](https://rtn-124.lsst.io)). The notebooks do not correct the small
  offsets from the AB system ([Known issues](#known-issues)). DP2 was taken during commissioning: depth, seeing and cadence vary
  strongly between fields and are not representative of the LSST.

## Access routes

| Route | What | Needs |
|---|---|---|
| RSP TAP `https://data.lsst.cloud/api/tap` | all catalogue tables (`dp2.*`), image metadata (`ivoa.ObsCore`) | RSP account + token (scope `read:tap`) |
| RSP SIA `https://data.lsst.cloud/api/sia/dp2/query` + SODA cutouts | images (deep coadds; full DP2: visit, difference, template, raw) | token (scope `read:image`) |
| RSP Notebook Aspect: Butler | all Butler datasets (incl. visit_summary, property maps, scarlet models, passbands) | RSP account |
| RSP Notebook Aspect: `/rubin/lsdb_data/` | HATS collections (the only route to photo-z) | RSP account |
| NERSC HATS `/global/cfs/cdirs/lsst/shared/rubin/DP2/HATS/` | `object_collection`, `dia_object_collection`, `object_photoz`, `public-files/visit_detector.parquet` | unix group `lsst` |
| NERSC Butler files `/global/cfs/cdirs/lsst/shared/rubin/rucio/dp2/LSSTCam/` | `runs/DRP/DP2/<version>/<campaign>/<stage>/<time stamp>/<dataset type>/...`; `calib/fgcmcal/...` | unix group `lsst` |
| LSST Photo-z Server ([pzserver](https://pzserver.linea.org.br)) | photo-z products, reference redshift catalogues | RSP credentials |

NERSC Butler folders used by `helpers.py` (checked 14 December 2026):

| Dataset type | Folder pattern under `runs/DRP/DP2/` |
|---|---|
| `deep_coadd` | `v30_0_8/DM-55060/deep_coadd_rewrite/20260618T031503Z/deep_coadd/<tract>/<patch>/<band>/` |
| `object`, `object_scarlet_models`, `object_shear_all`, property maps, `deep_coadd_input_summary` | `v30_0_8/DM-55060/stage3/<time stamp>/<dataset type>/...` |
| `object_forced_source` | `v30_0_8/DM-55060/stage4-object/<time stamp>/object_forced_source/<tract>/...` |
| `dia_source`, `dia_object`, `dia_object_forced_source`, `ss_object`, `ss_source` | `v30_0_8/DM-55060/stage4/<time stamp>/<dataset type>/...` |
| `source` | `v30_0_0/DM-53881/stage4/<time stamp>/source/<day_obs>/<band>/<physical_filter>/<visit>/` |
| `visit_summary` | `v30_0_0/DM-53881/stage2/<time stamp>/visit_summary/<day_obs>/<band>/<physical_filter>/<visit>/` |
| `visit_table`, `visit_detector_table` | `v30_0_0/DM-53881/stage2/20260325T031924Z/` |
| `isolated_star_stellar_motions` | `v30_0_6/DM-53881/stage2/20260422T171231Z/isolated_star_stellar_motions/<tract>/` |

TAP tips ([TAP page](https://dp2.lsst.io/access/tap_service.html)): use asynchronous jobs; always add a spatial constraint with
`CONTAINS(POINT(...), CIRCLE(...)) = 1` (not `ra < x`); select only needed columns; query ForcedSource/ForcedSourceOnDiaObject by ID;
use `JOIN`; avoid `ORDER BY` with `TOP` on large selections; `INTERSECTS` is not implemented. Butler tips: pass
`parameters={"columns": [...]}` for catalogues and a `bbox` for images ([Butler page](https://dp2.lsst.io/access/butler_service.html)).

## Units and conventions

| Quantity | Convention |
|---|---|
| Flux | nJy in all catalogues and images (except `*_instFlux`: counts; raw images: ADU) |
| AB magnitude | $m = -2.5\log_{10}(f/3631\,\mathrm{Jy}) = 31.4 - 2.5\log_{10}(f/\mathrm{nJy})$; $\sigma_m = 1.0857\,\sigma_f/f$ |
| AB offsets | DP2 is not exactly AB: $m_{AB} = m_{obs} - m_{offset}$ with $m_{offset}$ = u 0.071, g 0.023, r 0.001, i −0.011, z −0.001, y −0.002 ([known issues](https://dp2.lsst.io/overview/known_issues.html#absolute-calibration-ab-offsets)) |
| Surface brightness | coadd pixel = 0.2″ × 0.2″ = 0.04 arcsec²: mag/arcsec² $= 31.4 - 2.5\log_{10}(f_\mathrm{pix}/0.04)$ |
| Coordinates | ICRS, degrees |
| WCS | coadds: TAN projection per tract, 0.2″/pixel; visit images rotated, pixel scale varies |
| Time | TAI (MJD), except `mpc_orbits.epoch_mjd` (TT); TAI = UTC + 37 s ([time](https://dp2.lsst.io/products/time_measurements/index.html)) |
| Shapes | `shape_xx/yy/xy`, `ixx...`: pixel²; ShearObject `gauss_T`: arcsec² |
| Proper motion, parallax | mas/yr (`raPM` includes cos Dec), mas |
| Dust | not corrected; $A_b = R_b\,E(B-V)$ with `ebv` (SFD98); `helpers.EXTINCTION_R` lists $R_b$ from DP2 tutorial 311.1 |
| Bands | `band` = u g r i z y; `physical_filter` = the specific filter (e.g. `r_57`) |

## Known issues

From [dp2.lsst.io known issues](https://dp2.lsst.io/overview/known_issues.html) (selection):

| Area | Issue |
|---|---|
| Photometry | AB offsets (above); aperture corrections apply to galaxy fluxes too; background oversubtraction in dense regions; zero points unreliable in cloudy visits |
| Object | wrong reference band for some blends; `inputCount` wrong; `blendedness` wrong; `sersic/exponential_reff_*` too small by 2 ln 2; `ap12FluxErr` sometimes NaN; galaxy RA bias; rare duplicates at patch borders |
| Coadds | empty cells; 15 bad visits in coadds; noise realizations inaccurate where CLIPPED |
| Crowded fields | poor deblending, missing patches, larger PSF residuals |
| Astrometry | 1–2 mas visit-level effects; no DCR correction |
| DIA | reliability from the DP1 (v0.1) model; spike masks too wide; grid patterns from chip-gap PSF discontinuities |
| ForcedSource | ~3 % of visit images missing |
| Solar System | 20–40 mas orbit-catalogue offsets; not all First Look asteroids included; MPC table errors |
| Butler vs TAP | `coord_ra/dec` omitted from ForcedSource tables in TAP, empty in Butler `dia_source`, duplicates in `source`; stellar-motion `ra` −180..180 in Butler |
| HATS | per-band positions and epochs float32 (≈ 5-minute time grid) |

## How to cite

* DP2 paper: NSF-DOE Vera C. Rubin Observatory (2026), *The Vera C. Rubin Observatory Data Preview 2*, [doi:10.71929/rubin/3377440](https://doi.org/10.71929/rubin/3377440).
* DP2 dataset: NSF-DOE Vera C. Rubin Observatory (2026), *Legacy Survey of Space and Time Data Preview 2*, [doi:10.71929/rubin/3382528](https://doi.org/10.71929/rubin/3382528).
  Each product page lists a DOI for that subset (e.g. Object table [10.71929/rubin/3382540](https://doi.org/10.71929/rubin/3382540)).
* Science Pipelines: [doi:10.3847/1538-4365/aeb5ed](https://doi.org/10.3847/1538-4365/aeb5ed); LSSTCam: [doi:10.71929/rubin/2571927](https://doi.org/10.71929/rubin/2571927).
* AAS facility keywords: `Rubin:Simonyi (LSSTCam)` and `Rubin:USDAC`; MPC observatory code X05 ([how to cite DP2](https://dp2.lsst.io/cite/index.html)).
* LSDB/HATS catalogues: Malanchev et al. (2026), see [lsdb citation page](https://docs.lsdb.io).

Acknowledgement statements ([citations.lsst.io](https://citations.lsst.io/acknowledgements/index.html)):

> This material is based upon work supported in part by the National Science Foundation through Cooperative Agreements AST-1258333 and
> AST-2241526 and Cooperative Support Agreements AST-1202910 and 2211468 managed by the Association of Universities for Research in
> Astronomy (AURA), and the Department of Energy under Contract No. DE-AC02-76SF00515 with the SLAC National Accelerator Laboratory
> managed by Stanford University. Additional Rubin Observatory funding comes from private donations, grants to universities, and
> in-kind support from LSST-DA Institutional Members.

> This publication is based in part on proprietary Rubin Observatory Legacy Survey of Space and Time (LSST) data, and was prepared in
> accordance with the Rubin Observatory data rights and access policies. All authors of this publication meet the requirements for
> co-authorship of proprietary LSST data.

If you used the RSP:

> This research uses services or data provided by the Rubin Science Platform at NSF-DOE Vera C. Rubin Observatory, which is jointly
> funded by the U.S. National Science Foundation and the U.S. Department of Energy, Office of Science.

## Official documentation

* DP2 documentation: [dp2.lsst.io](https://dp2.lsst.io) ([products](https://dp2.lsst.io/products/index.html),
  [processing](https://dp2.lsst.io/processing/index.html), [access](https://dp2.lsst.io/access/index.html),
  [known issues](https://dp2.lsst.io/overview/known_issues.html), [tutorials](https://dp2.lsst.io/tutorials/index.html))
* Schema browser: [sdm-schemas.lsst.io/dp2](https://sdm-schemas.lsst.io/dp2.html); source: [github.com/lsst/sdm_schemas](https://github.com/lsst/sdm_schemas)
* Release plan: [RTN-011](https://rtn-011.lsst.io); photo-z: [RTN-124](https://rtn-124.lsst.io); filter transformations: [RTN-125](https://rtn-125.lsst.io)
* Image format and classes: [lsst.images](https://images.lsst.io)
* LSDB and HATS: [docs.lsdb.io](https://docs.lsdb.io), [About the EDP2 HATS catalogs](https://docs.lsdb.io/en/latest/tutorials/rubin_dp2_release.html)
* LSSTCam: [lsstcam.lsst.io](https://lsstcam.lsst.io); RSP accounts and tokens: [rsp.lsst.io](https://rsp.lsst.io)
* Citations and acknowledgements: [citations.lsst.io](https://citations.lsst.io)
* Support: [Rubin Community Forum](https://www.rubin.community/c/support/6)
