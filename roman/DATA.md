# Roman Space Telescope: data products

Reference page for the Roman notebooks in this folder. Notebook [00](00_download_and_data_products.ipynb) gives a short overview; this page lists every product in detail. `python download_data.py --examples` downloads one small example of each.
Facts were checked on 2026-12-14 against the official documentation (linked in each section) and against the files themselves (array shapes, units, columns and keywords below were read from the files).
Where something could not be verified, this page says so.

## Overview

NASA's Nancy Grace Roman Space Telescope has a 2.4 m mirror and two instruments: the Wide Field Instrument (WFI), an 18-detector near-infrared camera with 0.11″ pixels, and the Coronagraph, which blocks the light of bright stars.
The first real Roman data are **commissioning prompt products**: test observations taken between September and 1 December 2026, each processed on its own soon after it was observed.
They have been public in the MAST archive since 2026-12-08, without login. There is no numbered data release yet; the surveys start on 2027-01-01.
The notebooks also use **OpenUniverse2024**, a public simulation of Roman (and Rubin) survey images that comes with the true catalogues.

| Release fact | Value | Source |
|---|---|---|
| Release | Commissioning prompt products (no data release number) | [data access FAQ](https://roman-docs.stsci.edu/roman-news-hub/roman-data-access-faq) |
| Public since | 2026-12-08; no exclusive-access period | [Roman News Hub](https://roman-docs.stsci.edu/roman-news-hub), [data access statement](https://roman-docs.ipac.caltech.edu/data-handbook/coronagraph-instrument-data/roman-coronagraph-data-format-and-access) |
| Observations included | through 2026-12-01; STScI recommends 18 datasets (A–R, table below) | [commissioning datasets](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets) |
| Processing | romancal 1.2.0, CRDS context `roman_0104.pmap` | [Roman News Hub](https://roman-docs.stsci.edu/roman-news-hub) |
| Products | WFI imaging L1–L4, WFI spectroscopy L1–L2, Coronagraph L1–L3 | [data access FAQ](https://roman-docs.stsci.edu/roman-news-hub/roman-data-access-faq) |
| Imaging bands | F062, F087, F106, F129, F146, F158, F184, F213 (0.48–2.30 µm) | [NASA WFI technical page v1.4](https://science.nasa.gov/mission/roman-space-telescope/wfi-technical/) |
| Spectroscopy | grism 1.00–1.93 µm, prism 0.75–1.80 µm | same |
| Pixel scale | 0.11″ (detector images), 0.055″ (L3 skycell mosaics) | same; files |
| Area, depth | scattered test fields; no total area or depth is published | not stated in the documentation |
| Formats | ASDF (WFI images), Parquet (catalogues), FITS (Coronagraph), PNG (previews), JSON (associations) | files |
| Data volume | not published | not stated in the documentation |
| Access rights | public; MAST and the AWS S3 bucket `stpubdata` without account | files, [FAQ](https://roman-docs.stsci.edu/roman-news-hub/roman-data-access-faq) |
| Not yet available | data releases (no earlier than late 2027), extracted spectra (from January 2027), multi-band catalogues, catalogue database tables, microlensing products | FAQ; [WFI products in MAST](https://outerspace.stsci.edu/display/Roman/WFI+Science+Data+Products+in+MAST) |

### WFI filters

| Filter | Range (µm) | PSF FWHM (″) | 5σ depth, 1 h (AB) |
|---|---|---|---|
| F062 | 0.48–0.76 | 0.058 | 27.97 |
| F087 | 0.76–0.977 | 0.073 | 27.63 |
| F106 | 0.927–1.192 | 0.087 | 27.60 |
| F129 | 1.131–1.454 | 0.106 | 27.60 |
| F158 | 1.380–1.774 | 0.128 | 27.52 |
| F184 | 1.683–2.000 | 0.146 | 26.95 |
| F213 | 1.95–2.30 | 0.169 | 25.64 |
| F146 | 0.927–2.000 | 0.105 | 28.01 |

From the [NASA WFI technical page v1.4](https://science.nasa.gov/mission/roman-space-telescope/wfi-technical/) (PSF for detector 1; depths for point sources at twice the minimum zodiacal background). These are design values, not measured commissioning depths.

### Recommended commissioning datasets

| ID | Target | Program(s) | Dates (2026) | Filters / elements |
|---|---|---|---|---|
| A | HLTDS strategy test, Euclid Deep Field South | 1062 | Sep 29–Oct 11 | F062–F184, PRISM |
| B | Galactic Centre region | 1054 | Oct 7–20 | F062, F106–F213 |
| C | Orion Nebula and Trapezium | 1083 | Oct 8 | F062, F106, F146, F158, F213 |
| D | HLWAS tiling test (312.0, −19.8) | 1086 | Oct 9 | F106 |
| E | Kepler field tiling | 1087 | Oct 9–Nov 3 | F146 |
| F | First look: Gum 31, Abell 3128, NGC 1316 | 1059, 1060, 1061 | Oct 23–Nov 11 | all 8 filters, GRISM |
| G | RAPID processing test, COSMOS | 1049 | Oct 24–Nov 12 | F062, F158 |
| H | NGC 1433 and SN 2026ahvu | 1089 | Nov 5–17 | 7 filters, PRISM |
| I | NGC 300 | 1089 | Nov 5 | F062, F158, F184 |
| J | Galactic Bulge short-cadence time series | 1054 | Sep 15–30 | F087, F146, F213 |
| K | Ecliptic moving objects | 1083 | Sep 30–Oct 1 | F106, F146, F158 |
| L | M13 time series | 1055 | Oct 2–Nov 5 | all 8 filters |
| M | Crowded-field time series, LMC | 1018 | Nov 17–30 | F146 |
| N | Ice characterization (imaging + spectroscopy) | 1042, 1043 | Sep 20–Dec 1 | 8 filters, PRISM, GRISM |
| O | Deep imaging and spectroscopy | 1084, 1088 | Oct 1–Dec 1 | F087–F184, GRISM, PRISM |
| P | Standard stars | 1009, 1052, 1093 | Sep 28–Oct 31 | all 8 filters |
| Q | Photometric and astrometric performance, LMC bar | 1006 | Nov 9–10 | all 8 filters |
| R | Defocused imaging before final alignment | 1035 | Sep 14 | F158 |

Programs are shared between datasets: STScI provides a visit list (`visits_<ID>.csv`) per dataset on the [commissioning datasets page](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets). The notebooks use G (1049); `download_data.py --examples` also fetches files from F (programs 1060 and 1061) and O (1088).

### How the products relate

```
WFI imaging (romancal, STScI)
  L1 ramp _uncal ─► L2 calibrated image _cal ─► L4 detector catalogue _cat + segmentation map _segm
  (+ _gw, _face)        (+ _wcs, _preview, _thumb)
                              └─► L3 skycell mosaic _coadd (+ _asn) ─► L4 skycell catalogue + segmentation map
WFI spectroscopy:  L1 ─► L2 (grism / prism)        [L4 spectra from IPAC: not yet public]
Coronagraph:       L1 ─► L2a ─► L2b ─► L3          [FITS]
```

MAST groups WFI files into **datasets**: *Detector* (one detector in one exposure: L1, L2 and the L4 products made from that L2) and *Skycell* (one visit on one skycell: L3 and its L4 products). The dataset name is the file name without suffix and extension.

## Product inventory

Example files are those that `python download_data.py --examples` saves in `data/` (`<ds>` = `r0106001001001003001_0018_wfi02_f158`, `<sky>` = `r01049_p_v02002001002001_149p03x31y41_f158`).

| Product | What it is | Format | Typical size | Where to get it | Example file fetched by `--examples` |
|---|---|---|---|---|---|
| L1 ramp | all non-destructive reads of one detector in one exposure | ASDF | 400–550 MB | MAST signed link (not public S3) | `<ds>_uncal_header.asdf` (tree), `<ds>_uncal_first512rows.fits` |
| L1 guide window | small detector windows read every ~0.2 s to guide | ASDF | 3–7 MB | MAST signed link | `r0106001001001003001_9_wfi02_f158_gw.asdf` |
| L1 FACE | attitude estimates from the guide stars | ASDF | 0.1–0.4 MB | MAST signed link | `r0106001001001003001_9_f158_face.asdf` |
| L2 calibrated image | count-rate image of one detector, one exposure | ASDF | 210 MB | `stpubdata` `roman/public/<prog>/L2/` | `<ds>_cal.asdf` (whole file) |
| L2 companions | WCS-only file, preview and thumbnail PNGs | ASDF, PNG | 0.03–1 MB | `.../L2/` | `<ds>_wcs.asdf`, `<ds>_thumb.png` |
| L3 skycell mosaic | one visit, one filter, resampled onto a fixed sky tile | ASDF | 500 MB | `.../L3/` | `<sky>_coadd_cutout2400.fits`, `<sky>_coadd_header.asdf`, `<sky>_coadd_context.asdf` |
| L3 association | list of L2 inputs of a mosaic | JSON | 3 kB | `.../L3/` | `<sky>_asn.json` |
| L4 source catalogue | detected sources with positions, shapes, fluxes | Parquet | 0.5–5 MB | `.../L4/` | `<ds>_cat.parquet`, `<sky>_cat.parquet` |
| L4 segmentation map | which pixels belong to which source | ASDF | 70–100 MB | `.../L4/` | `<ds>_segm_labels.asdf` (label array only) |
| Spectroscopic L1/L2 | grism / prism ramps and images | ASDF | 210–410 MB | as imaging | `<grism>_cal_header.asdf`, grism and prism `_thumb.png` |
| Coronagraph L1–L3 | Coronagraph frames | FITS | 0.3–11 MB | MAST (`roman_cgi`) | `cgi_0116302001001001001_20261113t0100303_l2b.fits` |
| Calibration reference files | darks, flats, gains, … used by the pipeline | ASDF | up to 740 MB | MAST product lists (category REFERENCE), CRDS | none (listed only) |
| OU2024 coadd block | simulated IMCOM coadd, 15 layers | FITS | 490 MB | `nasa-irsa-simulations` | `ou2024_coadd_H158_row17_col17.fits` (layer 0) |
| OU2024 single exposure | simulated detector image (with or without noise) | FITS.gz | 18–40 MB | same | `Roman_WAS_simple_model_H158_13907_2.fits.gz` |
| OU2024 truth list | objects drawn in one simulated exposure | text | ~4 MB | same | `Roman_WAS_index_H158_13907_2.txt` |
| OU2024 pointing tables | all simulated pointings and detector centres | FITS table | 0.75 / 5 MB | same | `Roman_WAS_obseq_11_1_23.fits`, `..._radec.fits` |
| OU2024 input catalogues | galaxies, stars, transients put into the simulation | Parquet, HDF5 | 2 MB–17 GB | same | `pointsource_10307.parquet`, `ou2024_catalog_schemas.json` |

The MAST query results used to pick these files are saved too (`mast_*.ecsv`). Total: about 350 MB.

## File names

From the [Roman data handbook](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products) and the [Roman archive manual](https://outerspace.stsci.edu/display/Roman/CGI+Science+Data+Products+in+MAST); `helpers.parse_roman_filename` splits names.

**Detector products (L1, L2, detector L4):** `r<visit>_<exposure>_wfi<NN>_<element>_<suffix>.<ext>`, e.g. `r0106001001001003001_0018_wfi02_f158_cal.asdf`.

| Part | Example | Meaning |
|---|---|---|
| `r` | r | always: Roman WFI |
| `ppppp` | 01060 | program ID |
| `cc` | 01 | execution plan |
| `aaa` | 001 | pass within the execution plan |
| `sss` | 001 | segment within the pass |
| `ooo` | 003 | observation within the segment |
| `vvv` | 001 | visit within the observation |
| `eeee` | 0018 | exposure within the visit |
| `wfiNN` | wfi02 | detector 01–18 |
| element | f158 | filter, `grism` or `prism` |
| suffix | cal | `uncal`, `cal`, `wcs`, `preview`, `thumb`, `cat`, `segm` |

**Guide window and FACE (L1):** `r<visit>_<q>_wfi<NN>_<element>_gw.asdf` and `r<visit>_<q>_<element>_face.asdf`; `q` = guide-star acquisition number (1–9).

**Skycell products (L3, skycell L4):** `r<ppppp>_<prdr>_<subset>_<skycell>_<element>_<suffix>.<ext>`, e.g. `r01049_p_v02002001002001_149p03x31y41_f158_coadd.asdf`.

| Part | Example | Meaning |
|---|---|---|
| `ppppp` | 01049 | program ID |
| `prdr` | p | `p` = prompt; data releases will use e.g. `r1` |
| `subset` | v02002001002001 | which inputs: `v` + visit (prompt); releases may use pass-level or `full` |
| skycell | 149p03x31y41 | projection region centred at RA 149°, Dec +3° (`p` plus, `m` minus); skycell x = 31, y = 41 |
| element | f158 | filter (data-release L4 names will omit it) |
| suffix | coadd | `coadd`, `asn`, `preview`, `thumb`, `cat`, `segm` |

**Coronagraph:** `cgi_<visit>_<yyyymmddthhmmsss>_<level>.fits`, e.g. `cgi_0116302001001001001_20261113t0100303_l2b.fits`: visit ID as above, readout time in UTC (seconds to 0.1 s), level `l1_`, `l2a`, `l2b`, `l3_` (padded to 3 characters).

## WFI imaging products

All WFI images are [ASDF](https://asdf-format.org) files: a YAML text tree (metadata) followed by binary arrays, each compressed as one lz4 block. `roman_datamodels` (with the RAD schemas) opens them and validates the tree; arrays are read only when used. Array titles and units below come from the RAD schemas (`rad` 1.2.1).

### L1 ramp files

* **What:** the raw ramp of one detector in one exposure. Reads are averaged on board into *resultants* (`meta.exposure.read_pattern` lists which reads went into each).
* **Made by:** the Science Data Formatting pipeline from the telemetry (L0, not public).
* **Where:** bucket `roman-hlpp-arch-stor-l1-ops`, prefix `science_wfi_level_1/`. Anonymous requests get HTTP 403; MAST's `retrieve_product` endpoint returns a signed link valid for a few minutes (tested 2026-12-14).

| Array | Shape (example) | Type | Unit | Meaning |
|---|---|---|---|---|
| `data` | (15, 4096, 4096) | uint16 | DN | science ramp, including 4 reference rows/columns on each edge |
| `amp33` | (15, 4096, 128) | uint16 | DN | reference output of amplifier 33 |
| `reference_read` | (4096, 4096) | uint16 | DN | reference read subtracted from later reads (only if downlinked) |
| `reference_amp33` | (4096, 128) | uint16 | DN | amplifier-33 data of the reference read |
| `resultantdq` | (n, 4096, 4096) | uint8 | – | optional per-resultant flags (not in the example file) |

Key metadata: `meta.exposure` (`read_pattern`, `nresultants`, `frame_time` 3.16 s, `exposure_time`, `ma_table_name`), `meta.instrument`, `meta.pointing`, `meta.observation`, `meta.guide_star`, `meta.ephemeris`.
The detector has 32 readout channels of 128 columns, each with its own electronic offset (visible in the first rows fetched by `--examples`).

```python
import asdf, helpers
header, rows = helpers.get_l1_uncal_sample("r0106001001001003001_0018_wfi02_f158")  # 6.5 kB tree + 4 MB of pixels
raw_file = asdf.open(header, lazy_load=True)           # keep the file object while using its contents
print(raw_file["roman"]["data"].shape, raw_file["roman"]["meta"]["exposure"]["read_pattern"][:3])
# the whole file, opened lazily through a MAST signed link:
from astroquery.mast import MastMissions
uncal = MastMissions(mission="roman").get_product("r0106001001001003001_0018_wfi02_f158_uncal.asdf")
```

Caveats: L1 counts include the electronic offset; never use them as brightness. In the example file `meta.exposure.nresultants` is 16 while `data` has 15 planes and `read_pattern` lists 15 resultants (observed, not explained in the documentation).

### L1 guide window and FACE files

* **Guide window (`_gw`):** each detector reads a small window during the exposure: 64 × 64 pixels while acquiring the guide star (`acq_data`), then 16 × 16 pixels about every 0.2 s while tracking (`track_data`). Each frame has a pedestal and a signal resultant, times, corner positions and amplifier-33 data.
* **FACE (`_face`):** fine attitude correction estimates for the whole guide-star track: rotations `delta`, `epsilon`, `zeta` (radians) with variances, number of stars used, and times. `expected_gw_tracking` says whether each detector's window followed a guide star (`GUIDE`) or a fixed sky position (`SKY_FIXED`).
* **Where:** same non-public bucket as L1 (`guide_window_level_1/`, `guide_window_level_1_face/`); MAST lists them inside each Detector dataset. The [data handbook](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products) also points to the Calibration and Supplemental Data archive ([CaSSI](https://mast.stsci.edu/cassi/#/roman)).

| Group | Main arrays (example `_gw`) | Notes |
|---|---|---|
| `acq_data` | `signal_resultants`, `pedestal_resultants` (5, 64, 64) uint16 | acquisition frames |
| `track_data` | `signal_resultants`, `pedestal_resultants` (3885, 16, 16) uint16; `signal_times`, `lower_left_corners` | tracking frames |
| `amp33` | `amp33_acq_*`, `amp33_track_*` | reference output |
| `centroid` | (empty in the example) | centroid data |

```python
import asdf, helpers
face_file = asdf.open(helpers.download_mast("r0106001001001003001_9_f158_face.asdf"))
gw_file = asdf.open(helpers.download_mast("r0106001001001003001_9_wfi02_f158_gw.asdf"))
face, gw = face_file["roman"]["face_data"], gw_file["roman"]   # arrays load when used, so keep the files open
print(face["expected_gw_tracking"]["WFI02"], gw["track_data"]["signal_resultants"].shape)
```

Caveats: guide-window data are not propagated into L2 images. The FACE file covers the whole track (about 13 minutes in the example), longer than one exposure; select the exposure with `meta.exposure.start_time`/`end_time` of the science file.

### L2 calibrated detector images

* **What:** one detector, one exposure, in the detector pixel grid (4088 × 4088 light-sensitive pixels, reference pixels removed). `data` is the slope of each ramp: a count rate in DN/s.
* **Made by:** the romancal exposure pipeline (reference-pixel correction, linearity, dark, ramp fitting with jump detection, flat field, WCS assignment); `meta.cal_step` records each step.
* **Where:** `s3://stpubdata/roman/public/<program>/L2/<file>` (public; HTTPS `https://stpubdata.s3.amazonaws.com/roman/public/...`).

| Array | Shape | Type | Unit | Meaning (schema title) |
|---|---|---|---|---|
| `data` | (4088, 4088) | float32 | DN/s | calibrated science rate image |
| `dq` | (4088, 4088) | uint32 | – | data-quality bit flags (table below) |
| `dq2` | (4088, 4088) | uint32 | – | extra DQ bits propagated from reference files (no bit table published) |
| `err` | (4088, 4088) | float16 | DN/s | total error |
| `var_poisson` | (4088, 4088) | float16 | DN²/s² | Poisson part of the variance |
| `chisq` | (4088, 4088) | float16 | – | chi-squared of the ramp fit |
| `dumo` | (4088, 4088) | float16 | DN/s | ramp fit with uniform weights minus fit with optimal weights |
| `amp33` | (15, 4096, 128) | uint16 | DN | amplifier-33 reference data |
| `border_ref_pix_left/right/top/bottom` | (15, 4096, 4) / (15, 4, 4096) | float32 | DN | border reference pixels |
| `dq_border_ref_pix_*` | (4096, 4) / (4, 4096) | uint32 | – | DQ of the border reference pixels |
| `jump_indices` | (n, 3) | int16 | – | not in the schema; not documented |

Key metadata: `meta.photometry.conversion_megajanskys` (DN/s → MJy/sr; 0.566 in the example), `meta.photometry.pixel_area` (sr), `meta.wcs` (gwcs object), `meta.wcsinfo`, `meta.exposure`, `meta.instrument` (`detector`, `optical_element`), `meta.observation`, `meta.program`, `meta.cal_step`, `meta.ref_file` (reference files used), `meta.calibration_software_version`, `meta.background`, `meta.statistics`.

**Data-quality bits** (`dq`; from [`roman_datamodels.dqflags`](https://github.com/spacetelescope/roman_datamodels/blob/main/src/roman_datamodels/dqflags.py), identical to the [romancal table](https://roman-pipeline.readthedocs.io/en/latest/roman/references_general/references_general.html)). A pixel's value is the sum of its bits; 0 = good. Bit 14 is unused.

| Bit | Value | Name | Meaning |
|---|---|---|---|
| 0 | 1 | `DO_NOT_USE` | bad pixel, do not use |
| 1 | 2 | `SATURATED` | saturated during exposure |
| 2 | 4 | `JUMP_DET` | jump (e.g. cosmic ray) detected during exposure |
| 3 | 8 | `DROPOUT` | data lost in transmission |
| 4 | 16 | `GW_AFFECTED_DATA` | affected by the guide-window readout |
| 5 | 32 | `PERSISTENCE` | high persistence |
| 6 | 64 | `AD_FLOOR` | below A/D floor (0 DN) |
| 7 | 128 | `OUTLIER` | flagged by outlier detection (group DQ: `WFI18_TRANSIENT`) |
| 8 | 256 | `UNRELIABLE_ERROR` | uncertainty exceeds quoted error |
| 9 | 512 | `NON_SCIENCE` | not on the science part of the detector |
| 10 | 1024 | `DEAD` | dead pixel |
| 11 | 2048 | `HOT` | hot pixel |
| 12 | 4096 | `WARM` | warm pixel |
| 13 | 8192 | `LOW_QE` | low quantum efficiency |
| 15 | 32768 | `TELEGRAPH` | telegraph pixel |
| 16 | 65536 | `NONLINEAR` | highly nonlinear |
| 17 | 131072 | `BAD_REF_PIXEL` | reference pixel cannot be used |
| 18 | 262144 | `NO_FLAT_FIELD` | flat field cannot be measured |
| 19 | 524288 | `NO_GAIN_VALUE` | gain cannot be measured |
| 20 | 1048576 | `NO_LIN_CORR` | linearity correction not available |
| 21 | 2097152 | `NO_SAT_CHECK` | saturation check not available |
| 22 | 4194304 | `UNRELIABLE_BIAS` | bias variance large |
| 23 | 8388608 | `UNRELIABLE_DARK` | dark variance large |
| 24 | 16777216 | `UNRELIABLE_SLOPE` | slope variance large (noisy pixel) |
| 25 | 33554432 | `UNRELIABLE_FLAT` | flat variance large |
| 26, 27, 29 | – | `RESERVED_5/6/7` | reserved |
| 28 | 268435456 | `UNRELIABLE_RESET` | sensitive to reset anomaly |
| 30 | 1073741824 | `OTHER_BAD_PIXEL` | catch-all flag |
| 31 | 2147483648 | `REFERENCE_PIXEL` | reference pixel |

```python
import fsspec, numpy as np, roman_datamodels as rdm, helpers
url = helpers.roman_public_url("r0106001001001003001_0018_wfi02_f158_cal.asdf")
model = rdm.open(fsspec.open(url, "rb", block_size=4 * 2**20).open())   # reads the tree only
image = np.asarray(model.data) * model.meta.photometry.conversion_megajanskys   # MJy/sr (~67 MB transferred)
usable = (np.asarray(model.dq) & 1) == 0                                  # not DO_NOT_USE
ra, dec = model.meta.wcs(100.0, 200.0)                                     # pixel (x, y) -> sky
```

Caveats: `data` is in DN/s (`meta.cal_step.flux` = `INCOMPLETE`). The [data handbook](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products) and the schema also list `var_rnoise` and `var_flat`, but the prompt files examined here do not contain them. Each array is one compressed block: any pixel read transfers the whole array (`data` ≈ 67 MB, each float16 array ≈ 34 MB, `dq` ≈ 1 MB). See also [Known issues](#known-issues).

### L2 companion files

| File | Content | Size |
|---|---|---|
| `_wcs.asdf` | `wcs_l2` (WCS of the L2 grid; Gaia-aligned if the tweakreg step ran) and `wcs_l1` (same, shifted by the 4 reference pixels for the L1 grid) | ~50 kB |
| `_thumb.png` | 256 × 256 quick-look image | ~50 kB |
| `_preview.png` | larger quick-look image | ~1 MB |

```python
import roman_datamodels as rdm, helpers
w = rdm.open(helpers.get_roman_file("r0106001001001003001_0018_wfi02_f158_wcs.asdf"))
print(w.wcs_l2(2043.5, 2043.5), w.wcs_l1(2047.5, 2047.5))   # same sky position
```

Caveat: STScI warns that preview images of background-dominated scenes exaggerate low-level fluctuations and should not be used to judge data quality ([known issues in accessing Roman data](https://roman-docs.stsci.edu/roman-news-hub/known-issues/known-issues-in-accessing-roman-data)).

### L3 skycell mosaics

* **What:** all exposures of one visit in one filter, resampled (drizzled) onto a fixed sky tile, in MJy/sr. Prompt products use the visit as subset (`v...`).
* **Skycells:** the sky is divided into ~3.2° tiles, each a gnomonic (TAN) projection region cut into square skycells of 4.6′: 5000 × 5000 pixels of 0.055″, of which the central 4800 × 4800 are the core and the rest a 5″ overlap with neighbours ([skymap tessellation](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products/skymap-tessellation)). The skycell definitions are in the CRDS reference file `roman_wfi_skycells_0002.asdf` (named in the association file).
* **Made by:** the romancal mosaic pipeline (sky matching, outlier detection, resampling); `meta.resample` records `pixfrac`, `weight_type` and the input files.
* **Where:** `s3://stpubdata/roman/public/<program>/L3/` (also the `_asn.json`, `_preview.png`, `_thumb.png` of skycell datasets).

| Array | Shape | Type | Unit | Meaning |
|---|---|---|---|---|
| `data` | (5000, 5000) | float32 | MJy/sr | science image |
| `err` | (5000, 5000) | float32 | MJy/sr | total error |
| `context` | (1, 5000, 5000) | uint32 | – | one bit per input image that contributed to the pixel (an extra plane per 32 inputs) |
| `weight` | (5000, 5000) | float32 | – | relative weight |
| `var_poisson` | (5000, 5000) | float32 | MJy²/sr² | Poisson variance |
| `var_rnoise` | (5000, 5000) | float32 | MJy²/sr² | read-noise variance |
| `individual_image_cal_logs` | list | – | – | pipeline logs of the inputs |

Key metadata: `meta.wcsinfo` (`skycell_name`, `ra`, `dec`, `pixel_scale` in degrees, `ra_ref`/`dec_ref` = projection centre, `x_ref`/`y_ref`, `rotation_matrix`, `projection` = TAN, `s_region`), `meta.coadd_info` (`exposure_time`, `max_exposure_time`, `time_first`, `time_mean`, `time_last`), `meta.resample`, `meta.individual_image_meta` (one row per input), `meta.wcs` (gwcs).
The association file (`_asn.json`) lists the input L2 files under `products[0].members` and the skycell geometry under `skycell_wcs_info`.

```python
import numpy as np, fsspec, roman_datamodels as rdm, helpers
name = "r01049_p_v02002001002001_149p03x31y41_f158"
mosaic = rdm.open(fsspec.open(helpers.roman_public_url(f"{name}_coadd.asdf"), "rb", block_size=4 * 2**20).open())
print(mosaic.meta.wcsinfo.skycell_name, mosaic.meta.coadd_info.max_exposure_time)
n_exposures = np.bitwise_count(np.asarray(mosaic.context)[0])   # ~1 MB transferred
cutout_path = helpers.get_roman_l3_cutout(name)                 # 2400 x 2400 FITS cutout (~110 MB transferred)
```

Caveats: to get nJy per pixel multiply MJy/sr by the pixel solid angle in sr and by 10¹⁵. The data handbook lists `var_sky` (and the schema `var_flat`), but the prompt mosaics examined contain `var_poisson` and `var_rnoise` only. Each array is one compressed block of ~100 MB except `context` (~1 MB).

### L4 source catalogues

* **What:** one row per detected source with positions, shapes, fluxes and flags; 80 columns. Detector catalogues come from one L2 image, skycell catalogues from one L3 mosaic; both have the same columns.
* **Made by:** romancal's source catalog step (photutils): background estimation, matched-filter detection with Gaussian templates (default 0.2″ and 0.6″ FWHM), deblending, then aperture, Kron, isophotal and PSF photometry ([romancal source catalog](https://roman-pipeline.readthedocs.io/en/latest/roman/source_catalog/main.html)).
* **Where:** `s3://stpubdata/roman/public/<program>/L4/`. Prompt catalogues are files only; they are not loaded into MAST catalogue tables.
* **Units:** fluxes in nJy, AB magnitude = −2.5 log₁₀(flux/nJy) + 31.4. Units and descriptions are stored in the Parquet file (read them with `astropy.table.Table.read`).

| Columns | Unit | Meaning |
|---|---|---|
| `label` | – | segment number in the segmentation map |
| `flagged_spatial_id` | – | bit-packed skycell/pixel position; bit 59 = outside the skycell core |
| `x_centroid`, `y_centroid` (+`_err`) | pix | centroid from image moments, 0-indexed |
| `x_centroid_win`, `y_centroid_win` (+`_err`) | pix | windowed centroid |
| `x_psf`, `y_psf` (+`_err`) | pix | position from PSF fitting |
| `ra`, `dec` | deg | best position (ICRS) |
| `ra_centroid`, `dec_centroid`, `ra_centroid_win`, `dec_centroid_win`, `ra_psf`, `dec_psf` | deg | sky positions of the three centroids; `_err` columns in arcsec |
| `bbox_xmin`, `bbox_xmax`, `bbox_ymin`, `bbox_ymax` | pix | bounding box, 0-indexed |
| `segment_area` | arcsec² | segment area |
| `semimajor`, `semiminor` | arcsec | axis lengths from image moments |
| `fwhm` | arcsec | 2√(ln 2 (a² + b²)) |
| `ellipticity` | – | 1 − semiminor/semimajor (the file's description says the inverse ratio; the values follow this formula) |
| `orientation_pix`, `orientation_sky` | deg | major-axis angle from +x, and from North |
| `cxx`, `cxy`, `cyy` | 1/arcsec² | ellipse coefficients |
| `kron_radius` | arcsec | first-moment radius |
| `fluxfrac_radius_50` | arcsec | radius enclosing 50 % of the Kron flux |
| `nn_label`, `nn_distance` | –, arcsec | nearest neighbour |
| `det_template`, `det_significance` | – | template that detected the source and its peak significance (romancal docs; no description in the file) |
| `sharpness`, `roundness1` | – | photutils DAOFinder statistics |
| `is_extended` | – | aperture-flux ratio 0.4″/0.2″ more than 1.2× the point-source value |
| `aper_bkg_flux` (+`_err`) | nJy/arcsec² | local background in a 2.4–2.8″ annulus (not subtracted from the fluxes) |
| `aper01_flux` … `aper16_flux` (+`_err`) | nJy | flux in circles of radius 0.1, 0.2, 0.4, 0.8, 1.6″ |
| `psf_flux` (+`_err`) | nJy | PSF-fit flux |
| `segment_flux` (+`_err`) | nJy | isophotal flux |
| `kron_flux` (+`_err`) | nJy | flux in the elliptical Kron aperture |
| `kron_nomask_flux` (+`_err`) | nJy | no description in the file or in the romancal documentation |
| `kron_abmag` (+`_err`) | mag (AB) | Kron magnitude |
| `warning_flags` | – | 0 = good; 1 = centroid pixel not finite or `DO_NOT_USE` (L2) / zero weight (L3) |
| `image_flags`, `image_flags2` | – | OR of the `dq` (`dq2`) bits of the segment's pixels; 0 = good |
| `psf_flags` | – | PSF-fit bits: 1 masked pixels, 2 outside image, 4 flux ≤ 0, 8 not converged, 16 no covariance, 32 parameter at bound, 64 no overlap, 128 all masked, 256 too few pixels, 512 position not finite, 1024 flux not finite, 2048 background not finite |
| `psf_gof` | – | PSF goodness of fit |
| `psf_cfit` | – | no description in the file or in the romancal documentation |
| `dust_ebv` | mag | E(B−V) from Schlegel, Finkbeiner & Davis (1998) |

File-level metadata (`Table.read(path).meta`): `aperture_radii` (circle radii 0.1–1.6″, annulus 2.4–2.8″), `ee_fractions` (one encircled-energy fraction per circular aperture: 0.498, 0.618, 0.813, 0.878, 0.933 in the F158 example), `kron_params` (2.5, 1.4, 0.0), `aperture_mask_method`, software `versions`. The Parquet schema metadata also carry the full metadata of the parent image (`roman.meta.*` keys).

```python
import pandas as pd, helpers
from astropy.table import Table
path = helpers.get_roman_file("r01049_p_v02002001002001_149p03x31y41_f158_cat.parquet")
cat = pd.read_parquet(path)                    # fast; no units
t = Table.read(path)                           # keeps units, descriptions and t.meta
clean = cat[(cat["warning_flags"] == 0) & (cat["image_flags"] == 0)]
```

Caveats: in the detector catalogues examined, `ra`, `dec` and the other position columns in degrees carry no unit or description (the skycell catalogues do). Detection settings were tuned on simulations, not flight data. PSF fluxes use simulated ePSFs without jitter ([known issues](https://roman-docs.stsci.edu/roman-news-hub/known-issues/known-issues-for-wfi-exposure-level-data-products)). `astroquery`'s `get_product` drops part of the Parquet metadata; read the file with `pyarrow`/`astropy` instead.

### L4 segmentation maps

* **What:** an image the size of the parent L2 (4088²) or L3 (5000²) image; each pixel holds the `label` of the catalogue source it belongs to, 0 = background.
* **Where:** next to the catalogues in `.../L4/`.

| Array | Type | Meaning |
|---|---|---|
| `data` | uint32 | segment labels (compresses to ~0.5–0.7 MB) |
| `detection_image` | float32 | image used for detection (~67–100 MB) |
| `detection_image_unit` | string | unit of `detection_image` |
| `healpix11_cov`, `skyvals` | int64, table | present in detector maps; not documented |

```python
import asdf, helpers
ds = "r0106001001001003001_0018_wfi02_f158"
with asdf.open(helpers.get_asdf_array(f"{ds}_segm.asdf", "data", f"{ds}_segm_labels.asdf")) as af:
    labels = af["data"][:]                     # copy into memory before the file closes
pixels_of_source_42 = labels == 42             # 42 = catalogue 'label'
```

Caveat: reading `data` alone is cheap; touching `detection_image` transfers the whole 67–100 MB block.

### Spectroscopic images

* **What:** L1 ramps and L2 images taken with the grism (R ≈ 460 λ/µm, 1.00–1.93 µm) or the prism (R ≈ 80–180, 0.75–1.80 µm); every object appears as a short spectrum. Same file format and naming as imaging (`element` = `grism` or `prism`, `meta.exposure.type` = `WFI_SPECTRAL`).
* **Not yet public:** extracted 1-D/2-D spectra and spectral catalogues (L4, made at IPAC; expected from January 2027). The MAST mission `roman_spectra` exists in astroquery but its search endpoint answered HTTP 404 on 2026-12-14.
* **Examples:** `r0106101001001001001_0001_wfi02_grism` (program 1061, dataset F), `r0108801001001012001_0001_wfi02_prism` (program 1088, dataset O).

```python
import asdf, helpers
name = "r0106101001001001001_0001_wfi02_grism"
with asdf.open(helpers.get_asdf_header(f"{name}_cal.asdf"), lazy_load=True) as af:   # metadata tree only
    meta = af["roman"]["meta"]
    print(meta["exposure"]["type"], meta["cal_step"]["flat_field"], meta["photometry"]["conversion_megajanskys"])
```

Caveats: spectroscopic L2 images are not flat-fielded (`flat_field` = `SKIPPED`) and have no flux calibration (`photometry` values are empty); this happens during extraction ([data handbook](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products)). The prism datasets of programs 1062 and 1089 have L1 files only (MAST query, 2026-12-14).

### Coronagraph products

* **What:** frames from the Coronagraph's EXCAM detector. Levels: L1 raw (FITS), L2a calibrated frames, L2b calibrated and co-added by pointing/roll/polarizer, L3 flux- and sky-calibrated, L4 PSF-subtracted ([CGI products in MAST](https://outerspace.stsci.edu/display/Roman/CGI+Science+Data+Products+in+MAST)).
* **Datasets:** one per visit and readout time; it holds all levels processed so far. Search with `MastMissions(mission="roman_cgi")` or the [CGI search form](https://mast.stsci.edu/search/ui/#/roman_cgi); not in the MAST Portal.
* **Where:** L1 in bucket `roman-hlpp-arch-stor-l1-ops` (`science_cgi_level_1/`), L2a/L2b in `roman-hlpp-arch-stor-l2-ops`; both via MAST signed links. L3 files had no cloud copy and MAST answered HTTP 401 (not authorised) to anonymous downloads on 2026-12-14, although they are listed as PUBLIC.

| HDU (example L2b) | Shape | Type | Unit | Content |
|---|---|---|---|---|
| 0 `PRIMARY` | – | – | – | visit, target, pointing keywords (`VISITID`, `TARGET`, `VISTYPE`, `RA`, `DEC`, `PA_V3`, …) |
| 1 (science) | (1024, 1024) | float32 | photoelectron | image; `EXPTIME`, `EMGAIN_A` (actual EM gain), `KGAINPAR` (e⁻/DN), `DATALVL`, mechanism positions (`FPAMNAME`, `CFAMNAME`, …) |
| 2 `ERR` | (1, 1024, 1024) | float32 | photoelectron | uncertainty |
| 3 `DQ` | (1024, 1024) | uint16 | – | data quality |
| 4 `BIAS` | (1024,) | float32 | – | bias values (1024 entries; not described further here) |

```python
from astropy.io import fits
import helpers
path = helpers.download_mast("cgi_0116302001001001001_20261113t0100303_l2b.fits", mission="roman_cgi")
with fits.open(path) as hdul:
    image, err, dq = hdul[1].data, hdul["ERR"].data[0], hdul["DQ"].data
```

Caveat: the example frames (β Car, program 1163) have visit type `CGIVST_TDD_SETUP_HOWFSC` (by its name a setup visit for wavefront sensing and control), not science images of companions.

### Calibration reference files

Each MAST Detector dataset also lists the CRDS reference files its processing used (category `REFERENCE`: `dark`, `flat`, `gain`, `linearity`, `readnoise`, `saturation`, `photom`, `epsf`, `distortion`, …; 3 kB to 740 MB). Their names are also in `meta.ref_file`. They sit in a non-public bucket (signed links via MAST) and in [CRDS](https://roman-crds.stsci.edu/). The saved MAST product list (`--examples`) names them; none is downloaded.

## OpenUniverse2024 simulated products

A simulation of overlapping Roman (Wide Area Survey and Time Domain Survey) and Rubin surveys of ~70 deg² around ELAIS-S1, with images and true catalogues ([IRSA overview](https://irsa.ipac.caltech.edu/data/theory/openuniverse2024/overview.html), [preview documentation](https://irsa.ipac.caltech.edu/data/theory/openuniverse2024/docs/openuniverse2024_preview_documentation.pdf), [OpenUniverse et al. 2025](https://doi.org/10.1093/mnras/staf1833)).
Public bucket `nasa-irsa-simulations`, prefix `openuniverse2024/roman/preview/` (central 20′ × 20′) or `.../full/` (whole area; AWS only). Roman band names in the simulation: `R062`, `Z087`, `Y106`, `J129`, `H158`, `F184`, `K213`, `W146`.

### OpenUniverse2024 coadd blocks

* **What:** IMCOM coadds of all simulated WAS exposures, cut into blocks of 2688 × 2688 pixels of 0.0390625″ (1.75′), identified by band, row and column ([Hirata et al. 2024](https://doi.org/10.1093/mnras/stae182)).
* **Where:** `preview/RomanWAS/images/coadds/<band>/Row<r>/prod_<b>_<col>_<row>_map.fits` (uncompressed, ~490 MB; rows and columns 12–23); `full/RomanWAS/images/coadd/<band>/prod_<b>_<nn>_<mm>_map.fits.gz` (note `coadd`, not `coadds`; ~450 MB, gzip: whole-file download only).
* **Primary HDU:** cube of 15 layers; layer 0 = simulated sky in electrons per (0.11″)² per 139.8 s exposure; layer 1 = laboratory noise; layers 2–9 = injected test stars and galaxies; layers 10–14 = noise maps (from the [IRSA coadd tutorial](https://github.com/Caltech-IPAC/irsa-tutorials)). Extensions: `INDATA` (input exposures: `obsid`, `sca`, `ra`, `dec`, `pa`, `valid`) and quality maps (`FIDELITY`, `SIGMA`, `INWTSUM`, `EFFCOVER`).

```python
import helpers
from astropy.io import fits
path = helpers.get_ou_coadd_block("H158", 17, 17)     # layer 0 only, ~29 MB read by a section request
image = fits.getdata(path)
```

### OpenUniverse2024 single exposures

* **What:** one simulated detector in one pointing. `simple_model` = simulated calibrated image with backgrounds, noise and detector effects; `truth` = with bandpass and PSF but without noise or detector effects.
* **Where:** `<preview|full>/<RomanWAS|RomanTDS>/images/<simple_model|truth>/<band>/<pointing>/Roman_<WAS|TDS>_<kind>_<band>_<pointing>_<sca>.fits.gz` (18–40 MB).

| HDU (`simple_model`) | Shape | Type | Content |
|---|---|---|---|
| 0 `PRIMARY` | – | – | header only: `EXPTIME` (139.8 s), `MJD-OBS`, `DATE-OBS`, `FILTER`, `ZPTMAG`, WCS (`RA---TAN-SIP`) |
| 1 `SCI` | (4088, 4088) | float64 | simulated image (no unit keyword) |
| 2 `ERR` | (4088, 4088) | float32 | uncertainty |
| 3 `DQ` | (4088, 4088) | uint32 | data quality |

```python
from astropy.io import fits
import helpers
path = helpers.get_ou_exposure_image("H158", 13907, 2)        # 37 MB .fits.gz
with fits.open(path) as hdul:
    image, header = hdul["SCI"].data, hdul["SCI"].header
```

Caveat: dates are in the future (simulated survey, e.g. 2029). gzip files cannot be read in parts.

### OpenUniverse2024 truth lists

* **What:** one text file per exposure and detector listing every object drawn: `object_id`, `ra`, `dec` (deg), `x`, `y` (pixel position, 1-indexed: equal to the 0-indexed WCS position + 1, checked on the example), `realized_flux` (electrons actually drawn), `flux` (expected electrons in the 139.8 s exposure), `mag`, `obj_type` (`galaxy`, `star`, `transient`).
* **Where:** `<RomanWAS|RomanTDS>/truth/<band>/<pointing>/Roman_<WAS|TDS>_index_<band>_<pointing>_<sca>.txt`.

```python
from astropy.table import Table
import helpers
truth = Table.read(helpers.get_ou_truth_file("H158", 13907, 2), format="ascii.commented_header")
```

Caveat: `mag` is not an AB magnitude; AB = `mag` + `ZPTMAG` of the image header (16.80 for H158; checked against GalSim's zero points while preparing these notebooks).

### OpenUniverse2024 pointing tables

* `Roman_WAS_obseq_11_1_23.fits`: one row per pointing (16956 rows): `date` (MJD; equals `MJD-OBS` of the images), `exptime` (s), `ra`, `dec`, `pa` (deg), `filter`. The row number is the pointing ID used in file names.
* `Roman_WAS_obseq_11_1_23_radec.fits`: `ra`, `dec` of the 18 detector centres per pointing (arrays of 18), `filter`.
* The TDS has the same files (`Roman_TDS_obseq_11_6_23*.fits`). No units are stored in these tables.

```python
from astropy.table import Table
import helpers
pointings = Table.read(helpers.get_ou_obseq())
```

### OpenUniverse2024 input catalogues

Folder `roman_rubin_cats_v1.1.2_faint/`, one file per HEALPix pixel (nside 32; the preview has pixel 10307):

| File | Rows (10307) | Content |
|---|---|---|
| `galaxy_<pix>.parquet` | 3,561,877 | galaxy properties: `galaxy_id`, `ra`, `dec`, `redshift`, `shear1`, `shear2`, `convergence`, bulge (spheroid) and disk half-light radii and ellipticities, `um_source_galaxy_obs_sm`, Milky Way extinction (`MW_av`, `MW_rv`) |
| `galaxy_flux_<pix>.parquet` | 3,561,877 | fluxes in the 6 Rubin and 8 Roman bands (`roman_flux_H158`, …): photons/s/cm² (checked against the truth lists while preparing these notebooks) |
| `galaxy_sed_<pix>.hdf5` | – | low-resolution SEDs (14.5 GB) |
| `pointsource_<pix>.parquet` | 38,970 | stars: `id`, `ra`, `dec`, `magnorm`, SED file, proper motion, parallax, radial velocity, extinction |
| `pointsource_flux_<pix>.parquet` | 38,970 | star fluxes in the 6 Rubin bands |
| `snana_<pix>.parquet` / `.hdf5` | 63,151 | transients: host, redshift, model, peak dates and magnitudes; transient fluxes in HDF5 (17 GB) |

```python
import pandas as pd, helpers
stars = pd.read_parquet(helpers.get_ou_input_catalog("pointsource"))
schemas = helpers.ou_catalog_schemas()       # rows and column types of all five Parquet files (footer reads only)
```

Caveat: these files store no units; only the galaxy flux unit is checked here.

## Access routes

| Route | What | Account? |
|---|---|---|
| `astroquery.mast.MastMissions(mission="roman")` (or `"roman_wfi"`) | search WFI datasets by position or any of ~140 metadata columns, list and download products | no (astroquery ≥ 0.4.12) |
| `MastMissions(mission="roman_cgi")` | Coronagraph datasets | no |
| [MAST WFI search](https://mast.stsci.edu/search/ui/#/roman), [CGI search](https://mast.stsci.edu/search/ui/#/roman_cgi) | web forms; tick "Commissioning" or type a program ID; "Show API Query" prints astroquery code | no |
| `s3://stpubdata/roman/public/<program>/<L2|L3|L4>/<file>` | public L2, L3, L4 files; also as `https://stpubdata.s3.amazonaws.com/roman/public/...` | no (anonymous S3) |
| MAST `retrieve_product` (`https://mast.stsci.edu/search/<mission>/api/v0.1/retrieve_product?product_name=<file>`) | any public file; for L1, guide-window, reference and Coronagraph files it redirects to a signed link valid for minutes | no |
| [Roman Research Nexus](https://roman.science.stsci.edu) | STScI Jupyter platform next to the data, with tutorials | free MyST account |
| [CaSSI](https://mast.stsci.edu/cassi/#/roman) | calibration and supplemental data (guide window, FACE) | no |
| OpenUniverse2024: `s3://nasa-irsa-simulations/openuniverse2024/roman/` | simulations (preview and full) | no |
| NERSC (LSST DESC members only) | copies of the Roman simulations: `/global/cfs/cdirs/lsst/production/roman-desc-sims/Roman_data`, `/global/cfs/cdirs/lsst/shared/external/roman` | DESC membership |

```python
from astroquery.mast import MastMissions
roman = MastMissions(mission="roman")
found = roman.query_criteria(program=1060, productLevel="2", optical_element="F158", limit=20,
                             select_cols=["fileSetName", "detector", "ra", "dec"])
products = roman.get_product_list(found["fileSetName"][0])
roman.download_products(products[products["file_suffix"] == "_cat"], download_dir="data")
```

Notes: the S3 folders hold hundreds of thousands of files; search with MAST instead of listing them. Browser downloads from the web forms are capped (1 TB); STScI recommends working on the Nexus for large volumes. Prompt products are not versioned: reprocessing overwrites them in place.

## Units and conventions

| Quantity | Unit / convention |
|---|---|
| L1 pixels | DN (raw counts) |
| L2 pixels | DN/s; × `meta.photometry.conversion_megajanskys` → MJy/sr |
| L3 pixels | MJy/sr (surface brightness); × pixel solid angle (sr) × 10¹⁵ → nJy |
| Catalogue fluxes | nJy; m_AB = 31.4 − 2.5 log₁₀(f/nJy) = 8.90 − 2.5 log₁₀(f/Jy) |
| Pixel area | L2: `meta.photometry.pixel_area` (2.72 × 10⁻¹³ sr in the example; varies ~2 % across a detector, so romancal uses the WCS per pixel); L3: (0.055″)² |
| Coordinates | ICRS degrees; WCS as `gwcs` objects in `meta.wcs`; L3 skycells are TAN projections (`meta.wcsinfo`) |
| Pixel indices | 0-indexed in ASDF arrays and catalogues; FITS keywords and OpenUniverse truth lists 1-indexed |
| Pixel (x, y) | x = column (second numpy index), y = row: `data[y, x]` |
| Times | UTC as astropy `Time` objects in ASDF metadata; FACE times UTC; OpenUniverse tables MJD |
| Coronagraph | photoelectrons; FITS keywords |
| OpenUniverse2024 | images: electrons (coadd layer 0: e per (0.11″)² per 139.8 s exposure); truth `flux`: electrons per exposure; input galaxy fluxes: photons/s/cm² |

## Known issues

From STScI ([exposure-level products](https://roman-docs.stsci.edu/roman-news-hub/known-issues/known-issues-for-wfi-exposure-level-data-products), [data access](https://roman-docs.stsci.edu/roman-news-hub/known-issues/known-issues-in-accessing-roman-data), [commissioning data considerations](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets/commissioning-data-considerations); all dated 2026-12-08):

* Commissioning data are not representative of science operations; STScI advises against using observations outside the 18 recommended datasets.
* Focus was adjusted until 2026-10-12; alignment, guiding and thermal state changed during commissioning.
* A thin ice film changes throughput by a few % per month (10–15 % in F062 and F087); weekly flats mitigate it. The large-scale flat is a single zone per detector.
* A 0.1 Hz pointing oscillation (up to ~15 mas) was present until early December and causes excess jump flagging; STScI suggests using `data + dumo`.
* Horizontal banding near bright sources (reference-pixel correction), residuals from the WFI18 first-read transient, a WFI12 guide-window ghost, rare channel dropouts.
* The DQ flag set is limited; `DO_NOT_USE` marks everything deemed unrecoverable.
* PSF photometry uses simulated ePSFs without jitter.
* MAST preview PNGs exaggerate faint background structure; the `image_median` search column is in DN/s although described as MJy/sr; `astroquery` `get_product` drops Parquet metadata.

Found while preparing these notebooks (2026-12-14):

* L1, guide-window, reference and Coronagraph L1/L2 files are not anonymously readable in S3 (HTTP 403); use MAST signed links.
* Coronagraph L3 files: HTTP 401 for anonymous downloads although listed PUBLIC.
* L2 files lack `var_rnoise` and `var_flat`; L3 files lack `var_flat` and `var_sky`, although listed in the documentation.
* Detector catalogues: position columns have no unit metadata. Some columns have no description (`det_template`, `det_significance`, `kron_nomask_flux`, `image_flags2`, `psf_cfit`); the `ellipticity` description has the ratio inverted; the `kron_flux_err` description reads "kron_<band>_flux_err".
* The `roman_spectra` MAST search endpoint answered HTTP 404.
* COSMOS F062 photometry (dataset G, 2026-11-12) is 0.13 mag fainter than Pan-STARRS1 r for 19 point sources (0.16 mag fainter than the mean of PS1 g, r, i), consistent with the ice-related throughput loss in F062; do not use prompt photometry for precision work.
* OpenUniverse2024 was made with pre-launch models (GalSim's Roman PSF and detector model), so it lacks in-flight effects such as the ice film or the pointing oscillation.

## How to cite

* **Roman data** ([Roman acknowledgements and citation guidelines](https://roman-docs.stsci.edu/roman-acknowledgements-and-citation-guidelines)): "This work is based [in part] on observations made with the NASA Nancy Grace Roman Space Telescope. Roman is supported by NASA's Science Mission Directorate. The data were obtained from the Mikulski Archive for Space Telescopes at the Space Telescope Science Institute, which is operated by the Association of Universities for Research in Astronomy, Inc., under NASA contract NAS5-26555 for Roman. These observations are associated with the Commissioning Program, [PID #]." No dataset DOI is given for the commissioning data.
* **Software:** romancal and roman_datamodels have no citation text on the Roman pages; cite the version used (`meta.calibration_software_version`) and the [romancal repository](https://github.com/spacetelescope/romancal).
* **OpenUniverse2024:** OpenUniverse et al. 2025, [MNRAS 544, 3799](https://doi.org/10.1093/mnras/staf1833) (arXiv:2501.05632), and the data DOI: preview [10.26131/IRSA569](https://doi.org/10.26131/IRSA569), full area [10.26131/IRSA596](https://doi.org/10.26131/IRSA596). IRSA asks to add: "This work was supported in part by the OpenUniverse effort, which is funded by NASA under JPL Contract Task 70-711320." and to acknowledge the Argonne Leadership Computing Facility.

## Official documentation

* Roman user documentation: <https://roman-docs.stsci.edu/>; [WFI data levels and products](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products); [prompt products](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products/prompt-products); [data releases](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products/data-releases); [skymap tessellation](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products/skymap-tessellation); [data quality information](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products/data-quality-information)
* News and status: [Roman News Hub](https://roman-docs.stsci.edu/roman-news-hub), [data access FAQ](https://roman-docs.stsci.edu/roman-news-hub/roman-data-access-faq), [commissioning datasets](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets), [known issues](https://roman-docs.stsci.edu/roman-news-hub/known-issues)
* MAST: [Roman archive manual](https://outerspace.stsci.edu/spaces/roman/overview), [WFI products in MAST](https://outerspace.stsci.edu/display/Roman/WFI+Science+Data+Products+in+MAST), [CGI products in MAST](https://outerspace.stsci.edu/display/Roman/CGI+Science+Data+Products+in+MAST), [MAST release blog (2026-12)](https://archive.stsci.edu/blog/2026/12-Dec/roman-release.html), [astroquery MastMissions](https://docs.astropy.org/projects/astroquery/en/latest/mast/mast_missions.html)
* Software and formats: [romancal](https://roman-pipeline.readthedocs.io/), [roman_datamodels](https://github.com/spacetelescope/roman_datamodels), [RAD schemas](https://github.com/spacetelescope/rad), [ASDF](https://asdf-format.org), [STScI Roman notebooks](https://github.com/spacetelescope/roman_notebooks)
* Instrument: [NASA WFI technical page](https://science.nasa.gov/mission/roman-space-telescope/wfi-technical/), [Coronagraph data format and access](https://roman-docs.ipac.caltech.edu/data-handbook/coronagraph-instrument-data/roman-coronagraph-data-format-and-access)
* OpenUniverse2024: [IRSA overview](https://irsa.ipac.caltech.edu/data/theory/openuniverse2024/overview.html), [IRSA tutorials](https://caltech-ipac.github.io/irsa-tutorials/)
