# Nancy Grace Roman Space Telescope

NASA's Roman Space Telescope has a 2.4 m mirror and a near-infrared survey camera, the Wide Field Instrument
(18 detectors, 0.11″ pixels, 0.28 deg² field of view, 8 filters from 0.5 to 2.3 µm, plus a grism and a prism).
It will map large parts of the sky with Hubble-like sharpness, for dark energy (weak lensing, galaxy clustering, supernovae),
exoplanets (microlensing towards the Milky Way bulge) and galaxy and star formation.

Data description page: [DATA.md](DATA.md) (every product, its files, columns, flags and access routes).

**Data used here (status as of 2026-12-14)**

* **Roman commissioning data, public in MAST since 2026-12-08.** Roman launched on 2026-08-30; NASA released the first press images on 2026-12-07.
  The public data are *prompt products* (processed visit by visit soon after observation): Level 1–4 imaging products (ramps, calibrated detector images,
  skycell mosaics, Parquet source catalogues) and Level 1–2 spectroscopic products, plus Coronagraph products, with 18 recommended datasets (A–R).
  They can be read without login from MAST and from the public AWS S3 bucket `stpubdata` (folder `roman/public/`).
  **There is no numbered data release ("DR1") yet:** science operations (the surveys) start on 2027-01-01, and uniformly reprocessed survey data releases
  are expected no earlier than late 2027 ([Roman data access FAQ](https://roman-docs.stsci.edu/roman-news-hub/roman-data-access-faq);
  [commissioning datasets](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets)).
  Nothing new since 2026-12-10: the commissioning-datasets page was updated on 2026-12-14 only to add links, and no data release date has been announced.
* **OpenUniverse2024**: a public simulation of matching Roman and Rubin surveys of the same ~70 deg² of sky, with images, coadds and the true catalogues
  of all simulated stars, galaxies and transients ([IRSA](https://irsa.ipac.caltech.edu/data/theory/openuniverse2024/overview.html);
  [OpenUniverse et al. 2025](https://doi.org/10.1093/mnras/staf1833)). Useful because, unlike real data, it comes with the true answer.
* **GalSim's Roman module** (PSF, filters, detector model), installed with GalSim.

## Notebooks

| Notebook | What it does | Runtime* | Data |
|---|---|---|---|
| [00_download_and_data_products](00_download_and_data_products.ipynb) | Quick tour of every product, each with one small read and one plot: release facts, how the levels fit together, file names, MAST access; L1 ramps, guide-window and FACE files; an L2 image of NGC 1316 (arrays, DQ bits, WCS) and its companion files; L4 catalogue and segmentation map; L3 skycell mosaic and its coverage; detector and skycell footprints; grism/prism images; a Coronagraph frame; the OpenUniverse2024 coadds, exposures, truth lists, pointings and input catalogues; units cheat sheet and citation | ~2 min (~40 s cached) | ~135 MB saved, ~160 MB streamed |
| [01_real_catalog_and_image](01_real_catalog_and_image.ipynb) | Real L3 skycell mosaics + L4 catalogues in COSMOS (F062, F158, 2026-11-12): image with sources, colour picture, number counts and depth (S/N = 5 and 10), star/galaxy separation, colour–magnitude diagram, astrometry vs Gaia DR3 (with proper motions), F062 photometry vs Pan-STARRS1 | ~1 min | ~50 MB saved, ~220 MB streamed |
| [02_simulated_photometry_vs_truth](02_simulated_photometry_vs_truth.ipynb) | OpenUniverse2024 coadd block in Y106/J129/H158: units and zero points checked against the truth, `sep` detection and Kron photometry, measured vs true magnitude, completeness, colours, colour image, same sky in the matching Rubin simulation | ~1 min | ~115 MB saved, ~11 MB streamed |
| [03_galsim_roman_psf_and_mock_images](03_galsim_roman_psf_and_mock_images.ipynb) | `galsim.roman`: filter curves, PSF in several filters and on all 18 detectors (FWHM vs wavelength), a mock exposure with sky and noise, a weak-lensing shear and PSF dilution, Roman vs Euclid-like vs Rubin-like resolution | < 1 min | none |
| [04_curve_of_growth](04_curve_of_growth.ipynb) | Measure how the enclosed light grows with aperture radius for compact and extended sources. Compare both curves with the prediction for a point source. | ~5–15 s cached | 0.83 MB |
| [05_axis_ratios](05_axis_ratios.ipynb) | Calculate two common measures of ellipticity from the same axis lengths. Compare each with the Roman catalogue and draw the corresponding ellipses. | ~5–15 s cached | 0.83 MB |
| [06_chance_matches](06_chance_matches.ipynb) | Match optical and infrared detections in COSMOS, then shift one catalogue and repeat. Compare the counts as you widen the search radius. | ~5–15 s cached | 1.4 MB |
| [07_image_to_njy](07_image_to_njy.ipynb) | Measure one isolated source in the F158 mosaic. Convert surface brightness to flux density using the pixel area and check the catalogue value. | ~5–15 s cached | 24 MB saved · ~110 MB transferred |
| [08_counting_statistics](08_counting_statistics.ipynb) | Compare expected and realised electron counts for simulated galaxies. Generate independent Poisson counts at the same fluxes to test the spread of the differences. | ~5–15 s cached | 3.7 MB |
| [09_blending_with_truth](09_blending_with_truth.ipynb) | Use simulated positions and brightnesses to estimate how much light neighbours contribute at each source centre. Repeat with a wider model beam. | ~5–15 s cached | 42 MB |

\*Runtimes measured on a NERSC login node, including first downloads for 00–02. Times for 04–09 use cached files. These exercises reuse products from 00–02.
All downloads go to `data/` next to the notebooks (not tracked by git) and are reused on later runs: about 230 MB when running the notebooks,
about 450 MB with `download_data.py` (which also fetches the full real L2 image of notebook 00). Notebooks 00, 01 and 02 share some files,
but each notebook downloads what it needs, so they can be run in any order.

## Getting the data

What each product is and where it lives: [DATA.md](DATA.md).
Each notebook downloads what it needs into `data/` the first time it runs and reuses the files afterwards.
To get everything in one go (e.g. before working offline), run once from this folder:

```bash
python download_data.py            # all notebooks, into data/  (about 450 MB, ~2 min at NERSC)
python download_data.py --list     # only show what would be downloaded, with approximate sizes
python download_data.py --only 00  # one small example of every data product in DATA.md (about 135 MB)
python download_data.py --only 00 --full-l2   # the same plus the full 215 MB L2 image (notebook 00 then runs offline)
python download_data.py --only 01  # only the data of notebook 01 (choices 00–09)
python download_data.py --outdir /path/to/folder --force   # other folder / download again
```

* The script and the notebooks call the same functions in `helpers.py`, so the file names are identical and the notebooks find the files.
* It skips files that already exist, retries on timeouts and server errors (e.g. HTTP 502), and ends with a summary (files and total MB).
* The full run also downloads the **full real L2 image** (215 MB) that notebook 00 otherwise streams in parts (with `--only 00` add `--full-l2`), and it saves the MAST,
  Gaia and Pan-STARRS query results, so that notebooks 00–02 run offline too (only the cells that list archive folders are skipped without a connection).
* Big files are never downloaded whole when a part is enough: the L1 ramp (550 MB, behind a MAST signed link) is read as its 6.5 kB metadata tree plus 4 MB of pixels,
  segmentation maps and mosaic context arrays as single compressed arrays (~1 MB), and mosaics as 2.2′ cutouts.
* Notebook 03 needs no downloads: GalSim's Roman PSF and filter files are installed together with GalSim.

## How to run

* **NERSC Jupyter:** choose the kernel `newdata2026`. (In a terminal: `export PYTHONNOUSERSITE=1` before using the environment, so that packages in `~/.local` do not interfere.)
* **Elsewhere:** `conda env create -f ../environment.yml`, `conda activate newdata2026`, then start Jupyter in this folder.
  Key packages: `photutils` (07), `scipy` (09), `roman_datamodels` 1.2 (pulls in `asdf`, `gwcs`, `lz4`), `astroquery` ≥ 0.4.12 (Roman support in `MastMissions`; also used for Gaia and Pan-STARRS),
  `galsim` 2.8, `sep`, `astropy`, `s3fs`/`fsspec`, `pyarrow`.
* Everything is read from public endpoints without an account: MAST (`astroquery.mast`), the ESA Gaia archive (`astroquery.gaia`),
  and the public AWS S3 buckets `stpubdata` (real Roman data, prefix `roman/public/`) and `nasa-irsa-simulations` (OpenUniverse2024).

## Key links

* Roman user documentation (STScI): <https://roman-docs.stsci.edu/> — in particular
  [WFI data levels and products](https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products),
  [the Roman archive in MAST](https://roman-docs.stsci.edu/data-handbook/accessing-wfi-data/the-roman-archive-in-mast),
  [commissioning datasets](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets) and
  [commissioning data considerations](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets/commissioning-data-considerations)
* MAST Roman search: <https://mast.stsci.edu/search/ui/#/roman> (commissioning programs are hidden by default: enter the program ID);
  MAST Roman page: <https://archive.stsci.edu/missions-and-data/roman>; Roman Research Nexus (online platform, needs a MyST account): <https://roman.science.stsci.edu>
* Official STScI tutorials: <https://github.com/spacetelescope/roman_notebooks>
* NASA WFI technical page (filters, PSF, depths): <https://science.nasa.gov/mission/roman-space-telescope/wfi-technical/>
* NASA first images (2026-12-07): <https://science.nasa.gov/mission/roman-space-telescope/first-images/>
* OpenUniverse2024 at IRSA: <https://irsa.ipac.caltech.edu/data/theory/openuniverse2024/overview.html>; IRSA tutorials: <https://caltech-ipac.github.io/irsa-tutorials/>
* GalSim Roman module: <https://galsim-developers.github.io/GalSim/_build/html/roman.html>; STScI's official image simulator `romanisim`: <https://github.com/spacetelescope/romanisim>

## Caveats

* **Commissioning data are not science-quality survey data.** They are prompt products made with the calibration available at the time and will be reprocessed
  for the data releases, so numbers can change. Focus, guiding, ice on the detectors (throughput changes of a few %, 10–15 % in F062 and F087) and the alignment
  changed during commissioning; STScI recommends only the 18 curated datasets (A–R) and says they do not represent the full capabilities of the observatory.
  The prompt L4 catalogues were made with detection settings tuned on simulations. Notebook 00 shows some catalogue quirks, and notebook 01 finds an
  F062 offset of about 0.1–0.15 mag with respect to Pan-STARRS1.
* Roman files are **ASDF**, not FITS. L2 images are in DN/s (`meta.photometry.conversion_megajanskys` converts to MJy/sr); L3 mosaics are in MJy/sr; catalogue fluxes are in nJy.
* The real-data bucket holds hundreds of thousands of files per program: search with MAST (`MastMissions`) instead of listing folders.
* Mosaics are ~500 MB and their arrays are compressed as a whole, so even a small cutout requires reading the whole image array (~110 MB); notebook 01 saves 2.2′ cutouts.
* **OpenUniverse2024 is a simulation** based on pre-launch models (GalSim's Roman PSF and detector model). Its coadd pixels are electrons per (0.11″)² per
  139.8 s exposure; the `mag` column of its truth files is **not** an AB magnitude (notebook 02 shows the conversion).
* The `preview` coadds of OpenUniverse2024 (central 20′ × 20′) are uncompressed FITS, so single layers can be read remotely; the single-exposure images (`.fits.gz`, 20–40 MB) and the `full` coadds (`.fits.gz`, ~450 MB each) are gzip-compressed (whole-file downloads only).
* Optional shortcut for LSST DESC members at NERSC (not used by the notebooks): copies of the Roman simulations under
  `/global/cfs/cdirs/lsst/production/roman-desc-sims/Roman_data` and `/global/cfs/cdirs/lsst/shared/external/roman`.
