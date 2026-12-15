# SPHEREx DR1: data products

Reference page for SPHEREx Data Release 1 (DR1). Notebook [00](00_download_and_data_products.ipynb) gives a short overview of the data; `python download_data.py --examples` saves one small example of every product listed here; this page lists the details. Facts come from the [Explanatory Supplement v2.1](https://irsa.ipac.caltech.edu/data/SPHEREx/docs/SPHEREx_Expsupp.pdf) (cited below as "ES" with section or table number), the [SPHEREx Archive User Guide](https://caltech-ipac.github.io/spherex-archive-documentation/) ("AUG"), the [DR1 overview](https://irsa.ipac.caltech.edu/data/SPHEREx/docs/overview_dr1.html), and the files and archive services themselves (checked on 2026-12-14; marked "file" or "archive").

## Overview

SPHEREx is a NASA satellite that takes a low-resolution spectrum (0.75–5.0 µm) of every point on the sky. Its six detectors sit behind linear variable filters (LVFs), so the wavelength changes along each detector; the telescope steps across the sky and sees each source at many wavelengths. DR1 contains the first year of the survey (all-sky Surveys 1 and 2), reprocessed with one pipeline version, as about 1.2 million calibrated spectral images, plus a new all-sky spectral cube in 102 wavelength channels. There is no source catalogue yet: you measure fluxes yourself, or with IRSA's Spectrophotometry Tool.

| Fact | Value | Source |
|---|---|---|
| Release date | 12 November 2026 | [IRSA news](https://irsa.ipac.caltech.edu/news.html) |
| Version | pipeline R7 (versions 7.0–7.2); example image `VERSION` 7.0.5, cube 7.2.0 | ES Table 4; file |
| Content | Surveys 1 and 2; cube inputs taken 2025-04-24 to 2026-05-14 (MJD 60789.75–61174.49) | ES 2.1; HiPS `properties` (file) |
| Area | whole sky; two deep fields near the ecliptic poles | ES 1.4; HiPS `moc_sky_fraction = 1.000000` (file) |
| Wavelengths | 0.75–5.0 µm in 6 detectors ("bands"); 102 channels (17 per detector) | ES Table 2, 2.5 |
| Resolving power R = λ/Δλ | 39, 41, 41, 35 (bands 1–4); 112, 128 (bands 5–6) | ES Table 2 |
| Depth (5σ point source) | after the full mission (4 surveys): 19.5–19.9 AB at 0.75–3.8 µm, 17.8–18.8 AB at 3.8–5.0 µm. DR1 has 2 surveys; no official DR1 depth is published | [Bock et al. 2026](https://arxiv.org/abs/2511.02985) |
| Pixel scale | 6.15″ (spectral images); 12.9″ (cube) | ES Table 2, 2.5 |
| Exposure | 113.58 s per image (`XPOSURE`) | ES Table 2; file |
| Formats | FITS (multi-extension), PNG (HiPS), ECSV and YAML (some calibration files) | archive |
| Data volume | 945,725 wide + 233,681 deep spectral images (TAP count) × about 66 MB = about 77 TB; cube 12,288 × 320.9 MB = 3.94 TB; calibration 88 files, 1.7 GB | archive (S3 listing, TAP) |
| Access rights | public; no account needed for any route below | AUG |

**Not in DR1:** no source catalogue (High Reliability Source Catalog V1 planned for August 2027, V2 with DR2 in December 2027, [release timeline](https://caltech-ipac.github.io/spherex-archive-documentation/spherex-data-releases)); no Survey 3–4 data (Quick Release 3); no raw Level 0/1 data; no mosaics other than the cube (the IRSA Mosaic Tool makes them on request).

**Releases.** QR (Quick Release) = weekly releases of new images. QR3 holds Surveys 3–4 with the same processing as DR1; DR1 + QR3 form one uniform set. QR2 (older processing) is no longer searchable, stays downloadable until February 2027, and should not be mixed with DR1/QR3 without care. QR1 is retired. (AUG "Data Releases")

## Product inventory

The last column is the example that `python download_data.py --examples` saves in `data/`.

| Product | What it is | Format | Typical size | Where to get it | Example in `data/` |
|---|---|---|---|---|---|
| [Level-2 spectral images, wide survey](#level-2-spectral-images-wide-survey) | one calibrated image per detector per exposure | FITS, 6 extensions | 65–66 MB | SIA `spherex_dr1`; S3 `dr1/level2/` | `cutout_2025W25_2A_0442_2_D3.fits`, `l2_headers_2025W25_2A_0442_2_D3.json`, `stamps/star/2025W25_2A_0442_2_D3.fits`, `sia_star.ecsv` |
| [Level-2 spectral images, deep fields](#level-2-spectral-images-deep-fields) | same format, the two deep fields | FITS, 6 extensions | 65–66 MB | SIA `spherex_dr1_deep`; S3 `dr1/level2/` | `l2_headers_<obs_id>_D2.json`, `tap_nep_counts.ecsv`, `tap_nep_d2.ecsv` |
| [Spectral image cutouts](#spectral-image-cutouts) | a sub-image of any spectral image, made on request | FITS, 6 extensions | about 4 MB (mostly the EPSF table) | IRSA cutout service | `cutout_2025W25_2A_0442_2_D3.fits` |
| [All-sky spectral cube](#all-sky-spectral-cube) | 12,288 HEALPix tiles, 102 channels | FITS, 5 extensions | 320.9 MB per tile | SIA `spherex_dr1_cube`; S3 `dr1/hips5_cube/` | `cube_2195_headers.json`, `cube_2195_planes15-32-50_rows0-511.fits`, `cube_2195_planesall_rows282-288.fits` |
| [HiPS tree](#hips-tree) | PNG pictures of the cube for sky viewers | PNG + text | about 30 kB per tile frame | S3 `dr1/spherex_allsky_cube/`; IRSA HiPS server | `hips_properties.txt`, `hips_spectral_channels.ecsv`, `hips_Npix2195_32.png` |
| [Spectral WCS](#calibration-products) | per-pixel central wavelength and bandwidth | FITS | 33 MB per detector | S3 `dr1/spectral_wcs/` | `calib/sample_spectral_wcs_D3.fits`, `spectral_wcs_patch_D3_*.fits` |
| [Spectral channels](#calibration-products) | channel number of every pixel; table of the 102 channels | FITS | 4.2 MB | S3 `dr1/spectral_channels/` | `spectral_channels.fits` |
| [Solid angle pixel map](#calibration-products) | solid angle of every pixel | FITS | 16.7 MB per detector | S3 `dr1/solid_angle_pixel_map/` | `calib/sample_solid_angle_pixel_map_D3.fits` |
| [ePSF](#calibration-products) | effective PSF per detector zone (same as the EPSF extension) | FITS table | 7.9–8.1 MB per detector | S3 `dr1/epsf/` | `calib/headers_epsf_D3.json`, `calib/headers_epsf_v2_D3.json` |
| [Absolute gain matrix](#calibration-products) | converts e⁻/s to MJy/sr, per pixel | FITS | 16.7 MB per detector | S3 `dr1/abs_gain_matrix/` | `calib/sample_abs_gain_matrix_D3.fits` |
| [Dark current](#calibration-products) | dark current per pixel | FITS | 16.7 MB per detector | S3 `dr1/dark/` | `calib/sample_dark_D3.fits` |
| [Dichroic mask](#calibration-products) | pixels with ≥ 50 % throughput loss at the dichroic | FITS | 4.2–16.7 MB | S3 `dr1/dichroic/` | `calib/sample_dichroic_D3.fits` |
| [Nonfunctional pixel mask](#calibration-products) | permanently dead pixels | FITS, 8 layers | 33.6 MB per detector | S3 `dr1/nonfunc_v2/` | `calib/sample_nonfunc_v2_D3.fits` |
| [Nonlinearity parameters](#calibration-products) | detector nonlinearity coefficients | FITS, 5 layers | 83 MB per detector | S3 `dr1/nonlinear_pars/` | `calib/sample_nonlinear_pars_D3.fits` |
| [Read noise parameters](#calibration-products) | per-pixel electronic noise | FITS, 2 layers | 50 MB per detector | S3 `dr1/readnoise_pars/` | `calib/sample_readnoise_pars_D3.fits` |
| [Electronic gain factors](#calibration-products) | electrons per ADU for each readout channel | YAML | 5.5 kB | S3 `dr1/gain_factors/` | `calib/gain_factors_spx_base-2026-191.yaml` |
| [Initial distortion (SIP)](#calibration-products) | starting distortion polynomial for astrometry | FITS header only | 5.8 kB | S3 `dr1/sip/` | `calib/sip_D3_spx_cal-sip-v1-2026-191.fits` |
| [Crosstalk parameters](#calibration-products) | electrical crosstalk amplitudes | ECSV | 1–9 kB | S3 `dr1/xtalk_class1/`, `dr1/xtalk_class2/` | `calib/xtalk_class1_D3_*.ecsv`, `calib/xtalk_class2_D3_*.ecsv` |
| [Atmospheric templates](#calibration-products) | helium, aurora and shuttle-glow emission patterns | FITS | 49 kB–16.7 MB | S3 `dr1/he_template/`, `dr1/aurora_template/`, `dr1/shuttle_glow_template/` | `calib/sample_he_template_D1.fits`, `calib/aurora_template_D1_*.fits`, `calib/shuttle_glow_template_D5_*.fits` |
| [Zodi scaling](#calibration-products) | wavelength-dependent scale factor of the zodiacal-light model | ECSV | 2.5 kB per detector | S3 `dr1/zodi_scaling_v2/` | `calib/zodi_scaling_v2_D1..6_*.ecsv` |
| [Flux corrections](#calibration-products) | per-pixel factors to put QR2 fluxes on the DR1 calibration | FITS | 16.7 MB per detector | S3 `dr1/l3_flux_corrections/` | `calib/sample_l3_flux_corrections_D3.fits` |
| [Archive records](#archive-records-sia-tap-and-datalink) | one row per file: position, time, band, URLs | VOTable (via SIA/TAP), DataLink | ~1 kB per row | SIA, TAP `spherex.*`, DataLink | `sia_star.ecsv`, `sia_star_qr3.ecsv`, `sia_star_cube.ecsv`, `tap_coverage_dr1.ecsv`, `tap_schema_spherex.ecsv`, `tap_dr1_cal.ecsv`, `datalink_*.ecsv`, `s3_list_*.json` |

Related but not part of DR1: QR3 spectral images (SIA `spherex_qr3`, `spherex_qr3_deep`; S3 `qr3/`; same format as DR1); QR2 spectral images (S3 `qr2/`, download only); the SPHEREx List of Ice Sources (SPLICES, an input target list at IRSA).

## Products

### Level-2 spectral images (wide survey)

**What it is.** One calibrated image per detector per exposure, in surface brightness (MJy/sr), for the all-sky survey. Each pixel has its own wavelength (LVF). Collection `spherex_dr1`: 945,725 files (TAP, 2026-12-14).

**How it is made** (ES 3). Onboard slope fitting of the sample-up-the-ramp (SUR) readout → Level 1 (e⁻/s) → flags for blooming, snowballs and halos → nonlinearity correction → variance → persistence mask → bad-pixel flags → dark subtraction → absolute gain (MJy/sr) → astrometry against Gaia DR3 (SIP distortion) → source mask from the SPHEREx Reference Catalog → outlier and streak flags → zodiacal-light model → quality checks (L2 DQA). An image is archived only if `FINAST = 0`, `L2DQAFLG = Pass`, it is outside the South Atlantic Anomaly and `N_TRANSIENT < 435,000` (ES 3.2.12). So some exposures do not have all six detectors.

**File name** (ES Table 3, AUG): `level2_2025W25_2A_0442_2D3_spx_l2b-v27-2026-213.fits`

| Piece | Example | Meaning |
|---|---|---|
| planning period | `2025W25_2A` | year 2025, week 25, first (1) or second (2) half of the week, plan version letter (A, B, ...); the first science plan is `2025W17_4B` |
| large slew counter | `0442` | counts the large slews of the plan (starts at 0) |
| small slew counter | `2` | 1–4 small slews after each large slew |
| observation ID | `2025W25_2A_0442_2` | = planning period + large slew + small slew (`OBSID`, SIA `obs_id`) |
| detector | `D3` | 1–6 |
| version | `l2b-v27` | file version |
| processing date | `2026-213` | year and day of year (2026-213 = 1 August 2026) |

**Where it lives.** `https://irsa.ipac.caltech.edu/ibe/data/spherex/dr1/level2/<planning period>/l2b-v<version>-<date>/<detector>/<file>` and the same path under `s3://nasa-irsa-spherex/dr1/level2/` (HTTPS: `https://nasa-irsa-spherex.s3.amazonaws.com/dr1/level2/...`). `dr1/level2/` has 110 planning periods (file). Images that went through the astrometry retry are in sibling folders named `l2b_retry-v<version>-<date>/` (file).

**Extensions** (ES 2.2; file)

| HDU | Name | Shape | Type | Unit | Content |
|---|---|---|---|---|---|
| 0 | PRIMARY | none | | | only `VERSION` (pipeline version) |
| 1 | IMAGE | 2040 × 2040 | float32 | MJy/sr | calibrated surface brightness; zodiacal light **not** subtracted; NaN = no measurement |
| 2 | FLAGS | 2040 × 2040 | int32 | bitmask | pixel flags, see table below (`EXTTYPE = 'MASK'`) |
| 3 | VARIANCE | 2040 × 2040 | float32 | (MJy/sr)² | variance per pixel (read noise + Poisson) |
| 4 | ZODI | 2040 × 2040 | float32 | MJy/sr | zodiacal-light model (`ZODIMDL = 'KEL98_WAVESCL_V1'`: Kelsall et al. 1998 model scaled per wavelength) |
| 5 | EPSF | 441 rows (451 for detector 3) | table | | effective PSFs, one per zone; columns below |
| 6 | WCS-WAVE | 1 row | table | µm | lookup table for the wavelength WCS "W" |

**EPSF table** (ES 4.1.2, 4.2.3; file TUNIT): zones of a 21 × 21 grid (11 × 41 for detector 3), ordered "x-fast then y" (`ORDERING`).

| Column | Unit | Meaning |
|---|---|---|
| `BINX`, `BINY` | | zone indices |
| `XCENTER`, `YCENTER` | pixel | zone centre (0-based full-detector pixels) |
| `XWIDTH`, `YWIDTH` | pixel | zone size |
| `NSTAR` | | number of star measurements used |
| `NEFF_MEAN` | pixel | effective number of pixels of a point source, N_eff = 1/Σ P² (mean over sub-pixel positions) |
| `CWAVE`, `CBAND` | µm | typical central wavelength and bandwidth of the zone |
| `EPSF` | | 33 × 33 model, 5× oversampled (`OVSMPX = OVSMPY = 5`), sum = 1; value = fraction of flux in a pixel at that offset |

**WCS-WAVE table** (AUG; file): `X` and `Y` = control-point positions in pixels (9 × 14 for detector 3), `VALUES` = (wavelength, bandwidth) at each control point. Bilinear interpolation reproduces the per-pixel calibration CWAVE to 0.0012 µm for 99 % of pixels (`WLERRP99` in the spectral WCS file; we measured the same on detector 3). For science use the [spectral WCS](#calibration-products) files (ES 2.2).

**Pixel flags** (ES Table 16; file `MSKNnnnn` name, `MSKMnnnn` value, `MSKDnnnn` description). "Phot" = masked by the pipeline photometry (ES 3.3); "Bkg" = masked for its background estimate; "Cube" = input pixel rejected when the cube was built (ES 2.5).

| Bit | Value | Name | Meaning | Phot | Bkg | Cube |
|---|---|---|---|---|---|---|
| 0 | 1 | TRANSIENT | transient (cosmic ray, or charge spill from a bright star) during the readout; first ~10 s may be missed | | yes | yes |
| 1 | 2 | OVERFLOW | overflow threshold (about half of full well) reached | | yes | kept, propagated |
| 2 | 4 | SUR_ERROR | onboard processing error; with TRANSIENT or OVERFLOW = early event | yes | yes | yes |
| 6 | 64 | NONFUNC | permanently unusable pixel | yes | yes | yes |
| 7 | 128 | DICHROIC | low throughput at the dichroic (bands 3 and 4) | | | yes |
| 9 | 512 | MISSING_DATA | data lost before reaching the ground | yes | yes | yes |
| 10 | 1024 | HOT | hot pixel in this exposure | yes | yes | yes |
| 11 | 2048 | COLD | anomalously low signal in this exposure | yes | yes | yes |
| 12 | 4096 | FULLSAMPLE | full readout history kept (rotating 8 × 32 region); informational | | | |
| 14 | 16384 | PHANMISS | phantom-pixel correction not applied | | | yes |
| 15 | 32768 | NONLINEAR | no reliable nonlinearity correction | yes | yes | yes |
| 17 | 131072 | PERSIST | persistent charge above threshold | yes | yes | yes |
| 19 | 524288 | OUTLIER | outlier found by the outlier module | | yes | kept, propagated |
| 20 | 1048576 | CROSSTALK | electrical crosstalk (types 1 and 2) | | | yes |
| 21 | 2097152 | SOURCE | pixel mapped to a known catalogued source (mask radius from its magnitude; sources fainter than 19 AB not masked) | | yes | kept, propagated |
| 22 | 4194304 | GHOST | ghost of a bright source in the same exposure | | | |
| 23 | 8388608 | GHOST_FPA | ghost from another detector (unused in DR1) | | | |
| 24 | 16777216 | GHOST_EXT | ghost from a source outside the field of view | | | |
| 25 | 33554432 | STREAK | streak, e.g. satellite | | | yes |
| 26 | 67108864 | BLOOM | source blooming | yes | yes | yes |
| 27 | 134217728 | SNOWBALL | snowball (large cosmic-ray charge deposit) | yes | yes | yes |
| 28 | 268435456 | HALO | halo around a transient | yes | yes | yes |
| 29 | 536870912 | SATELLITE_HALO | halo around a satellite streak | yes | yes | yes |

Bits 3, 4, 5, 8, 13, 16, 18, 30 and 31 are not used. The FLAGS header does not always list every bit: in 453 DR1 images we checked, SNOWBALL was listed only in images with snowballs (411) and SATELLITE_HALO in none (file). Use the bit numbers above (`helpers.full_bitmask()`).

**Header keywords of the IMAGE extension** (ES Table A.35; file). FLAGS, VARIANCE and ZODI repeat most of them.

| Group | Keywords | Meaning |
|---|---|---|
| identity | `DETECTOR`, `OBSID`, `EXPIDN`, `DATE` | detector 1–6 (1–3 short-wave, 4–6 mid-wave), observation ID, integer exposure ID, file creation time |
| units | `BUNIT`, `EXTTYPE` | `MJy / sr`; `IMAGE` (FLAGS: `MASK`) |
| time | `TIMESYS`, `MJDREF`, `DATE-OBS`, `MJD-OBS`, `DATE-BEG`, `MJD-BEG`, `DATE-AVG`, `MJD-AVG`, `DATE-END`, `MJD-END`, `XPOSURE`, `TELAPSE` | UTC; start, middle, end as ISO date and MJD; `XPOSURE` = 113.58 s integration time; `TELAPSE` = 118.19 s elapsed time (includes discarded frames) |
| readout | `TSAMP`, `KOVR_A/R/P`, `OVRDLY`, `SURLIM`, `SURDLY`, `TRANDLY`, `TCUT`, `KEN_A/R/P`, `KSN_A/R/P`, `NSKIP`, `NVISITROW`, `NVISITCOL`, `MPHAN`, `NCHANNEL`, `WCHANNEL`, `JREF`, `KREF`, `JACTIVE`, `KACTIVE` | frame time 1.5349 s, overflow and transient thresholds, number of frames, readout geometry (32 channels of 64 columns, 2040 × 2040 active pixels) |
| survey plan | `SPS_TARGET`, `SPS_FLAGS`, `OBS_IN_SBAND`, `NON_SURVEY`, `SPS_ELON`, `SPS_ELAT`, `SPS_EPA` | planned target; `all_sky` or `deep_north` (file); planned boresight in ecliptic coordinates; `SPS_EPA` = 0 → Survey 1, 180 → Survey 2 for all-sky data in the first 12.5 months (ES 2.2) |
| orbit | `SGT_LAT_MIDPT`, `SGT_LON_MIDPT`, `SGT_MIN_GCD2SAA`, `X_SC(_START/_END)`, `Y_SC...`, `Z_SC...`, `VX_SC...`, `VY_SC...`, `VZ_SC...`, `XYZ_SC_SYSTEM`, `VXYZ_SC_SYSTEM` | ground track at mid-exposure, distance to the South Atlantic Anomaly, geocentric spacecraft position (km) and velocity (km/s) |
| orientation | `DETCOORD` | `sky`: mid-wave detectors flipped in x to match the short-wave view |
| quality | `L1DQAFLG`, `L2DQAFLG`, `FINAST`, `PSF_FWHM`, `PXSRCMSK` | quality checks; astrometry 0 = good, 1 = partly good, > 1 = poor; PSF FWHM in arcsec (one fixed value per detector in DR1, file); % of pixels flagged SOURCE |
| flag counts | `L2 N_TRANSIENT`, `L2 N_OVERFLOW`, `L2 N_SUR_ERROR`, `L2 N_NONFUNC`, `L2 N_DICHROIC`, `L2 N_MISSING`, `L2 N_FULLSAMPLE`, `L2 N_PHANMISS`, `L2 N_SNOWBALL`, `L2 N_BLOOM`, `L2 N_HALO`, `L2 N_SAT_HALO`, `L2 N_NONLINEAR`, `L2 N_PERSIST`, `L2 N_HOT`, `L2 N_COLD`, `L2 N_TRAN_NB`, `L2 N_PERS_NB`, `L2 N_SOURCE`, `L2 N_XTALK`, `L2 N_GHOST`, `L2 N_GHOST_FPA`, `L2 N_GHOST_EXT`, `L2 N_BLOOM_NS`, `L2 N_SNOW_NS`, `L2 N_OUTLIER`, `L2 SATSTRKS_PXS`, `L2 SATSTRKS`, `PSTHRESH` | number of pixels with each flag (HIERARCH keywords: in astropy use `header["L2 N_HOT"]`); persistence threshold (e⁻/s) |
| cosmic rays | `SNWSTRK`, `NBLMSRCS`, `SNW7-5CT`, `SNW3-1CT`, `SNW2-5CT`, `SNW6-5CT`, `NSNOWSRC`, `NBLM5SCS` | counts of snowballs and bloomed sources |
| astrometry fit | `DAXIS`, `CONTRAST`, `MATCH_NSTARS`, `QS_NMATCH_VAR`, `ASTRONETSOLVED`; `WCSRETRY`, `RETRY_WCSMODE`, `WCSSEED`, `WCSSEEDOBS`, `WCSSEEDFIN` (only in retried images) | fit diagnostics; retry mode and the seed image used (ES 3.2.8) |
| solid angle | `OMEGA_MEDIAN`, `OMEGA_STDDEV` | median and spread of the pixel solid angle, arcsec² |
| airglow | `HE_AG_MODL`, `HE_AG_AMPL`, `HE_AG_XSLOPE`, `HE_AG_CHI2R`, `HE_AG_RMS_PK`, `HE_AG_BKG_MED`, `HE_AG_BKG_MOD`, `HE_AG_BKG_DEG`, `HE_AG_BKG_COEFF`, `HE_AG_BKG_C*` (detectors 1–2); `AURORA_CORR`, `SHUTTLE_GLOW_CORR`, `HE_AIRGLOW_CONT`, `SHUTTLE_GLOW_CONT`, `AURORA_CONT` | fit of the 1.083 µm helium-line template and correlations with the aurora and shuttle-glow templates; the emission is **not** subtracted (ES 3.1) |
| sky WCS | `WCSAXES`, `CRPIX1/2`, `CRVAL1/2`, `PC1_1`…`PC2_2`, `CDELT1/2`, `CUNIT1/2`, `CTYPE1/2` (`RA---TAN-SIP`), `LONPOLE`, `LATPOLE`, `RADESYS` (`ICRS`), `A_*`, `B_*`, `AP_*`, `BP_*` (3rd-order SIP) | pixel → RA/Dec with distortion |
| WCS "A" | `WCSAXESA`, `CRPIX1A/2A`, `CRVAL1A/2A`, `CDELT1A/2A`, `CUNIT1A/2A`, `CTYPE1A/2A` (`LINEAR`), `LATPOLEA`, `WCSNAMEA` | pixel → 0-based full-detector pixel (useful in cutouts) |
| WCS "W" | `WCSAXESW`, `WCSNAMEW`, `CNAME1W/2W`, `CRPIX1W/2W`, `CRVAL1W/2W`, `CDELT1W/2W`, `CUNIT1W/2W` (`um`), `CTYPE1W/2W` (`WAVE-TAB`), `PV1_3W`, `PV2_3W`, `PS1_0W`…`PS2_2W` | pixel → wavelength and bandwidth through the WCS-WAVE table |
| provenance | `HISTORY` | pipeline modules and the IDs of the calibration files used |

**Open it** (byte-range read; nothing downloaded up front):

```python
from astropy.io import fits
url = ("https://nasa-irsa-spherex.s3.amazonaws.com/dr1/level2/2025W25_2A/l2b-v27-2026-213/3/"
       "level2_2025W25_2A_0442_2D3_spx_l2b-v27-2026-213.fits")
with fits.open(url, use_fsspec=True) as hdul:
    hdr = hdul["IMAGE"].header
    stamp = hdul["IMAGE"].section[995:1006, 575:586]   # 11 x 11 pixels around detector pixel (580, 1000)
    flags = hdul["FLAGS"].section[995:1006, 575:586]
```

**Caveats.**
- IMAGE includes zodiacal light and atmospheric emission (helium 1.083 µm in bands 1–2, aurora, shuttle glow); subtract ZODI yourself.
- SOURCE is not a problem flag; your own target is flagged SOURCE.
- WCS-WAVE is approximate; use the spectral WCS files for science.
- `PSF_FWHM` is one fixed value per detector, not a per-exposure measurement (file: the same value for each detector in all 453 images we checked).
- The pipeline adds a 3 % systematic error in quadrature to photometric errors (ES 3.3).
- Image artefacts (ghosts, stray light, crosstalk, cosmic-ray glow, satellite streaks) are described in ES 2.3; a list of strongly affected images is at <https://spherex.caltech.edu/page/anomalyimages>.

### Level-2 spectral images (deep fields)

**What it is.** Spectral images of the two deep fields, near the north ecliptic pole (centred near RA 270°, Dec +66°) and close to the south ecliptic pole (near RA 80°, Dec −62°; archive, image centres). Same format, naming and folders as the wide survey; collection `spherex_dr1_deep`: 233,681 files (TAP, 2026-12-14).

**How it is made.** Same pipeline. The deep-field pointings repeat a highly overlapping tiling pattern (ES 1.4).

**Structure.** As the wide survey. `SPS_FLAGS = 'deep_north'` in deep-field images (file).

| At the north ecliptic pole (RA 270.0, Dec 66.5607) | Detector 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| wide-survey images (`spherex_dr1`) | 0 | 219 | 0 | 0 | 220 | 0 |
| deep-field images (`spherex_dr1_deep`) | 3831 | 3450 | 3207 | 3816 | 3447 | 3103 |

**Open it.** Count or list deep images with TAP (an SIA query at the pole returns about 21,000 rows):

```python
import io, requests
from astropy.table import Table
adql = ("SELECT obs_id, energy_bandpassname, t_min, access_url FROM spherex.obscore "
        "WHERE obs_collection = 'spherex_dr1_deep' AND energy_bandpassname = 'SPHEREx-D2' "
        "AND CONTAINS(POINT('ICRS', 270.0, 66.5607), s_region) = 1")
r = requests.post("https://irsa.ipac.caltech.edu/TAP/sync", data={"QUERY": adql, "LANG": "ADQL"}, timeout=600)
deep = Table.read(io.BytesIO(r.content), format="votable")
```

**Caveats.** A search of `spherex_dr1` alone ignores the deep coverage. The rule "`SPS_EPA` 0 → Survey 1, 180 → Survey 2" is defined for all-sky data; deep-field exposures also use other angles (file: `2025W17_4B_0287_4` D3 has `SPS_EPA = 272.37`). The IRSA Mosaic Tool uses only all-sky images (ES 3.4.2).

### Spectral image cutouts

**What it is.** A rectangular piece of a spectral image, cut by IRSA on request. Same six extensions; IMAGE, FLAGS, VARIANCE and ZODI are cut; WCS-WAVE is adjusted to the cutout; EPSF is copied unchanged (AUG).

**How to get one** ([IRSA cutout service](https://irsa.ipac.caltech.edu/ibe/cutouts.html)): append `?center=<x>,<y>[unit]&size=<w>[,<h>][unit]` to the image `access_url` (`/ibe/data/...` URLs only).

| Parameter | Values |
|---|---|
| `center` | RA,Dec in degrees (default) or `rad`; pixel position with `px`/`pix`/`pixels` |
| `size` | full width (and height) in degrees (default), `arcsec`, `arcmin`, `rad` or pixels |
| `gzip` | SPHEREx cutouts are not gzipped |

```python
from astropy.io import fits
url = ("https://irsa.ipac.caltech.edu/ibe/data/spherex/dr1/level2/2025W25_2A/l2b-v27-2026-213/3/"
       "level2_2025W25_2A_0442_2D3_spx_l2b-v27-2026-213.fits")
cut = fits.open(url + "?center=219.107321,18.303177&size=2arcmin")
x0, y0 = cut["IMAGE"].header["CRPIX1A"], cut["IMAGE"].header["CRPIX2A"]   # detector pixel = cutout pixel + 1 - CRPIX?A
```

**Caveats.** Every cutout contains the full EPSF table (3.9 MB for detector 3), however small the cutout. Cutouts are aligned with the detector, not north-up. A request partly outside the image is clipped; fully outside gives an error. Find the PSF zone from 0-based detector pixels: `x_det = x_cutout + 1 - CRPIX1A` (AUG).

### All-sky spectral cube

**What it is.** The DR1 spectral images resampled onto a fixed sky grid in 102 channels (channels 1–17 of each detector). Collection `spherex_dr1_cube`.

**How it is made** (ES 2.5, 3.4). ZODI subtracted from each image; input pixels with any of TRANSIENT, SUR_ERROR, NONFUNC, DICHROIC, MISSING_DATA, HOT, COLD, PHANMISS, NONLINEAR, PERSIST, CROSSTALK, STREAK, BLOOM, SNOWBALL, HALO, SATELLITE_HALO rejected; about 2000 images with strong artefacts left out. Each pixel is assigned to its channel with the spectral-channel map and dropped into the nearest cube pixel (a histogram: no interpolation); the cube value is the plain mean, NHITS the number of input pixels. FLAGS is the bitwise OR of OVERFLOW, SOURCE and OUTLIER of the contributing pixels.

**Tiles and file names.** HEALPix order 5 (nside 32), NESTED numbering: 12,288 tiles of about 1.8° × 1.8°, each 512 × 512 pixels of 12.9″ (HiPS `hips_pixel_scale = 0.0035786°`) in the HPX projection.

| Piece | Example | Meaning |
|---|---|---|
| folder | `dr1/hips5_cube/hips_20261026/` | cube version (tile files written on 2026-10-26, header `DATE`) |
| `Norder5` | | HEALPix order 5 |
| `Dir0` | `Dir<D>` | D = 10000 × floor(N / 10000): `Dir0` or `Dir10000` |
| `Npix2195_cube.fits` | `Npix<N>_cube.fits` | N = NESTED tile index; `healpy.ang2pix(32, ra, dec, lonlat=True, nest=True)` |

All 12,288 files are 320,909,760 bytes (file listing).

**Extensions** (ES 2.5.1; file)

| HDU | Name | Shape (planes × y × x) | Type | Unit | Content |
|---|---|---|---|---|---|
| 0 | PRIMARY | none | | | `VERSION`, `TIMESYS`, `DATE-BEG/END`, `MJD-BEG/END` (first and last input), `ORIGIN`, `TELESCOP`, `INSTRUME`, `BLANKCH` (blank channels), `DATE` |
| 1 | IMAGE | 102 × 512 × 512 | float32 | MJy/sr | mean surface brightness, zodi subtracted |
| 2 | NHITS | 102 × 512 × 512 | int32 | count | number of input pixels averaged |
| 3 | FLAGS | 102 × 512 × 512 | int32 | bitmask | OR of OVERFLOW, SOURCE, OUTLIER; header names the L2 bits with `MSKNnnnn` keywords (all except FULLSAMPLE; ES 3.4.9 says `MP_<flag>`) |
| 4 | SPECTRAL_CHANNELS | 102 rows | table | | one row per plane |
| 5 | WCS-WAVE | 1 row | table | µm | `PLANE` (102), `WAVELENGTHS` (1 × 102), `BANDWIDTHS` (1 × 102) |

Image-extension keywords: `CTYPE1/2 = RA---HPX/DEC--HPX`, `PV2_1 = 4`, `PV2_2 = 3`, `CRPIX1/2`, `PC1_1`…`PC2_2`, `CRVAL1/2`, `LONPOLE`, `LATPOLE`, `RADESYS`, `ORDER` (5), `NPIX` (tile index), `CTYPE3 = WAVE-TAB` with `PS3_0 = WCS-WAVE`, `PS3_1 = WAVELENGTHS`, `PS3_2 = PLANE`, `PV3_3`, `NCHAN` (102), `WLMIN`, `WLMAX`, `BUNIT`.

**SPECTRAL_CHANNELS columns** (ES 3.4.8; file)

| Column | Unit | Meaning |
|---|---|---|
| `DETECTOR` | | detector 1–6 |
| `SUBCHAN` | | channel 1–17 within the detector |
| `WAVELENGTH` | µm | median central wavelength of the channel's pixels |
| `WL_MIN`, `WL_MAX` | µm | range of the pixels' central wavelengths (3σ clipped) |
| `R`, `R_STD` | | median resolving power and its spread |
| `BANDWIDTH` | µm | median bandwidth |

Plane index (0-based) = 17 × (detector − 1) + (channel − 1).

```python
import healpy as hp
from astropy.io import fits
tile = hp.ang2pix(32, 219.107321, 18.303177, lonlat=True, nest=True)
url = ("https://nasa-irsa-spherex.s3.amazonaws.com/dr1/hips5_cube/hips_20261026/Norder5/"
       f"Dir{tile // 10000 * 10000}/Npix{tile}_cube.fits")
with fits.open(url, use_fsspec=True) as cube:
    plane = cube["IMAGE"].section[32, :, :]          # one 512 x 512 channel (1.592 um), about 1 MB
```

**Caveats** (ES 2.5.2).
- No variance extension: estimate errors from blank sky.
- Planes 50 and 51 (0-based; detector 3 channel 17 and detector 4 channel 1, `BLANKCH = 'D3:17,D4:01'`) are all NaN with NHITS = 0 and FLAGS = 0. NaN with FLAGS = 0 elsewhere = no coverage.
- Airglow stripes, strongest in the 1.075 µm plane (helium 1.083 µm); extended sources with strong lines (e.g. Brackett α) also make stripes that do not average down.
- SOURCE in the cube marks catalogued sources: do not mask on it.
- HPX projection: north is not up and many FITS viewers draw the tiles distorted.
- Pixels are 12.9″, about twice the native pixel; for precise photometry of single objects use the spectral images.
- The mosaic description (ES 3.4.8) mentions 4 world axes (wavelength and bandwidth); the cube files have 3 (wavelength only) (file).

### HiPS tree

**What it is.** A HiPS (Hierarchical Progressive Survey) cube of PNG images made from the FITS cube with CDS HipsGen, for sky viewers such as Aladin and IRSA Firefly; one frame per channel (102 frames). For display only (ES 2.5.1).

**Where.** S3 `dr1/spherex_allsky_cube/` (in the bucket each tile has its own folder: `Norder<k>/Dir<D>/Npix<n>/Npix<n>_<f>.png`; see `LAYOUT.md` there); served in the standard layout at <https://irsa.ipac.caltech.edu/data/hips/SPHEREx/spherex_allsky_cube> (`hips_service_url`).

| File | Content |
|---|---|
| `properties` | HiPS description: `hips_order = 5`, `hips_tile_width = 512`, `hips_cube_depth = 102`, `hips_pixel_cut = 0 40`, `hips_pixel_function = asinh`, `t_min`, `t_max`, `em_min`, `em_max`, `data_cube_crval3_arr` (wavelength of each frame) |
| `spectral_channels.ecsv` | `FRAME`, `GLOBAL_CHAN`, `DETECTOR`, `SUBCHAN`, `WAVELENGTH`, `WL_MIN`, `WL_MAX`, `R`, `R_STD`, `BANDWIDTH` |
| `Norder0`…`Norder5/` | PNG tiles; frame 0 = `Npix<n>.png`, frame f = `Npix<n>_<f>.png`; `Norder3/Allsky_<f>.png` previews |
| `Norder5/.../Npix<n>_cube.fits` | the FITS cube tile (same as `dr1/hips5_cube/`) |
| `Moc.fits`, `HpxFinder/`, `index.html`, `LAYOUT.md` | coverage map, index of input tiles, web page, layout notes |

```python
import io, requests, matplotlib.image as mpimg
url = "https://nasa-irsa-spherex.s3.amazonaws.com/dr1/spherex_allsky_cube/Norder5/Dir0/Npix2195/Npix2195_32.png"
png = mpimg.imread(io.BytesIO(requests.get(url, timeout=60).content))   # 512 x 512 x 4 (RGBA), row 0 = top
```

**Caveats.** PNG values are a fixed 0–40 MJy/sr asinh stretch, not measurements. PNG row 0 is the top of the picture (FITS row 0 is the bottom). Frames 50 and 51 have no PNG files (file).

### Calibration products

All under `dr1/<folder>/<version>/<detector>/` in the bucket and under `https://irsa.ipac.caltech.edu/ibe/data/spherex/dr1/`; file names `<product>_D<d>_spx_<version>.<ext>` (AUG "Browsable Directories"). Listed in TAP as collection `spherex_dr1_cal` (88 rows). DataLink lists the files used for each image. Versions below as in the bucket on 2026-12-14.

| Product (folder, version) | Detectors | Extensions and shape (file) | Unit | What it is for |
|---|---|---|---|---|
| `spectral_wcs` (cal-swcs-v5-2026-191) | 1–6 | CWAVE, CBAND 2040 × 2040 float32; WCS-WAVE table | µm | per-pixel central wavelength (50 % point of the cumulative transmission) and bandwidth (= CWAVE / R) (ES 4.3.1). Use these for science |
| `spectral_channels` (cal-sch-v2-2026-229) | all in one file | CHANNEL_MAP 2040 × 2040 uint8 (0–18; 1–17 = nominal channels, 0 and 18 = outside); SPECTRAL_CHANNELS 102 rows | | geometric channel of each pixel, used for the cube and mosaics; same map for all detectors (ES 4.3.2) |
| `solid_angle_pixel_map` (cal-sapm-v3-2026-191) | 1–6 | IMAGE 2040 × 2040 | arcsec² | pixel solid angle for MJy/sr → Jy (ES 4.3.4) |
| `epsf` (cal-epsf-v1-2026-191; v2 for detector 3) | 1–6 | EPSF table (441 rows; v2: 451) + EPSF_MOSAIC image of all models | | effective PSF library; DR1 images use v2 for detector 3 (DataLink) |
| `abs_gain_matrix` (cal-agm-v8-2026-191) | 1–6 | IMAGE 2040 × 2040 | MJy s / (e⁻ sr) | flat field and absolute calibration combined (ES 4.1.1) |
| `dark` (cal-drk-v6-2026-191) | 1–6 | IMAGE 2040 × 2040 | e⁻/s | dark current, subtracted before the gain (ES 4.1.3) |
| `dichroic` (base-2026-191) | 1–6 (non-zero only in 3, 4) | IMAGE 2040 × 2040 | 0/1 | 1 = throughput loss ≥ 50 % (= DICHROIC flag) |
| `nonfunc_v2` (base-2026-191) | 1–6 | 8 layers 2048 × 2048 uint8: COMBINED, DARKCURR, HIGHDRIFT, SPECCAL, TRANSIENT, OVERFLOW, OPTEFF, OOS | 0/1 | permanently non-functioning pixels (= NONFUNC flag); the layers' individual meanings are not documented |
| `nonlinear_pars` (base-2026-191) | 1–6 | Q_nl, b1, b2, b3, Qmax 2040 × 2040 | e⁻; e⁻ s⁻², s⁻³, s⁻⁴; e⁻ | only Q_nl is used (ES 3.2.2: about 1.4 × 10⁶ e⁻ in bands 1–3) |
| `readnoise_pars` (base-2026-191) | 1–6 | READNOISE-1 (float32), READNOISE-2 (float64), 2048 × 2048 | e⁻ (AUG) | per-pixel electronic noise for 1 read and for 71 reads (ES 4.3.4) |
| `gain_factors` (base-2026-191) | all in one file | YAML: `provenance`, `gains_1`…`gains_6` (32 values each), `num_channels` | e⁻/ADU | ADU → electrons per readout channel |
| `sip` (cal-sip-v1-2026-191) | 1–6 | header only (`A_*`, `B_*`, `AP_*`, `BP_*`, `CTYPE = X-SIP`) | | initial distortion for the astrometry fit |
| `xtalk_class1` (base-2026-191) | 1–3 | ECSV: `Channel`, `Coupling Amplitude` (32 rows) | | type-1 crosstalk (vertical ghosts, short-wave detectors) |
| `xtalk_class2` (base-2026-191) | 1–6 | ECSV: 32 × 32 matrix `Target_Channel_1..32`, rows = source channel | | type-2 crosstalk between readout channels |
| `he_template` (base-2026-191) | 1, 2 | IMAGE 2040 × 2040; `HE_WLAIR = 1.083` | | pattern of the 1.083 µm helium airglow line |
| `aurora_template` (base-2026-191) | 1 | IMAGE 102 × 102 | | auroral-line pattern |
| `shuttle_glow_template` (base-2026-191) | 5 | IMAGE 102 × 102 | | shuttle-glow pattern |
| `zodi_scaling_v2` (cal-zodi-v2-2026-254) | 1–6 | ECSV: `wavelength_um`, `ZodiScale`, `ZodiScale_err` (76 rows for detector 3) | µm, – | scale factor applied to the Kelsall model for the ZODI extension |
| `l3_flux_corrections` (cal-flxc-v1-2026-191) | 1–6 | IMAGE 2040 × 2040 | – | per-pixel factors to combine QR2 with DR1/QR3; not needed for DR1 + QR3 |

```python
from astropy.io import fits
from astropy.table import Table
base = "https://nasa-irsa-spherex.s3.amazonaws.com/dr1"
with fits.open(f"{base}/spectral_wcs/cal-swcs-v5-2026-191/3/spectral_wcs_D3_spx_cal-swcs-v5-2026-191.fits",
               use_fsspec=True) as swcs:
    cwave = swcs["CWAVE"].section[1000, 580]         # central wavelength [um] of detector pixel x=580, y=1000
epsf = Table.read(f"{base}/epsf/cal-epsf-v2-2026-191/3/epsf_D3_spx_cal-epsf-v2-2026-191.fits", hdu="EPSF")
```

**Caveats.**
- Shapes differ from the documentation in places (file): `nonfunc_v2` and `readnoise_pars` are 2048 × 2048 (they include the reference pixels); the aurora and shuttle-glow templates are 102 × 102 (ES and AUG say 2040 × 2040). The ES calls the read-noise layers READOUT-1/2; the files say READNOISE-1/2.
- The read-noise headers have no `BUNIT`, and their original file names mention "Variance"; check before using them as noise in electrons.
- Detector 3 has two ePSF files; v1 (21 × 21 zones) is not the one used by DR1 images.
- The AUG gives the spectral WCS folder as `cal-wcs-v...`; the bucket uses `cal-swcs-v5-2026-191`.
- All calibration files are in detector coordinates with mid-wave detectors flipped in x (`DETCOORD = 'sky'` in these files; the ES notes some early QR3/DR1 calibration headers have this keyword wrong).

### Archive records (SIA, TAP and DataLink)

**SIA answer** (one row per file; `https://irsa.ipac.caltech.edu/SIA?COLLECTION=...&POS=circle RA DEC RADIUS`). Columns, grouped (units and descriptions from the VOTable):

| Group | Columns |
|---|---|
| file | `access_url` (direct FITS URL at IRSA), `cloud_access` (JSON: S3 bucket, key, region), `access_format`, `access_estsize` (kB), `obs_publisher_did` (dataset ID for DataLink) |
| identity | `obs_id` (observation ID), `obs_collection`, `energy_bandpassname` (`SPHEREx-D1`…`D6`), `target_name` (survey-plan target), `proposal_title`, `obs_release_date` |
| position | `s_ra`, `s_dec` (deg, image centre), `s_region` (polygon), `s_fov` (deg), `s_xel1`, `s_xel2` (pixels), `s_pixel_scale` (arcsec), `s_resolution` (arcsec) |
| wavelength | `em_min`, `em_max` (m; whole detector), `em_res_power` (R) |
| time | `t_min`, `t_max` (MJD), `t_exptime` (s) |
| type | `dataproduct_type` (`image` or `cube`), `dataproduct_subtype`, `calib_level` (2 images, 3 cube), `obs_intent`, `algorithm_name` (`exposure` or `mosaic`) |
| mostly empty | `facility_name`, `instrument_name`, `energy_emband`, `facility_keywords`, `instrument_keywords`, `environment_photometric`, `proposal_id`, `proposal_pi`, `proposal_project`, `target_type`, `target_standard`, `target_moving`, `target_keywords`, `position_timedependent`, `t_resolution`, `t_xel`, `em_xel`, `pol_states`, `pol_xel`, `o_ucd`, `upload_row_id` |

**TAP tables** (`https://irsa.ipac.caltech.edu/TAP`; column lists in `TAP_SCHEMA.columns`): `spherex.obscore` (62 columns; one row per file, as SIA), `spherex.observation` (41), `spherex.plane` (54), `spherex.artifact` (12; file URL, size, checksum), `spherex.provenance_input` (2; links images to calibration files). Rows in `spherex.obscore` on 2026-12-14: `spherex_dr1` 945,725; `spherex_dr1_deep` 233,681; `spherex_dr1_cal` 88; `spherex_qr3` 430,743; `spherex_qr3_deep` 103,959 (QR3 grows weekly). The cube collection was not in `spherex.obscore` when we queried (use SIA). In TAP, `access_url` is a DataLink address; the `metrics_*` columns of `spherex.plane` were empty for our example image.

**DataLink** (`https://irsa.ipac.caltech.edu/datalink/links/spherex?ID=<obs_publisher_did>`): one row per link with `semantics` (`#this` = the image, `#cutout` = cutout service, `#calibration` = calibration files used), `access_url`, `description`, `content_type`, `content_length` (bytes), `cloud_access`, `center_ra`, `center_dec`.

## Access routes

| Route | Address | Notes |
|---|---|---|
| SPHEREx Data Explorer | <https://irsa.ipac.caltech.edu/applications/spherex> | web search, cutouts, Spectrophotometry Tool, Mosaic Tool |
| SIA v2 | `https://irsa.ipac.caltech.edu/SIA?COLLECTION=<c>&POS=circle+<ra>+<dec>+<r>` | collections `spherex_dr1`, `spherex_dr1_deep`, `spherex_dr1_cube`, `spherex_qr3`, `spherex_qr3_deep`; use the default VOTable answer (the CSV answer has more fields than columns because `cloud_access` contains commas); new data appear in SIA about a day after the other routes |
| TAP | `https://irsa.ipac.caltech.edu/TAP` (`/sync` for short queries) | tables `spherex.*`; calibration files: `obs_collection = 'spherex_dr1_cal'` |
| DataLink | `https://irsa.ipac.caltech.edu/datalink/links/spherex?ID=<did>` | files belonging to one image |
| Cutouts | `<access_url>?center=..&size=..` | see [Spectral image cutouts](#spectral-image-cutouts) |
| Browsable directories | <https://irsa.ipac.caltech.edu/ibe/data/spherex/> (`dr1/`, `qr3/`, `qr2/`) | wget/curl downloads |
| Amazon S3 | bucket `nasa-irsa-spherex`, region us-east-1, prefixes `dr1/`, `qr3/`, `qr2/`; HTTPS `https://nasa-irsa-spherex.s3.amazonaws.com/<key>` | anonymous; byte-range reads work; [IRSA cloud access](https://irsa.ipac.caltech.edu/cloud_access/#spherex) |
| Python | `astroquery.ipac.irsa`, `pyvo`, `astropy` + `fsspec` | [IRSA SPHEREx tutorials](https://caltech-ipac.github.io/irsa-tutorials/spherex) |
| Spectrophotometry Tool | Data Explorer, or the [stand-alone notebook](https://caltech-ipac.github.io/irsa-tutorials/spherex-spectrophotometry-tool/) | forced photometry with the Tractor and the ePSF at positions you give (ES 3.3); the official way to get spectra while there is no catalogue |
| Mosaic Tool | Data Explorer | cubes on your own grid; all-sky images only (ES 3.4) |
| Fornax | <https://docs.fornax.sciencecloud.nasa.gov/quick-start/> | NASA cloud platform for analysis next to the data |
| NERSC (optional) | `/global/cfs/cdirs/mp107c/yomori/spherex/` | some DR1 cutouts and cube tiles, `mp107c` members only; not needed by these notebooks |

No route needs an account.

## Units and conventions

| Quantity | Convention |
|---|---|
| Surface brightness | MJy/sr; 1 MJy = 10¹² µJy; 1 sr = 4.25 × 10¹⁰ arcsec² |
| Pixel solid angle | spectral image: `OMEGA_MEDIAN` ≈ 37.9 arcsec² (1 MJy/sr in one pixel ≈ 890 µJy); cube: 166 arcsec² = (12.88″)² (≈ 3900 µJy) |
| Flux | F = Σ (I × Ω) over the source pixels; AB magnitude m = 23.9 − 2.5 log₁₀(F / µJy) |
| νIν | νIν [nW m⁻² sr⁻¹] = 2998 × I [MJy/sr] / λ [µm] |
| Wavelength | µm in FITS files; metres in SIA/TAP (`em_min`, `em_max`) |
| Coordinates | ICRS; spectral images TAN-SIP; cube HPX (HEALPix projection); survey plan in ecliptic coordinates (`SPS_ELON`, `SPS_ELAT`, `SPS_EPA`) |
| Pixel indices | FITS keywords are 1-based; astropy returns 0-based positions; WCS "A" gives 0-based full-detector pixels; EPSF zone centres are 0-based |
| Detector orientation | `DETCOORD = 'sky'`: mid-wave detectors (4–6) flipped in x to match the short-wave view; y = 0 is the long-wavelength side (ES 3.2.9) |
| Time | UTC (`TIMESYS`); MJD with `MJDREF = 0`; `XPOSURE` = integration time, `TELAPSE` = elapsed time |
| Channels | 17 per detector, numbered 1–17; cube plane (0-based) = 17 × (detector − 1) + (channel − 1) |

## Known issues

- No source catalogue in DR1 (ES 2.1; [release timeline](https://caltech-ipac.github.io/spherex-archive-documentation/spherex-data-releases)).
- Atmospheric emission is not subtracted: helium 1.083 µm (bands 1–2, up to 30 × the zodiacal light, with weak leaks near 0.84, 1.25 and 1.49 µm), aurora, and lines at 0.78, 0.84, 0.93, 1.13, 1.81, 2.63, 2.75, 4.03 and 4.64 µm (ES 2.3).
- Pixels near the dichroic (long-wavelength end of band 3, short-wavelength end of band 4) have higher noise and less certain calibration (ES 2.4).
- Source masks can be too large or too small when the reference-catalogue magnitude is wrong; extended galaxies and nebulae are not masked (ES 2.4, 3.2.9).
- Ghosts, Moon stray light, an 8° stray-light artefact, crosstalk, cosmic-ray glow and diffuse optical transients affect some images (ES 2.3).
- Cube: no variance plane, two blank planes, airglow and emission-line stripes (ES 2.5.2).
- Flag definitions missing from some FLAGS headers (SNOWBALL, SATELLITE_HALO); see the flag table (file).
- Several shapes and names differ between the documentation and the files (calibration caveats above).
- Do not combine QR2 with DR1/QR3 without the flux corrections; QR2 downloads end in February 2027 (AUG).
- Archive services sometimes answer with errors or empty tables; retry.
- The photometry in the notebooks is deliberately simple (one PSF plus a flat background on 11 × 11-pixel stamps; 1-pixel apertures on the cube) and ignores neighbouring sources; the CIGALE filter curves of the cube channels (notebook 12) are approximations built from the channel table. For science-grade spectra use IRSA's Spectrophotometry Tool.

## How to cite

- Data DOIs (DR1 overview): spectral images [10.26131/IRSA678](https://www.ipac.caltech.edu/doi/10.26131/IRSA678); all-sky cube [10.26131/IRSA679](https://www.ipac.caltech.edu/doi/10.26131/IRSA679).
- Acknowledgement (DR1 overview, ES 1.6): "This publication makes use of data products from the Spectro-Photometer for the History of the Universe, Epoch of Reionization and Ices Explorer (SPHEREx), which is a joint project of the Jet Propulsion Laboratory and the California Institute of Technology, and is funded by the National Aeronautics and Space Administration."
- Papers ([IRSA SPHEREx page](https://irsa.ipac.caltech.edu/Missions/spherex.html)): mission, Bock et al. 2026, ApJ 999, 139; pipeline, Akeson et al. 2026, ApJS 285, 67; sky simulator, Crill et al. 2025, ApJS 281, 10; instrument and calibration, Korngut et al. 2026 (arXiv:2603.29835).

## Official documentation

- DR1 overview: <https://irsa.ipac.caltech.edu/data/SPHEREx/docs/overview_dr1.html>
- Explanatory Supplement v2.1: <https://irsa.ipac.caltech.edu/data/SPHEREx/docs/SPHEREx_Expsupp.pdf>
- SPHEREx Archive User Guide: <https://caltech-ipac.github.io/spherex-archive-documentation/>
- IRSA SPHEREx page: <https://irsa.ipac.caltech.edu/Missions/spherex.html>
- IRSA cutout service: <https://irsa.ipac.caltech.edu/ibe/cutouts.html>
- IRSA cloud access: <https://irsa.ipac.caltech.edu/cloud_access/#spherex>
- IRSA SPHEREx tutorials: <https://caltech-ipac.github.io/irsa-tutorials/spherex>
- SPHEREx project site: <https://spherex.caltech.edu>
