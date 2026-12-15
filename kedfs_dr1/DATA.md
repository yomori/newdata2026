# KEDFS DR1: data products

> **Status, checked 14 December 2026: the DR1 products are not public yet.**
> The paper says they "will be distributed through the ESO Science Archive Facility".
> The collection DOI [10.18727/archive/117](https://doi.org/10.18727/archive/117) returns "DOI not found",
> and the ESO archive lists no KEDFS files (`ivoa.ObsCore`) or tables (`tap_cat`).
> The raw frames of the programme are public. Run the first code cell of notebook 00 to check again.

Unless another source is linked, facts come from the DR1 paper,
[Pannella et al. 2026, arXiv:2612.00329v1](https://arxiv.org/html/2612.00329v1) ("the paper").
Raw-frame facts come from the archive files and tables themselves.
Statements marked *inferred* are our reading of the paper, not stated in it.

## Overview

KEDFS imaged the Euclid Deep Field South (EDFS) in one near-infrared filter, $K_s$ (2.2 µm).
It used the 4.1 m VISTA telescope and its 16-detector camera VIRCAM at ESO's Paranal Observatory
([ESO](https://www.eso.org/public/teles-instr/paranal-observatory/surveytelescopes/vista/)).
Data Release 1 (DR1) gives one stacked image per tile with four maps, one source list per tile and one
merged catalogue. Together with Euclid's own Y, J and H images it extends the deep-field coverage beyond 2 µm.

| Fact | Value |
|---|---|
| Programme | ESO Large Programme 106.21LU.001, PI M. Nonino |
| Observations | 19 December 2020 to 7 November 2022; 12,425 science frames of 60 s in the archive |
| Release | DR1, described in arXiv:2612.00329v1 (30 November 2026, submitted to A&A); not yet in the archive |
| Filter | VIRCAM $K_s$; effective wavelength 2150 nm (raw header `ESO INS FILT1 WLEN`) |
| Area | 24.52 deg² unique sky inside the trim; 20.32 deg² clean (flag map 0); 24.88 deg² covered by the catalogue |
| Layout | 15 tiles in a 3 × 5 grid, `1_1` to `3_5`; each 1.50° × 1.22°, rotated 26°–32° from the RA/Dec grid |
| Depth | 5σ in 2″ apertures: 23.228–23.305 AB per tile, median 23.26 (header `ABMAGLIM`) |
| Exposure | 3.95–4.88 h per pixel (median per tile); 11,720 frames combined, 195 h in total |
| Image quality | median FWHM of stars 0.865″–0.940″ per tile, median 0.894″ |
| Pixel scale | 0.2″ on the tile images; 0.34″ on the detectors |
| Photometry | AB system, tied to VHS DR5; zero-point uncertainty 0.022 mag (`PHOTZPER`) |
| Astrometry | tied to Gaia DR3, rms scatter 5.0 mas |
| Format | FITS, packaged to the ESO Science Data Products Standard (ESO-044286, version 8) |
| Data volume | 91 files, 119.3 GB |
| Catalogue | 2,991,301 sources, 105 columns; 2,513,742 in the clean sample |
| Access | ESO Science Archive (planned); public data need no account (see Access routes) |

## Product inventory

| Product | What it is | Format | Typical size | Where to get it | Example fetched by `python download_data.py --examples` |
|---|---|---|---|---|---|
| [Tile science images](#tile-science-images) | stacked $K_s$ image of one tile | FITS image | 2.4–2.5 GB | ESO archive (not yet) | none, not public |
| [Weight maps](#weight-maps) | inverse variance of each pixel | FITS image | not stated | ESO archive (not yet) | none, not public |
| [Exposure maps](#exposure-maps) | frames per pixel (`_nexp`) and seconds per pixel (`_expmap`) | FITS image | not stated | ESO archive (not yet) | none, not public |
| [Flag maps](#flag-maps) | bit mask of pixels to avoid | FITS image | not stated | ESO archive (not yet) | none, not public |
| [Per-tile source lists](#per-tile-source-lists) | all detections in one tile | FITS table | 94–102 MB | ESO archive (not yet) | none, not public |
| [Merged catalogue](#merged-catalogue) | one row per unique source | FITS table | 1.28 GB | ESO archive / `tap_cat` (not yet) | none, not public |
| [Release description](#release-description) | ESO document with the complete column list | PDF | – | ESO (not yet) | none, not public |
| [Raw frames](#raw-frames) | uncalibrated 60 s exposures, 16 detectors | FITS, tile-compressed (`.fits.fz`) | about 109 MB | ESO archive, `tap_obs` table `dbo.raw` | `kedfs_raw_frames.csv`, `kedfs_raw_frame_det10.fits`, `kedfs_raw_frame_headers.txt` |
| [Published tables](#published-tables) | Tables 1–4 and totals of the paper | HTML | 0.46 MB | arXiv | `kedfs_2612.00329v1.html` |
| [VHS practice data](#vhs-practice-data) | catalogue cone and image cutout of VHS DR5 | VOTable, FITS | 0.17 MB, 1.2 MB | ESO `tap_cat`, ESO SODA | `vhs_dr5_ngc1494_cone.xml`, `vhs_dr5_ngc1494_ks_cutout.fits` |

How the products depend on each other:

```
raw frames (12,425)  ->  calibrated frames (not released)  ->  267 OB stacks (not released)
  ->  15 tile images + weight, exposure-count, exposure-time and flag maps
  ->  15 source lists (SExtractor 2.28.0 on each tile image)
  ->  1 merged catalogue (overlap duplicates removed)
```

An OB (observing block) is one 42-frame observing sequence (Sect. 2.2).

## Products

### Tile science images

**What.** The $K_s$ image of one tile: the equal-weight mean of its 17 or 18 OB stacks (Sect. 3.2.3).

**How it is made.** Frames are linearity-, dark- and flat-corrected, sky-subtracted in two passes, given an
astrometric solution against Gaia DR3 with SCAMP, and stacked with SWarp in two levels (Sect. 3.2).
The 200 outermost pixels (500 on the left edge) are set to NaN, and the image is rescaled to 10 nJy per unit.

**File name.** `KEDFS_DR1_Ks_<t>.fits`, ESO category `SCIENCE.IMAGE`.

| Piece | Meaning |
|---|---|
| `KEDFS` | survey |
| `DR1` | data release 1 |
| `Ks` | filter |
| `<t>` | tile, `1_1` to `3_5`: first digit = row counted from the north, second = column counted from the east |

**Structure.** One image of 27,000 × 22,000 to 27,000 × 23,000 pixels of 0.2″. The paper does not give the
HDU layout or data type; 2.4–2.5 GB is consistent with 32-bit pixels (*inferred*).
Pixel unit: 10 nJy, so $m_\mathrm{AB} = 28.9 - 2.5\log_{10}(\mathrm{value})$.

| Header keyword | Meaning |
|---|---|
| `EXPTIME` | median of the non-zero pixels of the exposure-time map (s) |
| `NCOMBINE` | number of 60 s frames combined (713–882 per tile) |
| `NOBSTACK` | number of OB stacks averaged (17 or 18) |
| `MAGZORIG` | AB zero point of the stack before rescaling (30.431–30.461, Table 3) |
| `ABMAGLIM` | 5σ limit in a 2″ aperture from empty apertures (AB) |
| `ABMAGSAT` | saturation limit of point sources, 14.5–14.8 AB |
| `PHOTZPER` | zero-point uncertainty, 0.022 mag |
| `CRDER`, `CSYER` | random and systematic astrometric error, 0.010″ and 0.005″ |
| `NOISEF2`, `NOISEF3` | correlated-noise factor F for 2″ and 3″ apertures (see weight maps) |
| `ASTCORR` | `F`: the WCS is not corrected for the offset of detectors 13 and 14 |
| `PROCSOFT` | `redpipe 0.1.0` |

**Open it (untested until the release).**

```python
from astropy.io import fits
with fits.open("KEDFS_DR1_Ks_2_3.fits", memmap=True) as hdus:
    hdus.info()                        # check the HDU layout first
    header = hdus[0].header            # or the first image extension
    print(header["ABMAGLIM"], header["EXPTIME"])
```

**Caveats.**
- In the lower-right 13% of each tile (detectors 13 and 14) the WCS is off in declination by −12 to −17 mas
  (−24 and −30 mas in tiles 1_1 and 1_2, up to −0.1″ locally); catalogue positions are corrected, images are not.
- Strips about 4′ wide at the top and bottom of each tile are 0.1–0.3 mag shallower and not flagged.
- Negative sky "bowls" surround stars brighter than $K_{s,\mathrm{Vega}} \simeq 14$ (flag bit 4).
- Tiles 2_3, 2_4 and 2_5 combine 17 OB stacks instead of 18.

### Weight maps

**What.** `KEDFS_DR1_Ks_<t>_weight.fits` (name *inferred* from the suffix `_weight` in Sect. 5.4):
the inverse variance of the background noise of each pixel, in the image's flux units.

**Correlated noise.** Stacked pixels are correlated, so the noise in an aperture is larger than the weight
map predicts by a factor F, and larger than the SExtractor error by a factor K (Sect. 3.2.2).
The weight maps are **not** rescaled.

| Aperture diameter | 1″ | 1.5″ | 2″ | 3″ | 4″ | 6″ |
|---|---|---|---|---|---|---|
| F (measured / weight-map noise) | 2.23 | 2.46 | 2.60 | 2.81 | 2.96 | 3.21 |
| K (measured / `FLUXERR_APER`) | 2.50 | 2.88 | 3.10 | 3.32 | 3.52 | 3.82 |

**Open it (untested until the release).**

```python
import numpy as np
from astropy.io import fits
weight = fits.getdata("KEDFS_DR1_Ks_2_3_weight.fits")
sigma_pixel = 1 / np.sqrt(weight)      # per pixel, image units (10 nJy)
```

**Caveat.** Multiply aperture noise from the weight map by F(d). Without it the 2″ depth is 24.30 instead of 23.26.

### Exposure maps

**What.** Two maps per tile (names *inferred* from the suffixes in Sect. 5.4):

| File | Content |
|---|---|
| `KEDFS_DR1_Ks_<t>_nexp.fits` | number of combined 60 s frames covering each pixel with a valid detector pixel |
| `KEDFS_DR1_Ks_<t>_expmap.fits` | `nexp` × 60 s, in seconds |

**How it is made.** Each combined frame is projected onto the tile grid with its astrometric solution and
detector weight map (bad pixels have zero weight). The median `nexp` is 237–293 frames per tile.

**Open it (untested until the release).**

```python
import numpy as np
from astropy.io import fits
seconds = fits.getdata("KEDFS_DR1_Ks_2_3_expmap.fits")
print(np.median(seconds[seconds > 0]) / 3600, "hours")   # compare with EXPTIME
```

**Caveats.** A pixel sees about one third of its tile's frames because of the gaps between detectors.
Pixels rejected by clipping during stacking are not tracked.

### Flag maps

**What.** `KEDFS_DR1_Ks_<t>_flag.fits` (name *inferred*): a bit mask; a pixel's value is the sum of its bits.
The same bits appear in the catalogue column `FLAGMAP_CEN` (value at the source centre).

| Bit | Meaning | Area (summed over tiles) |
|---|---|---|
| 1 | border (trimmed edge) | – |
| 2 | bright-star shapes (cores and spikes) | 0.69 deg² |
| 4 | negative bowl around a bright star | 4.44 deg² |
| 8 | hand-drawn region around IC 2000 (tile 1_5) | 61 arcmin² |
| 16 | coverage below half the modal number of OB stacks | – |
| 32 | no data | – |

**Open it (untested until the release).**

```python
from astropy.io import fits
flags = fits.getdata("KEDFS_DR1_Ks_1_5_flag.fits")
good = flags == 0                      # the clean area
bowls = (flags & 4) > 0                # one bit
```

**Caveats.** Not flagged: the shallow strips at tile tops and bottoms, the dark moat and streaks around
NGC 1494 (tile 2_4), the ring pattern in tile 3_4, and the column offsets of detector 8 in tile 3_4.
The clean area is 20.32 deg² if the flag must be 0 in at least one covering tile, 19.85 deg² if in every tile.

### Per-tile source lists

**What.** `KEDFS_DR1_Ks_<t>_srctbl.fits` (name *inferred*), ESO category `SCIENCE.SRCTBL`: every SExtractor
detection in one tile, including the overlap strips. 200,384–218,541 rows per list, 3,119,774 in total.

**Structure.** 107 columns: the 105 of the merged catalogue plus:

| Column | Meaning |
|---|---|
| `ID_DR1_GROUP` | identifier of the merged-catalogue source of this detection |
| `NAME_DR1` | designation of that merged-catalogue source |

Detections not kept in the merged catalogue (128,473) have `ID_DR1 = -1`.

| Header keyword | Meaning |
|---|---|
| `NOISEF2`, `NOISEF3` | factor F for 2″ and 3″ apertures |
| `NOISEK1`, `NOISEK15`, `NOISEK2`, …, `NOISEK6` | factor K for the six apertures |

**Open it (untested until the release).**

```python
from astropy.table import Table
detections = Table.read("KEDFS_DR1_Ks_2_3_srctbl.fits")
kept = detections[detections["ID_DR1"] != -1]
```

**Caveat.** Do not add the source lists together to count sources: sources in overlaps appear twice.
`helpers.read_catalog` refuses a source list for this reason.

### Merged catalogue

**What.** `KEDFS_DR1_Ks_catalog.fits`, ESO category `SCIENCE.CATALOG`: 2,991,301 unique sources, 105 columns, 1.28 GB.

**How it is made.** Detections of different tiles that are mutual nearest neighbours within 1″ form a group
(127,021 groups). One row is kept per group: the one where the weight map is highest. Photometry is that of the
kept tile, not an average. `NAME` uses the corrected windowed position (Appendix E.2).

**Columns.** Groups from Table 4 of the paper. Every column has `TUNIT`, `TUCD` and `TCOMM` in the FITS header;
the exact names behind the wildcards (`*`, `d`, `p`) are listed only in the release description.

| Column(s) | Unit | Meaning |
|---|---|---|
| `NAME`, `ID_DR1` | – | designation KEDFS Jhhmmss.ss±ddmmss.s (unique); running identifier |
| `TILE`, `NUMBER`, `N_DET`, `N_COVER` | – | tile and SExtractor number of the kept detection; detections merged; tiles covering the position |
| `RAJ2000`, `DEJ2000`, `RA_ISO`, `DEC_ISO` | deg | windowed and isophotal centroid (J2000), corrected for detectors 13/14 |
| `RAJ2000_RAW`, `DEJ2000_RAW`, `ASTCORR` | deg, – | windowed position before the correction; correction flag (0, 13, 14) |
| `X_IMAGE`, `Y_IMAGE`, `XWIN_IMAGE`, `YWIN_IMAGE` | pix | isophotal and windowed position on the tile image |
| `MAG_AUTO`, `MAG_ISO`, `MAGERR_*` | mag | Kron (2.5/3.5) and isophotal magnitudes and errors |
| `MAG_APER_d`, `MAGERR_APER_d` | mag | aperture magnitudes, d = 1, 1P5, 2, 3, 4, 6 (diameter in arcsec) |
| `MAGERR_APER_d_SC`, `FLUXERR_APER_d_SC` | mag, 10⁻⁸ Jy | SExtractor aperture errors times the factor K(d) of the tile |
| `MAG_APER2_PSFCOR`, `MAGERR_APER2_PSFCOR` | mag | 2″ magnitude minus the tile's stellar growth term to 6″; not a total magnitude |
| `FLUX_AUTO`, `FLUXERR_AUTO`, `FLUX_MAX`, `MU_MAX`, `BACKGROUND`, `THRESHOLD` | 10⁻⁸ Jy (`MU_MAX`: mag arcsec⁻²) | Kron flux and error; peak flux; peak surface brightness; local background; detection threshold |
| `FWHM_IMAGE`, `FWHM_WORLD`, `FLUX_RADIUS_p`, `A_IMAGE`, `B_IMAGE`, `THETA_IMAGE`, `ELLIPTICITY`, `KRON_RADIUS`, `ISOAREA_IMAGE` | pix (deg for `FWHM_WORLD`, `THETA_IMAGE`) | shape parameters; p = 20, 50, 90% |
| `CLASS_STAR`, `STAR_FLAG`, `CLASS_STAR_BIT`, `MORPHO_BIT`, `DIST_R50_SIG`, `DIST_FWHM_SIG`, `SNR_WIN` | – | classifier; star flag and its two bits; distance to the stellar locus in σ; windowed S/N |
| `FLAGS`, `FLAGS_WEIGHT`, `FLAGMAP_CEN`, `FLAGMAP_ISOFRAC`, `FLAGMAP_ISOOR`, `IN_TRIM`, `CLEAN` | – | SExtractor flags; flag-map value at the centre, flagged fraction and OR of bits over the isophote; inside the trim; clean sample |
| `MASK_RULE`, `MASK_HAND` | – | superseded by `FLAGMAP_*` |
| `NOBS`, `EDGE_DIST`, `DIST_{XLOW,XHIGH,YLOW,YHIGH}_PX` | pix (not `NOBS`) | OB stacks at the position; distance to the coverage edge of the tile |
| `GAIA_*`, `VHS_*`, `TM_*`, `BRIGHT_*` | arcsec, mag | matches within 1″ to Gaia DR3, VHS DR5 and 2MASS (flag, separation, Vega magnitudes, quality); nearest bright star |
| `MAGZERO`, `EBV_SFD`, `A_KS` | mag | zero point of the images (28.9); E(B−V) of Schlegel et al. (1998); $A_{K_s}$ (not applied) |

**Flags and classes.**

| Column | Values |
|---|---|
| `CLEAN` | 1 if `FLAGS & ~3 == 0` (only SExtractor bits 1 and 2 allowed) and `FLAGMAP_CEN == 0` inside the trim |
| `STAR_FLAG` | 1 × class + 2 × morpho: 0 galaxy; 1 `CLASS_STAR > 0.9` and `MAG_AUTO < 18`; 2 size on the stellar locus (3σ) and `MAG_AUTO < 20`; 3 both |
| `ASTCORR` | 0 not shifted; 13 or 14: position corrected for that detector's offset |
| `N_DET` | number of tile detections merged into the row |
| `FLAGMAP_CEN` | flag-map bits at the centre (see [Flag maps](#flag-maps)) |

SExtractor `FLAGS` bits ([SExtractor documentation](https://sextractor.readthedocs.io/en/latest/Flagging.html)):

| Bit | Meaning |
|---|---|
| 1 | photometry may be biased by neighbours or more than 10% bad pixels |
| 2 | object was deblended |
| 4 | at least one pixel saturated |
| 8 | footprint truncated at the image boundary |
| 16 | aperture data incomplete or corrupted |
| 32 | isophotal data incomplete or corrupted |
| 64 | memory overflow during deblending |
| 128 | memory overflow during extraction |

Catalogue header keywords: `NK2_<t>`, `NK3_<t>` (factor K at 2″ and 3″ for each tile) and `PSFC_<tile>` (stellar growth terms).

**Open it.** `helpers.read_catalog` reads selected columns from `data/KEDFS_DR1_Ks_catalog.fits`:

```python
import helpers
cat = helpers.read_catalog("CLEAN", "STAR_FLAG", "MAG_AUTO", "A_KS")
galaxies = cat[(cat.CLEAN == 1) & (cat.STAR_FLAG == 0)]
ks = galaxies.MAG_AUTO - galaxies.A_KS          # dust-corrected Ks (AB)
```

If this file is present, notebooks 01, 02 and 05 use it instead of the published totals and print which input
they used: `helpers.source_groups()` groups sources by `CLEAN` and `STAR_FLAG` (01), `helpers.galaxies_per_bin()`
bins `MAG_AUTO - A_KS` of clean galaxy candidates like Table 2 (02), and `helpers.detection_totals()` sums `N_DET`
(05). Use the full merged table: a single tile or a cutout covers less sky than the survey area of the exercises.
Notebooks 03 and 04 always use the published statistics.

**Caveats.**
- Magnitudes are not corrected for Milky Way dust; subtract `A_KS` (tile means 0.002–0.004 mag).
- `MAGERR_AUTO` and isophotal errors are not scaled for correlated noise; use the `_SC` aperture errors.
- Photometry brighter than about 15 AB is unreliable (saturation and non-linearity).
- Fainter than $K_s = 20$ every source is classified as a galaxy; stars are about 8%, 5% and 3% of the
  galaxy sample at $K_s$ = 20–21, 21–22 and 22–23.
- Counts are 80% and 50% complete relative to COSMOS2020 at $K_s$ = 22.61 and 23.47 and are not corrected for
  spurious detections (threshold 1.5σ).
- In overlaps the density of the clean sample is 11.5% low at $K_s$ = 23–24.
- `GAIA_SEP`, `VHS_SEP` and `TM_SEP` refer to the uncorrected positions.

### Release description

**What.** The ESO release description of the collection, which the paper cites for the complete column list.
ESO serves these documents as PDFs at `https://www.eso.org/rm/api/v1/public/releaseDescriptions/<number>`
(for example [144](https://www.eso.org/rm/api/v1/public/releaseDescriptions/144) for VHS DR5).
On 14 December 2026 none of the six newest public documents (numbers 255–264) mentioned KEDFS;
numbers 256, 258, 260 and 263 returned "not authorized", so their content is unknown.

### Raw frames

**What.** The uncalibrated 60 s exposures (6 integrations of 10 s) of programme 106.21LU.001.
All 12,425 science frames are public; the archive released each a few minutes to a few days after it was taken.
Total volume 1.35 TB.

**File name.** Archive ID `VCAM.2020-12-19T00:43:08.636` = instrument code `VCAM` + exposure start (UTC).
Download URL `https://dataportal.eso.org/dataPortal/file/<dp_id>`; the file arrives as `<dp_id>.fits.fz`.
The original name is in `ORIGFILE` (for example `VIRCAM_IMG_OBS354_0001.fits`).

**Structure.**

| HDU | Name | Content |
|---|---|---|
| 0 | `PRIMARY` | header only: telescope, instrument, observing block and template keywords |
| 1–16 | `DET1.CHIP1` … `DET1.CHIP16` | one detector each: 2048 × 2048 32-bit integer raw counts, RICE_1 tile compression |

| Keyword (primary) | Example | Meaning |
|---|---|---|
| `OBJECT`, `ESO OBS NAME` | `EDFS_1_4` | tile observed |
| `DATE-OBS`, `MJD-OBS` | 2020-12-19T00:43:08.6226 | exposure start |
| `EXPTIME` | 60.0 | exposure time (s) = `ESO DET DIT` × `ESO DET NDIT` = 10 s × 6 |
| `RA`, `DEC` | 58.478837, −48.01426 | telescope pointing (deg, J2000) |
| `ESO INS FILT1 NAME` | `Ks` | filter |
| `ESO OBS PROG ID` | `106.21LU.001` | programme |
| `ESO OBS ID` | 2876672 | observing block |
| `ESO TPL EXPNO`, `ESO TPL NEXP` | 1, 42 | exposure number within the 42-frame template |
| `ESO OCS SADT TILE ID` | `1_4` | tile name used by the survey planning tool |
| `ESO TEL AIRM START`, `ESO TEL AMBI FWHM START` | 1.196, 0.64 | airmass and site seeing (arcsec) at the start |

| Keyword (detector) | Meaning |
|---|---|
| `CTYPE1/2` = `RA---ZPN`, `DEC--ZPN`; `CRVAL`, `CRPIX`, `CD`, `PV2_*` | approximate WCS (zenithal polynomial projection) |
| `ESO DET CHIP NO`, `ESO DET CHIP X`, `ESO DET CHIP Y` | detector number and position in the 4 × 4 array |
| `ESO DET CHIP GAIN`, `ESO DET CHIP RON` | 1.00 and 0.00 in all 16 detectors: not measured values (a read noise of zero is impossible) |

Columns of `kedfs_raw_frames.csv` (from `dbo.raw`; descriptions shortened from the ESO schema):

| Column | Unit | Meaning |
|---|---|---|
| `dp_id` | – | unique archive file identifier |
| `date_obs`, `mjd_obs` | –, d | start of the exposure |
| `object` | – | target name, `EDFS_<tile>` |
| `ob_id` | – | observing block identifier |
| `tpl_start`, `tpl_expno`, `tpl_nexp` | – | template start; exposure number and total exposures in the template |
| `ra`, `dec` | deg | pointing (FK5 J2000) |
| `exposure`, `det_dit`, `det_ndit` | s, s, – | total exposure; integration time and number of integrations |
| `filter_path` | – | filter |
| `tel_airm_start`, `tel_ambi_fwhm_start` | –, arcsec | airmass; site seeing at 0.5 µm |
| `access_estsize` | kbyte | estimated file size |
| `release_date` | – | date the frame became public |

**Open it** (files from `python download_data.py --examples`; the default run fetches them too):

```python
import helpers
from astropy.io import fits
frames = helpers.raw_frames()                 # the list, with a 'tile' column
headers = helpers.raw_headers()               # primary + 16 detector headers
pixels = fits.getdata("data/kedfs_raw_frame_det10.fits", 1)
```

**Caveats.** The sky (about 80,000 ADU in the example) dominates and readout-channel bands are visible: raw
frames need the full reduction before any measurement. 69 frames belong to aborted templates and 636 more
were not combined into DR1. Astropy fixes one non-standard card (`ESO DET CHIP PXSPACE`) with a warning.

### Published tables

The paper's HTML (`kedfs_2612.00329v1.html`) is the input of notebooks 00–05. `helpers.py` reads:

| Function | Paper source | Content |
|---|---|---|
| `published_tiles()` | Table 1 | tile centre, nights, OB stacks, frames, exposure, FWHM, depth |
| `galaxy_counts()` | Table 2 | galaxy counts in 0.5 mag bins and completeness relative to COSMOS2020 |
| `areas()`, `published_stacks()` | Table 3 | areas, clean sources, stack version and zero point per tile |
| `published_columns()` | Table 4 | catalogue column groups |
| `published_totals()`, `published_groups()` | Sect. 5.2.3 | source totals by class and clean sample |

### VHS practice data

The VISTA Hemisphere Survey (VHS) observed the southern sky with the same camera and filter, to a median
5σ depth of $K_s = 20.3$ AB in the EDFS region (about 3 mag shallower than KEDFS). KEDFS is calibrated on VHS DR5. Its products already use the routes
KEDFS will use, so `python download_data.py --examples` fetches a small piece of them for practice, around the galaxy
NGC 1494 (RA 59.4274°, Dec −48.9114°, from [CDS Sesame](https://cds.unistra.fr/cgi-bin/Sesame)).

| File | Source | Content |
|---|---|---|
| `vhs_dr5_ngc1494_cone.xml` | `tap_cat` table `safcat.VHS_CAT_V3` (VHS DR5, release description 144) | 12 columns within 3′; VOTable keeps units and descriptions |
| `vhs_dr5_ngc1494_ks_cutout.fits` | SODA cutout of tile image `ADP.2014-12-22T14:59:56.350` | 1054 × 1054 pixels of 0.34″, unit ADU |

VHS magnitudes are Vega (`PHOTSYS = 'Vega'` in the image header); add 1.827 for AB.

## Access routes

| Route | Address | Use | Tested |
|---|---|---|---|
| ESO TAP, files | `https://archive.eso.org/tap_obs` | tables `ivoa.ObsCore` (processed products) and `dbo.raw` (raw frames) | yes |
| ESO TAP, catalogues | `https://archive.eso.org/tap_cat` | catalogue tables `safcat.*`; `TAP_SCHEMA.tables` lists them with collection and release description | yes |
| File download | `https://dataportal.eso.org/dataPortal/file/<dp_id>` | any public file; supports HTTP byte ranges | yes |
| DataLink | `https://archive.eso.org/datalink/links?ID=ivo://eso.org/ID?<dp_id>` | ancillary files (e.g. weight maps), provenance and the cutout service of a product | on VHS |
| SODA cutouts | `https://dataportal.eso.org/dataPortal/soda/sync?ID=ivo://eso.org/ID?<dp_id>&CIRCLE=<ra> <dec> <radius>` | a piece of an image (degrees) | on VHS |
| Science Portal | [archive.eso.org/scienceportal](https://archive.eso.org/scienceportal/home) | browse and download in a web browser | – |
| DOI | [10.18727/archive/117](https://doi.org/10.18727/archive/117) | landing page of the DR1 collection | not resolving |
| NERSC | none | no local copy | – |

**Account.** We downloaded public raw files, VHS cutouts and TAP results without logging in.
The [ESO data access policy](https://archive.eso.org/cms/eso-data-access-policy.html) gives the rules for
proprietary data (typically one year).

**Queries to run once DR1 is released** (untested; the table and column names are not known yet):

```sql
-- tap_obs: the DR1 files
SELECT dp_id, obs_creator_did, dataproduct_type, access_estsize
FROM ivoa.ObsCore WHERE proposal_id LIKE '106.21LU%' OR obs_collection LIKE 'KEDFS%'

-- tap_cat: the catalogue table
SELECT table_name, title FROM TAP_SCHEMA.tables
WHERE collection LIKE 'KEDFS%' OR title LIKE '%KEDFS%' OR table_name LIKE '%KEDFS%'

-- tap_cat: a 3 arcmin cone
SELECT * FROM <table> WHERE CONTAINS(POINT('ICRS', RAJ2000, DEJ2000),
                                     CIRCLE('ICRS', 59.4274, -48.9114, 0.05)) = 1
```

`python download_data.py --dr1 cone` and `--dr1 full` run these steps and say so if nothing is found.

## Units and conventions

| Quantity | Convention |
|---|---|
| Image pixel value | 1 = 10 nJy; AB zero point 28.9: $m_\mathrm{AB} = 28.9 - 2.5\log_{10} f$ |
| Catalogue fluxes | 10⁻⁸ Jy = 10 nJy (`FLUX_*`, `FLUXERR_*`) |
| AB magnitude | $m_\mathrm{AB} = -2.5\log_{10}(f / 3631\,\mathrm{Jy})$; 10 nJy gives 28.90 |
| Vega to AB | $K_{s,\mathrm{AB}} = K_{s,\mathrm{Vega}} + 1.827$ (VISTA system, González-Fernández et al. 2018) |
| Surface brightness | $\mu = 25.41 - 2.5\log_{10}$(value of a 0.2″ pixel) mag arcsec⁻² |
| Dust | magnitudes are observed; `A_KS` and `EBV_SFD` given, not applied |
| Missing values | NaN in the catalogue and outside the image trim |
| Coordinates | J2000 RA and Dec in degrees, astrometry tied to Gaia DR3 at epoch 2021.9 |
| Tile pixel grid | 0.2″ pixels, rotated 26°–32° from north; projection not stated in the paper |
| Raw-frame WCS | ZPN projection with approximate pointing; refined astrometry was done by the pipeline |
| Times | raw headers: `DATE-OBS`, `MJD-OBS` = exposure start (UTC) |

## Known issues

| Issue | Flagged? | Effect |
|---|---|---|
| Negative sky bowls around stars brighter than $K_{s,\mathrm{Vega}} \simeq 14$ | bit 4 | photometry inside biased low; radius 16″–160″ |
| Cores and spikes of the brightest stars | bit 2 | – |
| IC 2000 (tile 1_5) | bit 8 | hand-drawn mask; two thin streaks in the tile |
| Sky around NGC 1494 (tile 2_4) | no | dark moat and streaks, about 27.5 mag arcsec⁻² |
| Shallow 4′ strips at the top and bottom of each tile | no | 0.1–0.3 mag shallower; use `EDGE_DIST` |
| WCS offset of detectors 13 and 14 | no (images); corrected (catalogue) | −12 to −17 mas, up to −0.1″ in tiles 1_1, 1_2 |
| Correlated noise | – | weight maps and SExtractor errors underestimate aperture noise (×2.6 and ×3.1 at 2″) |
| Saturation | – | unreliable brighter than about 15 AB |
| Tile 3_1 | no | poorest seeing (0.94″), bright star with spikes and a bleed column |
| Tiles 2_1, 3_4 | no | dark streak and column band (2_1); ring pattern and detector-8 offsets (3_4) |
| Detector 4 channel 4 | no | residual banding (about 10% of the original) in every tile |
| Access: DOI | – | not resolving on 14 December 2026 |
| Access: ESO TAP | – | `LIKE` is case-sensitive and `UPPER()` and `ILIKE` are not supported |

A second release is planned with revisited sky subtraction and a joint astrometric solution for detectors 13 and 14.

## How to cite and acknowledge

- Paper: Pannella, M., Nonino, M., Saro, A., et al. 2026, "KEDFS: VISTA/VIRCAM $K_s$-band imaging of the
  Euclid Deep Field South – Data Release 1", [arXiv:2612.00329](https://arxiv.org/abs/2612.00329).
- The paper asks users to cite it and the collection DOI [10.18727/archive/117](https://doi.org/10.18727/archive/117).
- ESO wording for archive products with a DOI
  ([data access policy](https://archive.eso.org/cms/eso-data-access-policy.html)):
  "Based on data obtained from the ESO Science Archive Facility with DOI: https://doi.org/10.18727/archive/117".
- For raw frames: "Based on observations collected at the European Southern Observatory under ESO programme 106.21LU.001."
- VHS practice data: "Based on data obtained from the ESO Science Archive Facility with DOI: https://doi.org/10.18727/archive/57"
  (wording from the `tap_cat` table metadata).

## Official documentation

- DR1 paper: [arXiv:2612.00329v1](https://arxiv.org/html/2612.00329v1); data access in
  [Sect. 5.4](https://arxiv.org/html/2612.00329v1#S5.SS4), columns in [Table 4](https://arxiv.org/html/2612.00329v1#A5.T4).
- ESO programmatic access (TAP services): [archive.eso.org/programmatic](https://archive.eso.org/programmatic/)
- ESO Science Portal: [archive.eso.org/scienceportal](https://archive.eso.org/scienceportal/home)
- ESO data access policy: [archive.eso.org/cms/eso-data-access-policy.html](https://archive.eso.org/cms/eso-data-access-policy.html)
- VISTA telescope: [eso.org](https://www.eso.org/public/teles-instr/paranal-observatory/surveytelescopes/vista/)
- SExtractor flags: [sextractor.readthedocs.io](https://sextractor.readthedocs.io/en/latest/Flagging.html)
- Independent NASIM reduction of two KEDFS regions (images only): [Zenodo 16152699](https://doi.org/10.5281/zenodo.16152699)
