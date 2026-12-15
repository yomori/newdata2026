# SPT-3G EDF-S: data products

Reference page for the public SPT-3G observations of Euclid Deep Field South. Facts come from the release paper ([Archipley et al. 2026, arXiv v3](https://arxiv.org/abs/2506.00298), which includes the corrigendum), the [LAMBDA product notes](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_info.html) and the files themselves (checked 2026-12-14). "Checked" marks a statement we verified in the files. For a short first look at the map and both catalogues, see [notebook 00](00_download_and_data_products.ipynb).

## Overview

The South Pole Telescope (SPT) is a 10 m telescope at the South Pole. Its SPT-3G camera observed a 57 deg² field around Euclid Deep Field South (EDF-S) at 95, 150 and 220 GHz between October and December 2024. The release contains temperature maps, the files needed to analyse them (masks, beams, filter and noise descriptions, filtered maps) and two catalogues: compact emitting sources and galaxy-cluster candidates. Everything is public and can be downloaded without an account.

| Fact | Value | Source |
|---|---|---|
| Paper | Archipley et al., A&A 706, A17 (2026); corrigendum A&A 713, C1 (2026) | [doi:10.1051/0004-6361/202555798](https://doi.org/10.1051/0004-6361/202555798) |
| File dates | February 2026 (all files); 9–12 November 2026 (CLEAN beam maps replaced) | LAMBDA notes; server dates |
| Observations | 6 Oct – 3 Dec 2024; 197 observations; about 20 days on the field | paper Sect. 2.2 |
| Field | SPT name `ra4h04dec-48`; centre RA 61.25°, Dec −48.75°; 11.5° × 6° | paper Table 1 |
| Area | 57 deg² effective (69 deg² observed); EDF-S mask 30 deg² inside it | paper Sects. 2.2, 5.1 |
| Bands | 95, 150, 220 GHz (3.3, 2.0, 1.4 mm) | paper Table 2 |
| Map noise | 4.3, 3.8, 13.2 µK-arcmin | paper Table 2 |
| 5σ point-source limit | 1.7, 2.0, 6.5 mJy | paper Table 2 |
| Beams | Gaussian, FWHM 1.8, 1.2, 1.0 arcmin | paper Sect. 5.2; checked |
| Pixels | 0.25 arcmin; full maps 4320 × 2880 (18° × 12°) | headers; checked |
| Catalogues | 601 sources (334 in EDF-S); 217 cluster candidates (121 in EDF-S) | paper; checked |
| Formats | FITS images and binary tables (36 gzipped), one text file | checked |
| Volume | 38 files, 1206 MB compressed | server sizes |
| Access | public, no account | LAMBDA |

**Not included:** polarization maps, CMB lensing maps (paper Sects. 2.1, 5), single-observation maps or data splits, weight maps, raw time-ordered data, the measured SPT-3G beam (paper Sect. 3.6), simulations, de-boosted fluxes and a source-type column. The maps are not intended for CMB power-spectrum or lensing work (paper Sect. 3.7).

## Product inventory

| Product | What it is | Format | Typical size | Where to get it | Example fetched by `python download_data.py --examples` |
|---|---|---|---|---|---|
| [Temperature maps](#temperature-maps) | coadded maps, 3 bands × 2 projections | gzip FITS image, µK | 35–37 MB | LAMBDA | `coadd_map_ZEA_150GHz.fits.gz` (whole) |
| [Bright-source thumbnails](#bright-source-thumbnails) | cut-outs of 20 interpolated sources | gzip FITS, 60 image HDUs | 6.7 MB | LAMBDA | whole file |
| [Apodization masks](#apodization-masks) | smooth edge taper, 3 bands × 2 projections | gzip FITS image | 7.6 MB (SFL), 24 MB (ZEA) | LAMBDA | `apod_mask_SFL_150GHz.fits.gz` (whole) |
| [Pixel masks](#pixel-masks) | catalogue search areas and EDF-S region | gzip FITS image | 0.12–0.13 MB | LAMBDA | all three (whole) |
| [Beams](#beams) | Gaussian beam transfer functions Bℓ | text, 4 columns | 2.5 MB | LAMBDA | whole file |
| [Filter transfer function](#filter-transfer-function) | 2-D Fourier response of the data filtering (SFL) | gzip FITS image | 30 MB | LAMBDA | rows 0–59 (streamed) |
| [Noise spectra](#noise-spectra) | 2-D noise amplitude spectral densities (SFL) | gzip FITS image | 92 MB | LAMBDA | 150 GHz, rows 0–59 (streamed) |
| [CLEAN beam maps](#clean-beam-maps) | point-source-filtered maps in mJy (ZEA) | gzip FITS image | 92 MB | LAMBDA | 150 GHz, rows 720–959, columns 1000–3349 (streamed) |
| [Cluster S/N maps](#cluster-sn-maps) | matched-filter S/N, 12 filter sizes (SFL) | gzip FITS image | 25 MB | LAMBDA | 0.25 arcmin, rows 776–1015, columns 1000–3349 (streamed) |
| [Emissive source catalogue](#emissive-source-catalogue) | 601 compact sources | FITS table | 115 kB | LAMBDA | whole file |
| [Cluster catalogue](#cluster-catalogue) | 217 tSZ cluster candidates | FITS table | 60 kB | LAMBDA | whole file |

`--examples` also saves the headers of all 37 FITS files (first 64 kB of each) in `data/headers/`. Streamed strips are saved in `data/strips/` with a corrected WCS. Total: about 93 MB transferred, 68 MB kept.

**All 38 files** (sizes in bytes from the LAMBDA server, 2026-12-14; the SPT mirror gave the same sizes):

| File | Bytes | File | Bytes |
|---|---|---|---|
| `coadd_map_SFL_95GHz.fits.gz` | 35 495 219 | `noise_ASD_SFL_95GHz.fits.gz` | 92 109 513 |
| `coadd_map_SFL_150GHz.fits.gz` | 35 616 936 | `noise_ASD_SFL_150GHz.fits.gz` | 92 083 278 |
| `coadd_map_SFL_220GHz.fits.gz` | 35 753 149 | `noise_ASD_SFL_220GHz.fits.gz` | 92 019 984 |
| `coadd_map_ZEA_95GHz.fits.gz` | 36 790 327 | `transfer_function_SFL.fits.gz` | 30 283 321 |
| `coadd_map_ZEA_150GHz.fits.gz` | 37 177 562 | `clean_beam_map_ZEA_mJy_95GHz.fits.gz` | 91 889 896 |
| `coadd_map_ZEA_220GHz.fits.gz` | 37 376 348 | `clean_beam_map_ZEA_mJy_150GHz.fits.gz` | 91 981 797 |
| `bright_source_thumbnail_maps.fits.gz` | 6 675 347 | `clean_beam_map_ZEA_mJy_220GHz.fits.gz` | 91 950 181 |
| `apod_mask_SFL_95GHz.fits.gz` | 7 599 504 | `cluster_snmap_SFL_thetacore_0p25.fits.gz` | 25 452 718 |
| `apod_mask_SFL_150GHz.fits.gz` | 7 650 767 | `cluster_snmap_SFL_thetacore_0p5.fits.gz` | 25 384 506 |
| `apod_mask_SFL_220GHz.fits.gz` | 7 683 535 | `cluster_snmap_SFL_thetacore_0p75.fits.gz` | 25 319 178 |
| `apod_mask_ZEA_95GHz.fits.gz` | 23 358 414 | `cluster_snmap_SFL_thetacore_1p0.fits.gz` | 25 259 846 |
| `apod_mask_ZEA_150GHz.fits.gz` | 23 969 704 | `cluster_snmap_SFL_thetacore_1p25.fits.gz` | 25 208 506 |
| `apod_mask_ZEA_220GHz.fits.gz` | 24 099 696 | `cluster_snmap_SFL_thetacore_1p5.fits.gz` | 25 154 843 |
| `pixel_mask_cluster_catalog_SFL.fits.gz` | 133 866 | `cluster_snmap_SFL_thetacore_1p75.fits.gz` | 25 101 586 |
| `pixel_mask_emissive_source_catalog_ZEA.fits.gz` | 130 557 | `cluster_snmap_SFL_thetacore_2p0.fits.gz` | 25 050 327 |
| `pixel_mask_edfs_ZEA.fits.gz` | 120 854 | `cluster_snmap_SFL_thetacore_2p25.fits.gz` | 24 997 115 |
| `beams_B_ell_95_150_220GHz.txt` | 2 500 219 | `cluster_snmap_SFL_thetacore_2p5.fits.gz` | 24 955 128 |
| `spt3g_edfs_emissive_source_catalog_A25.fits` | 115 200 | `cluster_snmap_SFL_thetacore_2p75.fits.gz` | 24 913 989 |
| `spt3g_edfs_cluster_catalog_A25.fits` | 60 480 | `cluster_snmap_SFL_thetacore_3p0.fits.gz` | 24 872 345 |

**File naming.** Parts are joined by underscores: product (`coadd_map`, `apod_mask`, `pixel_mask`, `noise_ASD`, `clean_beam_map`, `cluster_snmap`), projection (`ZEA` or `SFL`), unit where needed (`mJy`), band (`95GHz`, `150GHz`, `220GHz`) or filter size (`thetacore_1p25` = 1.25 arcmin; `p` is the decimal point). `A25` in the catalogue names refers to Archipley et al. 2025 (first arXiv version). `.fits.gz` files are gzip-compressed FITS; Astropy reads them directly.

## Products

### Temperature maps

* **What:** coadded (weighted-average) maps of all 197 observations in µK of CMB temperature, at 95, 150, 220 GHz, in ZEA and SFL projections (paper Sect. 5).
* **How made:** time-ordered data filtered along the scan direction (high-pass ℓ = 500, low-pass ℓ = 20 000, 9th-order Legendre polynomial, common-mode filter; Sect. 3.1); detector time constants and a −4.6 ms timing offset removed (Sect. 3.3); calibrated on RCW 38 (Sect. 3.4); 20 bright sources interpolated over before map making (Sect. 3.5; the number 20 is from the thumbnail file); measured beam deconvolved and replaced by a Gaussian (Sect. 3.6). Fainter sources and clusters remain in the maps.
* **Naming:** `coadd_map_<ZEA|SFL>_<95|150|220>GHz.fits.gz`.

| HDU | Content |
|---|---|
| 0 | image 2880 × 4320, `>f8` (99.5 MB in memory), `BUNIT = 'uK'`, `BTYPE = 'CMB temperature'` |

Key header values: `OBJECT = 'ra4h04dec-48'`, `DATE-OBS = '2024-10-06'`, `DATE-END = '2024-12-03'`, `EXPTIME = 1728000.0` (s), `COMMENT Observing band: 95.7 / 148.9 / 220.2 GHz`. See [Header keywords](#header-keywords).

```python
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
import helpers
T, hdr = fits.getdata(helpers.fetch("T150"), header=True)   # µK
row, col = WCS(hdr).world_to_array_index_values(62.81, -48.32)
print(T[row, col])
```

Caveats: ZEA and SFL grids have the same shape but different pixel positions (up to about 40 rows apart near the corners; checked). Scales above about 20 arcmin along RA are removed. The maps are not multiplied by the released apodization masks (see [Known issues](#known-issues)). Discs where bright sources were interpolated are visible.

### Bright-source thumbnails

* **What:** 30 × 30 arcmin cut-outs, in all three bands, of the sources interpolated over in the maps, with the same filtering (paper Sect. 3.5).
* **How made:** same filtering as the field maps; the paper describes 14 sources brighter than about 30 mJy at 95 GHz.
* **Naming:** one file, `bright_source_thumbnail_maps.fits.gz`; extension names `<IAU name>-<band>GHz`, e.g. `SPT-S J035728-4625.7-150GHz`.

| HDU | Content |
|---|---|
| 0 | empty; `BUNIT = 'uK'`, comment "Observing bands: 95.7 GHz, 148.9 GHz, 220.2 GHz" |
| 1–60 | 120 × 120 `>f8` images, 0.25 arcmin pixels, ZEA projection centred on the source (`CRVAL1/2` = thumbnail centre) |

```python
with fits.open(helpers.fetch("thumbs")) as hdus:
    stamp = hdus["SPT-S J035728-4625.7-150GHz"].data     # µK
```

Caveats (checked): 60 extensions = 20 sources × 3 bands, although the primary header says 42 frames. 14 match the catalogue column `thumb`; the other 6 (`J033535-4837.3`, `J035128-5142.9`, `J041137-5149.4`, `J043221-5109.4`, `J043313-4502.8`, `J043900-4522.3`) lie where the source pixel mask is 0 and have no catalogue entry. Thumbnail names can differ from `iau_name` in the last digit (paper Table 15 note).

### Apodization masks

* **What:** maps that fall smoothly from 1 inside the field to 0 at the edge, for Fourier analysis (paper Sect. 5.1).
* **How made:** from pixel weights; the roll-off starts where the weight is below 0.5 of the median (left and right edges) or 0.1 of the median (top and bottom, to include all of EDF-S). The top ~0.6° therefore has ~20% higher noise (paper Table 2 note).
* **Naming:** `apod_mask_<ZEA|SFL>_<band>GHz.fits.gz`.

| File type | HDU 0 | HDU 1 |
|---|---|---|
| ZEA | image 2880 × 4320 `>f8`, `BUNIT = ''`, `BTYPE = 'Apodization mask'` | none |
| SFL | empty (`BTYPE = 'Apodization mask'`) | tile-compressed image: `ZCMPTYPE = 'GZIP_1'`, `ZQUANTIZ = 'NO_DITHER'`, `NOISEBIT = 16`, one tile per row |

Checked (150 GHz SFL): sum of values × pixel area 72.3 deg²; area with value > 0.999 = 57.3 deg² (the effective area); area > 0 ≈ 101 deg².

```python
apod = fits.getdata(helpers.fetch("apod150_SFL"))   # astropy decompresses HDU 1
apod = np.clip(apod, 0, 1)
```

Caveats: the SFL masks are quantized, so some values are slightly below 0 or above 1 (150 GHz: by less than 10⁻⁶; checked). Use the mask of your band and projection. The coadd maps are not multiplied by these masks (see [Known issues](#known-issues)).

### Pixel masks

* **What:** where each catalogue was searched, and the EDF-S region (paper Sect. 5.1).
* **How made:** 1 where the apodization mask exceeds 0.999, with holes at bright sources; detections in 0-regions were discarded. The cluster mask also masks a region around each interpolated source and 10 extra regions with poor source subtraction (paper Sect. 4.4). The EDF-S mask was made from a mask provided by the Euclid collaboration and sets `edfs_flag`.

| File | Projection | Values (checked) | Area > 0 (checked) | Holes (checked; equivalent radius) |
|---|---|---|---|---|
| `pixel_mask_emissive_source_catalog_ZEA` | ZEA | 0, 1 | 56.73 deg² | 14: seven of 3′, seven of 5′ |
| `pixel_mask_cluster_catalog_SFL` | SFL | 0, 0.996777, 1 | 54.58 deg² | 20: eighteen of 8′, two of ~11′ |
| `pixel_mask_edfs_ZEA` | ZEA | 0, 1 | 29.96 deg² | none |

All three: one image HDU 2880 × 4320 `>f8`, `BUNIT = ''`.

```python
m = fits.getdata(helpers.fetch("cluster_mask"))
good = m > 0          # not m == 1
```

Caveats: the cluster mask alternates between 1 and 0.996777 in horizontal bands of irregular height; this is not documented. The paper quotes a 4 arcmin masking radius for the cluster search, smaller than the holes in the file. The LAMBDA download page labels the source pixel mask "99.4 MB"; the file is 0.13 MB. The EDF-S mask covers 30 deg², while Euclid quotes 28.1 deg² for EDF-S in Q1 (paper footnote 3); it reproduces the SPT `edfs_flag` but is not the Euclid Q1 footprint, so check Q1 coverage separately for an optical study.

### Beams

* **What:** beam transfer functions Bℓ of circular Gaussians with FWHM 1.8, 1.2, 1.0 arcmin, the beams of the released maps (paper Sects. 3.6, 5.2).
* **How made:** with healpy; set to 0 where Bℓ < 0.005.
* **Naming:** `beams_B_ell_95_150_220GHz.txt`.

| Lines | Content |
|---|---|
| 1–3 | `# Associated with ...`, `# fwhms 1.8', 1.2', 1.0'`, `ell, 95GHz, 150GHz, 220GHz` |
| 4–25 004 | ℓ = 0 … 25 000; Bℓ at 95, 150, 220 GHz (tab-separated) |

```python
ell, b95, b150, b220 = np.loadtxt(helpers.fetch("beams"), skiprows=3, unpack=True)
```

Checked: each column equals exp(−ℓ(ℓ+1)σ²/2) with σ = FWHM/√(8 ln 2) to 10⁻¹⁶. Last non-zero ℓ: 14 639 (95 GHz), 21 959 (150 GHz); the 220 GHz column stays above 0.005 (0.0085 at ℓ = 25 000). Caveats: not the true SPT-3G beam; Bℓ is an amplitude (power scales as Bℓ²); the filter transfer function is a separate factor.

### Filter transfer function

* **What:** the fraction of each 2-D Fourier mode of an SFL map that survives the data filtering (paper Sect. 5.4). No beam.
* **How made:** analytic model of paper Eqs. (1)–(2): H = H_LP(ℓx) H_HP(ℓx) H_CM(ℓ), with H_LP = exp[−(ℓx/20 000)⁶], H_HP = exp[−(500/ℓx)⁶], H_CM = exp[−(ℓ−745)²/(2·240²)] for ℓ ≤ 745 and 1 above.
* **Naming:** `transfer_function_SFL.fits.gz`.

| HDU | Content |
|---|---|
| 0 | image 2880 × 4320 `>f8`, no WCS, `BUNIT = ''`, `BTYPE = 'Transfer function'` |

Layout (found by inspection; checked): NumPy FFT order, element [0, 0] is ℓ = 0; columns are ℓx = 20 k (along RA), rows ℓy = 30 k, with negative frequencies in the second half of each axis (`np.fft.fftfreq`). The values match Eqs. (1)–(2) to within 0.016 everywhere (checked).

```python
tf = fits.getdata(helpers.fetch_strip("tf_strip"))           # rows 0-59 only
lx = 2 * np.pi * np.fft.fftfreq(4320, np.deg2rad(0.25 / 60))
```

Caveats: valid only for SFL maps (rows at constant declination); the source pipeline used a 1-D version for ZEA maps. Use `np.fft.fftshift` before plotting.

### Noise spectra

* **What:** 2-D noise amplitude spectral densities (ASDs) of instrumental plus atmospheric noise, used for the cluster matched filter only (paper Sects. 4.2, 5.3).
* **How made:** 25 "signal-free" coadds, each with a random half of the observations multiplied by −1; average of their Fourier transforms.
* **Naming:** `noise_ASD_SFL_<band>GHz.fits.gz`.

| HDU | Content |
|---|---|
| 0 | image 2880 × 4320 `>f8`, no WCS, `BUNIT = 'uK'`, `BTYPE = 'CMB temperature'`, band comment 95.7 / 148.9 / 220.2 GHz |

Layout: same as the transfer function. Value 10³⁰ marks excluded modes (|ℓx| < 560 in the first row at 150 GHz; checked).

```python
asd = fits.getdata(helpers.fetch_strip("asd150_strip"))
asd = np.where(asd >= 1e29, np.nan, asd)
```

Caveats: the absolute normalisation is not documented. At 150 GHz the median for 5500 < |ℓ| < 6500 is about 9.4 × 10⁻⁴ (checked); read as µK·radian this is about 3.2 µK-arcmin, below the paper's 3.8 µK-arcmin. `BTYPE` wrongly says "CMB temperature".

### CLEAN beam maps

* **What:** point-source-filtered maps in mJy from which the source catalogue was read (paper Sects. 4.1, 4.3, Fig. 3).
* **How made:** single-band matched filter for a point source (beam × 1-D transfer function, white noise plus astrophysical noise model) in ZEA/CAR; then CLEAN (Högbom 1974) with loop gain 0.1 down to 5σ (noise in 0.5°-tall strips); clean beams without filter rings restored at the source positions.
* **Naming:** `clean_beam_map_ZEA_mJy_<band>GHz.fits.gz`.

| HDU | Content |
|---|---|
| 0 | image 2880 × 4320 `>f8`, ZEA, `BUNIT = 'mJy'`, `BTYPE = 'Flux density (filtered, CLEANed map)'`, band comment 94.2 / 147.8 / 220.7 GHz, `UNITS = 'FluxDensity'` |

Checked (150 GHz, full map): the value at each catalogue position equals `s150` (median ratio 1.0002 for sources without a thumbnail); robust noise inside the source mask 0.40 mJy, i.e. 5σ = 2.0 mJy.

```python
cb, h = fits.getdata(helpers.fetch_strip("cleanbeam150_strip"), header=True)
r, c = WCS(h).world_to_array_index_values(ra, dec)
flux_mjy = cb[r, c]
```

Caveats: **replaced on 9 November 2026 to fix a scale factor** (LAMBDA file date 2026-11-12); older copies are wrong. Only point sources keep the right flux; clusters appear as weak dips. The 20 interpolated sources are absent.

### Cluster S/N maps

* **What:** signal-to-noise maps of the multi-frequency cluster matched filter, one per core radius θc = 0.25, 0.5, …, 3.0 arcmin (paper Sects. 4.2, 4.4).
* **How made:** sources detected above 5σ at 95 GHz subtracted from all three maps; regions around bright sources masked; filter = tSZ spectrum × projected β-model (1 + θ²/θc²)⁻¹ (β = 1) × beam × transfer function, with the noise ASDs plus an astrophysical noise model; divided by the noise measured in 1.5°-tall declination strips. ξ = maximum S/N over the 12 maps.
* **Naming:** `cluster_snmap_SFL_thetacore_<θc>.fits.gz`, with `0p25` = 0.25 arcmin.

| HDU | Content |
|---|---|
| 0 | image 2880 × 4320 `>f8`, SFL, `BUNIT = 'xi'`, `BTYPE = 'Cluster significance (filtered map)'` |

Checked: for clusters whose `theta_core` equals the map's θc, the map value at the catalogue position equals `xi` to within about 0.1 (0.5 and 0.25 arcmin maps).

```python
sn, h = fits.getdata(helpers.fetch("sn05"), header=True)
r, c = WCS(h).world_to_array_index_values(ra, dec)
```

Caveats: SFL grid. Clusters are positive peaks. No cluster in the catalogue has θc = 2.5 or 2.75 arcmin (checked).

### Emissive source catalogue

* **What:** 601 compact sources detected above 5σ in at least one band (paper Sects. 4.3, 6).
* **How made:** peaks in the CLEAN beam maps grouped with photutils; band lists merged within 43.2″; forced photometry in bands without a detection; fluxes from peak temperature × filter solid angle × dB/dT (paper Eq. 10–11; 0.07513, 0.05856, 0.05068 mJy/µK). **Not de-boosted:** 5–5.5σ detections are 11 ± 3 %, 15 ± 9 %, 23 ± 10 % too bright at 95, 150, 220 GHz.
* **Naming:** `spt3g_edfs_emissive_source_catalog_A25.fits`.

HDU 0 empty; HDU 1 binary table, 601 rows × 18 columns, `BUNIT = 'mJy'`, comment "Observing bands: 94.2 GHz, 147.8 GHz, 220.7 GHz". Rows are sorted by `sn150`, highest first (checked).

| Column | Type | Unit | Description (file `TDESC`, paper Table 15) | Notes (checked) |
|---|---|---|---|---|
| `iau_name` | 20A | | IAU name `SPT-S Jhhmmss-ddmm.m` | `SPT-S J042452-4901.5` appears twice (two different sources) |
| `ra`, `dec` | D | deg | J2000 position in the band with the highest S/N | |
| `sn95`, `sn150`, `sn220` | D | | S/N; values < 5 from forced photometry | 328, 335, 287 sources ≥ 5 |
| `s95`, `s150`, `s220` | D | mJy | flux density at 94.2, 147.8, 220.7 GHz | 37 negative `s95`, 43 negative `s220` |
| `alpha95`, `erroralpha95` | D | | spectral index 95→150 GHz and error | NaN in 37 rows |
| `alpha220`, `erroralpha220` | D | | spectral index 150→220 GHz and error; > 1.5 = dust-dominated | NaN in 43 rows |
| `thumb` | 25A | | `'Coadd<name>'` if a thumbnail exists | 14 rows; `'0.0'` otherwise |
| `extended` | D | | 1 = resolved in the SPT maps | 38 (stored as float) |
| `edfs_flag` | K | | 1 = inside the EDF-S mask | 334 |
| `dsfg_flag` | K | | 1 = high-redshift dusty star-forming galaxy candidate | 210 |
| `counterparts` | 5A | | comma-separated codes | see below |

| `counterparts` code | Meaning | Rows (checked) |
|---|---|---|
| `1` | radio: ASKAP RACS-low, -mid or -high, within 30″ | 343 |
| `2` | infrared: WISE 22 µm brighter than 5 mJy, within 30″ | 44 |
| `3` | millimetre: SPT-SZ, within 43.2″ | 104 |
| empty | no counterpart | 244 |

```python
from astropy.table import Table
src = Table.read(helpers.fetch("sources"))
dusty = src["alpha220"] > 1.5
radio = ["1" in c.split(",") for c in src["counterparts"]]
```

Caveats: the paper's `index` column is not in the file. Spectral indices use the fiducial frequencies (checked to 0.01). The detection census matches paper Table 3 (checked).

### Cluster catalogue

* **What:** 217 tSZ cluster candidates with ξ > 4 (paper Sects. 4.4, 7).
* **How made:** peaks in the S/N maps; redshifts and richness from MCMF on DECaLS DR10 (DES + WISE) data, confirmed if f_cont < 0.2; 9 spectroscopic redshifts; masses from the ξ–mass relation of Benson et al. (2013) with Bleem et al. (2024) parameters and a field noise factor γ = 4.05; fiducial cosmology σ₈ = 0.80, Ωb = 0.046, Ωm = 0.30, h = 0.70, ns = 0.97, Σmν = 0.06 eV. Purity 87 % at ξ > 4, 99 % at ξ > 5, 97 % for confirmed clusters.
* **Naming:** `spt3g_edfs_cluster_catalog_A25.fits`.

HDU 0 empty; HDU 1 binary table, 217 rows × 26 columns, `BUNIT = 'Msun1e14_per_h70'`, comments "h70 = H0 / (70 km/s/Mpc)" and "Observing bands: 95.7 GHz, 148.9 GHz, 220.2 GHz". Rows are sorted by RA (checked).

| Column | Type | Unit | Description | Notes (checked) |
|---|---|---|---|---|
| `iau_name` | 17A | | `SPT-CL Jhhmm-ddmm` | unique |
| `ra`, `dec` | D | deg | J2000 position of the tSZ detection | |
| `xi` | D | | detection significance | 4.01–45.2; 111 above 5 |
| `theta_core` | D | arcmin (paper; no `TUNIT`) | β-model core radius of the best filter | 0.25 most common (73) |
| `redshift`, `redshift_unc` | D | | redshift of the optical/IR counterpart | −1 for 29 unconfirmed; values ≥ 1.6 (7 rows) are lower limits |
| `specz` | D | | 1 = spectroscopic redshift | 9 rows = 1, others −1 |
| `m500`, `m500_uerr`, `m500_lerr` | D | 10¹⁴ M☉/h70 | M500c and ±1σ errors | −1 for unconfirmed; median 1.91, range 1.03–7.68 |
| `lambda`, `lambda_unc` | D | | richness of the counterpart | −1 for unconfirmed |
| `fcont` | D | | contamination fraction for richness > `lambda` | < 0.2 for all 188 confirmed |
| `edfs_flag` | D | | 1 = inside EDF-S | 121 (stored as float) |
| `los` | K | | 1 = second structure on the line of sight with f_cont < 0.2 | 83 rows = 1, others −1 |
| `redshift2`, `redshift2_unc`, `lambda2`, `lambda2_unc` | D | | second structure | −1 when `los` = −1 |
| `fcont2` | D | | contamination of the second structure | filled in every row (0–1.5) |
| `unconfirmed_redshift`, `_unc` | D | | strongest concentration for unconfirmed candidates | −1 for confirmed; `unconfirmed_redshift` = −99.9 in `SPT-CL J0418-4731` |
| `unconfirmed_lambda`, `_unc` | D | | its richness | −99.9 and NaN in `SPT-CL J0418-4731` |
| `unconfirmed_fcont` | D | | its contamination | −1 for confirmed |

```python
cl = Table.read(helpers.fetch("clusters"))
ok = (cl["redshift"] > 0) & (cl["m500"] > 0)
mass_msun = cl["m500"][ok] * 1e14 / (H0 / 70)
```

Caveats: positions are tSZ positions, not galaxy positions. About 30 candidates are expected to be false (87 % purity). Masses depend on the assumed cosmology and scaling relation. The candidates were selected on these same SPT-3G maps, so a stack or average of the maps at their positions is biased by noise (selection favours negative noise fluctuations).

### Header keywords

| Keyword | Meaning |
|---|---|
| `BITPIX`, `NAXIS`, `NAXIS1`, `NAXIS2` | data type (−64 = 64-bit float) and size; `NAXIS1` = columns |
| `CTYPE1/2` | `RA---ZEA`/`DEC--ZEA` or `RA---SFL`/`DEC--SFL` |
| `CRVAL1/2`, `CRPIX1/2` | reference sky position and pixel (1-based). ZEA: (61.25, −48.75) at (2160.5, 1440.5). SFL: (61.25, 0) at (2160.5, 13140.5) |
| `CDELT1/2`, `CUNIT1/2` | ∓0.0041667° per pixel (0.25 arcmin) |
| `RADESYS`, `EQUINOX` | `FK5`, 2000 |
| `BUNIT`, `BTYPE` | unit and quantity of the data |
| `OBJECT`, `TELESCOP`, `INSTRUME` | `ra4h04dec-48`, `South Pole Telescope`, `SPT-3G` |
| `DATE-OBS`, `DATE-END`, `EXPTIME` | first and last observing day; time on field in s |
| `COMMENT Observing band` | effective frequency of the band for this product |
| `TTYPEn`, `TFORMn`, `TUNITn`, `TDESCn` | table column name, type, unit, description |
| `ZIMAGE`, `ZCMPTYPE`, `ZQUANTIZ`, `ZNAME1`/`ZVAL1` | tile compression (SFL apodization masks only) |
| `UNITS`, `MAPTYPE`, `PROJ`, `ALPHA0`, `DELTA0`, `X0`, `Y0`, `POLAR`, `WEIGHTED`, `ISWEIGHT`, `POLTYPE`, `OVERFLOW`, `FLATPOL`, `COORDREF` | written by the SPT-3G software; undocumented. `UNITS = 'Tcmb'` appears even in masks and S/N maps; use `BUNIT` |

## Access routes

| Route | Address | Account | Notes |
|---|---|---|---|
| LAMBDA files | `https://lambda.gsfc.nasa.gov/data/suborbital/SPT/spt_3g_euclid/<file>` | none | used by `helpers.py`; supports HTTP Range requests (checked) |
| LAMBDA pages | [downloads](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_get.html), [product notes](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_info.html) | none | bulk [wget](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_wget.sh) and [curl](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_curl.sh) scripts |
| LAMBDA header viewer | `https://lambda.gsfc.nasa.gov/cgi-bin/fitsheader.cgi?fitsfile=/data/suborbital/SPT/spt_3g_euclid/<file>` | none | primary header in the browser (checked) |
| SPT release page | `https://pole.uchicago.edu/public/data/edfs25/<file>` | none | same sizes; some requests timed out on 2026-12-14 |
| CDS | catalogues, according to the paper's data-availability statement | none | not verified: the CDS site was unavailable on 2026-12-14 |
| NERSC, TAP, S3, cutout services | none known for this release | | use `download_data.py` |

`download_data.py` options: `--list` (sizes only), `--only NN ...` (files of some notebooks), `--examples` (one example of every product above, about 93 MB), `--outdir PATH`, `--force`. All notebooks together need about 317 MB. Notebook 11 also downloads a file that is not part of this release: the Planck 2018 best-fit CMB spectra (`COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt`, D_ℓ in µK², ℓ = 2–2508) from [IRSA](https://irsa.ipac.caltech.edu/data/Planck/release_3/ancillary-data/cosmoparams/).

## Units and conventions

| Quantity | Convention |
|---|---|
| Map values | µK of CMB temperature: the change of a 2.7255 K blackbody that gives the measured brightness |
| Flux density | mJy (1 mJy = 10⁻²⁹ W m⁻² Hz⁻¹); AB magnitude m = −2.5 log₁₀(S / 3631 Jy) |
| µK → mJy for a point source | S = ΔTpeak Ω dB/dT; paper factors 0.07513, 0.05856, 0.05068 mJy/µK apply to peaks in the matched-filtered maps |
| Band frequencies | 95.7, 148.9, 220.2 GHz (tSZ, temperature maps); 94.2, 147.8, 220.7 GHz (flat-spectrum sources, fluxes) |
| Coordinates | FK5 J2000 degrees; SPT position accuracy: rms 3.8″ (RA), 1.8″ (Dec) (paper Sect. 3.4) |
| Projections | ZEA (zenithal equal area, centred on the field) and SFL (Sanson–Flamsteed, rows at constant Dec); both equal-area ([Calabretta & Greisen 2002](https://doi.org/10.1051/0004-6361:20021327)) |
| Pixel indices | NumPy `[row, column]`; use `WCS.world_to_array_index_values(ra, dec)` |
| Multipole | ℓ ≈ π/θ (paper convention; ℓ = 500 ↔ 21.6′) |
| Fourier grid of full SFL products | Δℓx = 20, Δℓy = 30, NumPy FFT order |
| Masses | M500c in 10¹⁴ M☉/h70, h70 = H₀/(70 km s⁻¹ Mpc⁻¹) |
| Time | only `DATE-OBS`/`DATE-END` (dates) and `EXPTIME` (1.728 × 10⁶ s) |
| tSZ spectrum | ΔT/T_CMB = f(x) y, f(x) = x coth(x/2) − 4, x = hν/kT_CMB (non-relativistic); near zero at 220 GHz |

## Known issues

* **Maps vs apodization masks.** The paper says the maps are saved with an apodized edge. In the files, the coadd maps keep full amplitude where the released apodization mask is near 0 along the left and right edges, and stop where it is about 0.5 at the top and bottom (checked, 150 GHz). Multiply by the mask yourself.
* **Thumbnails:** 20 sources in the file, header says 42 frames (14 sources); 6 are not in the catalogue.
* **Source catalogue:** duplicate name `SPT-S J042452-4901.5`; no `index` column; `alpha220 > 1.5` gives 302 dust-dominated sources, paper Table 3 says 277 (not resolved); 244 rows without counterparts, paper text says 243.
* **Cluster catalogue:** redshifts ≥ 1.6 are lower limits but stored as numbers; sentinels −1, −99.9 and NaN; `specz` uses 1/−1.
* **Cluster pixel mask:** values 0.996777 and 1 in bands; holes larger than the paper's 4 arcmin radius.
* **CLEAN beam maps:** files before 9 November 2026 have a wrong scale factor.
* **Noise ASDs:** normalisation undocumented; `BTYPE` misleading.
* **Headers:** `UNITS = 'Tcmb'` in masks and S/N maps.
* **Paper text:** the conclusions quote 4.6 µK-arcmin at 95 GHz (4.3 elsewhere) and 59 clusters at z > 1 in Sect. 7.2 (49 elsewhere; the file has 49). The arXiv abstract page still shows the pre-corrigendum median mass 2.12; v3 and the file give 1.91 × 10¹⁴ M☉/h70.
* **LAMBDA page:** some section numbers differ from arXiv v3 (e.g. thumbnails 3.4 vs 3.5, beams 5.1.2 vs 5.2); the source pixel mask size is mislabelled (99.4 MB vs 0.13 MB).
* **February 2026 update:** source-catalogue columns renamed from `90` to `95` (e.g. `sn90` → `sn95`); 14 missing spectral indices filled in. Code written for the first release may use old names.

## How to cite and acknowledge

* Cite: Archipley, M., Hryciuk, A., Bleem, L. E., et al. 2026, A&A 706, A17, "Millimeter-wave observations of Euclid Deep Field South using the South Pole Telescope: A data release of temperature maps and catalogs", [doi:10.1051/0004-6361/202555798](https://doi.org/10.1051/0004-6361/202555798), [arXiv:2506.00298](https://arxiv.org/abs/2506.00298); corrigendum A&A 713, C1 (2026), [doi:10.1051/0004-6361/202662263e](https://doi.org/10.1051/0004-6361/202662263e).
* arXiv versions: v1 30 May 2025, v2 6 February 2026, v3 18 September 2026 (includes the corrigendum).
* SPT acknowledgement (from the paper): "The South Pole Telescope program is supported by the National Science Foundation (NSF) through awards OPP-1852617 and OPP-2332483. Partial support is also provided by the Kavli Institute of Cosmological Physics at the University of Chicago."
* LAMBDA acknowledgement ([source](https://lambda.gsfc.nasa.gov/contact/)): "We acknowledge the use of the Legacy Archive for Microwave Background Data Analysis (LAMBDA), part of the High Energy Astrophysics Science Archive Center (HEASARC). HEASARC/LAMBDA is a service of the Astrophysics Science Division at the NASA Goddard Space Flight Center."
* Data questions: Melanie Archipley and Alec Hryciuk (contact details on the LAMBDA product page).

## Official documentation

* [Archipley et al., arXiv:2506.00298](https://arxiv.org/abs/2506.00298) (v3 includes the corrigendum) and the [journal version](https://doi.org/10.1051/0004-6361/202555798)
* [LAMBDA product notes](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_info.html) and [download page](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_get.html)
* [SPT release page](https://pole.uchicago.edu/public/data/edfs25/)
* [FITS WCS projections (Calabretta & Greisen 2002)](https://doi.org/10.1051/0004-6361:20021327)
