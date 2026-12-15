# SPHEREx DR1 tutorials

SPHEREx is a NASA space telescope that takes a low-resolution spectrum (0.75–5.0 µm, resolving power R ≈ 35–130, 102 spectral channels) of every point on the sky, using linear variable filters on six detectors. Data Release 1 (DR1, released by IRSA on 12 November 2026) contains the first year of calibrated spectral images (all-sky Surveys 1 and 2) and a new all-sky spectral cube. There is no source catalogue yet, so these notebooks show how to get the data and measure spectra and redshifts yourself, with small amounts of data.

Data description page: [DATA.md](DATA.md) (every DR1 product: file names, extensions, columns, flag bits, access routes, units, citation).

## Notebooks

| Notebook | What it does | Runtime (first run / cached) | Data transferred / stored |
|---|---|---|---|
| [00_download_and_data_products.ipynb](00_download_and_data_products.ipynb) | The basics of every DR1 product, each with one small real example and one plot: wide-survey and deep-field spectral images (all six extensions, flags, header, ePSF, wavelength per pixel), IRSA cutouts and byte-range reads, the all-sky cube, its HiPS pictures, the calibration files; sky coverage; archive services (SIA, TAP, DataLink); units; citation | ~2.5 min / ~15 s | ~60 MB / 33 MB |
| [01_forced_photometry_spectrum.ipynb](01_forced_photometry_spectrum.ipynb) | Forced PSF photometry of a star and a galaxy in all ~230 DR1 images of each; spectra from 0.75 to 5 µm; check against 2MASS/WISE and against the galaxy's SDSS redshift (Hα, Paα, Brα, 3.3 µm PAH) | ~4 min / ~1 min | ~280 MB / ~65 MB |
| [02_photoz_with_cigale.ipynb](02_photoz_with_cigale.ipynb) | Aperture photometry of 51 SDSS galaxies in 100 usable channels of the all-sky cube (byte-range read of a strip of one tile); SPHEREx channels added as CIGALE filters; CIGALE photo-z vs SDSS spec-z (NMAD, bias, outliers); best-fit SEDs and redshift likelihood; effect of adding SDSS *ugriz* | ~1.5 min / ~1 min | ~65 MB / ~50 MB (+ ~75 MB CIGALE output in `cigale_run/`) |
| [03_observing_cadence](03_observing_cadence.ipynb) | Group detector records by observation ID to count distinct visits to a star. Plot the gaps to see how observations cluster in time. | ~5–15 s cached | ~0.3 MB / 0.3 MB |
| [04_line_resolution](04_line_resolution.ipynb) | Shift the two [O III] emission lines to a chosen redshift. Compare their separation with the wavelength resolution of the nearest SPHEREx channel. | ~5–15 s cached | ~4.2 MB / 4.2 MB |
| [05_sky_and_flags](05_sky_and_flags.ipynb) | Use pixel flags to exclude sources and subtract a model of zodiacal light. Compare how each step changes the mean and median sky brightness. | ~5–15 s cached | ~4.4 MB / 4.4 MB |
| [06_psf_across_detector](06_psf_across_detector.ipynb) | Measure the fraction of a model point source’s light inside a fixed circle. Map how this fraction changes across a SPHEREx detector. | ~5–15 s cached | ~4.4 MB / 4.4 MB |
| [07_hits_and_scatter](07_hits_and_scatter.ipynb) | Group sky pixels by their number of observations. Compare the spread in brightness with the decrease expected when averaging independent measurements. | ~5–15 s cached | ~3 MB / 2.1 MB |
| [08_cube_quality](08_cube_quality.ipynb) | Inspect all 102 wavelength channels in a strip of the sky cube. Compare the fraction of usable pixels with the background spectrum to identify gaps. | ~5–15 s cached | ~60 MB / 47 MB |
| [09_galaxy_stack](09_galaxy_stack.ipynb) | Split galaxies by optical brightness and compare their median infrared spectra. Track how many galaxies contribute to each wavelength before interpreting the curves. | ~5–15 s cached | ~60 MB / 47 MB |

Runtimes were measured on a NERSC Perlmutter login node; 03–09 give cached times and reuse files from 00–02. Only notebook 02 needs CIGALE.

Each notebook describes its inputs and ends with "What you learned" and "Things to try".

## Getting the data

What each product is and how it is organised: [DATA.md](DATA.md). `python download_data.py --only 00` fetches one small example of every product listed there.

Every notebook downloads what it needs into `data/` (next to the notebooks) and skips files that are already there. To fetch everything first (for example before working offline), run from this directory:

```bash
python download_data.py            # data of all notebooks into ./data (about 145 MB on disk, ~400 MB transferred, ~6 min)
python download_data.py --list     # show what would be downloaded (files and approximate sizes), download nothing
python download_data.py --only 01  # only the files notebook 01 needs (choose from 00–09)
python download_data.py --only 00  # one small example of every DR1 product in DATA.md (~33 MB)
python download_data.py --outdir /path/to/data --force   # another folder; --force downloads again
```

The script and the notebooks use the same download functions (in `helpers.py`), so the file names are identical and the notebooks find what the script fetched (checked on 2026-12-14: a fresh `python download_data.py` produces exactly the files the notebooks read, and notebooks 00, 01 and 03–09 then ran with HTTP access blocked). Downloads are retried automatically when IRSA, S3 or SDSS return errors or time out; if a run still fails, run it again — complete files are kept. CIGALE's own model database (needed by notebook 02) is not data and is not handled by the script: install CIGALE with [`../install_cigale.sh`](../install_cigale.sh).

All data come from public services without login: IRSA (SIA image search, TAP, DataLink, cutout service, catalogues), the public S3 bucket `nasa-irsa-spherex` (read over plain HTTPS), the SDSS SkyServer and the SVO Filter Profile Service.

## How to run

- **NERSC:** open the notebooks in NERSC Jupyter and choose the kernel `newdata2026` (it includes CIGALE).
- **Elsewhere:** `conda env create -f ../environment.yml`, then install CIGALE with `../install_cigale.sh` only if you plan to run 02. Start Jupyter in this directory so that `helpers.py` and `data/` are found.
- Run the notebooks in order the first time (00 explains the data products), although each one also runs on its own.

Files in this directory:
- `helpers.py` — download/retry/byte-range plumbing shared by the notebooks and the script; the science steps are in the notebooks.
- `download_data.py` — the stand-alone downloader described above.
- `data/` (created on first run, not in git) and `cigale_run/` (CIGALE input, configuration and output of notebook 02, not in git).

## Key links

- IRSA SPHEREx page: https://irsa.ipac.caltech.edu/Missions/spherex.html and DR1 overview: https://irsa.ipac.caltech.edu/data/SPHEREx/docs/overview_dr1.html
- SPHEREx Explanatory Supplement (file formats, flags, PSF, calibration): https://irsa.ipac.caltech.edu/data/SPHEREx/docs/SPHEREx_Expsupp.pdf
- SPHEREx Archive User Guide (releases, products, access): https://caltech-ipac.github.io/spherex-archive-documentation/
- Official IRSA tutorials (further reading): https://caltech-ipac.github.io/irsa-tutorials/ (SPHEREx intro, cutouts, PSF, HiPS cube, mosaic, Spectrophotometry Tool)
- SPHEREx Data Explorer and Spectrophotometry Tool (official forced photometry): https://irsa.ipac.caltech.edu/applications/spherex
- CIGALE: https://cigale.lam.fr (source: https://gitlab.lam.fr/cigale/cigale)

## Caveats

- The photometry here is deliberately simple (single-source PSF fit with a flat background on 11 × 11-pixel stamps; aperture photometry on the cube). It ignores neighbours and extended light. For science-grade spectra compare with the official Spectrophotometry Tool.
- In notebook 01 the star's SPHEREx fluxes agree with 2MASS H, Ks and WISE W1, W2 to about 2 %, but are about 8 % lower than 2MASS J. We did not track down the cause (notebook 01 suggests a test on more stars).
- The wavelength of each measurement comes from the approximate WCS-WAVE lookup table in each image (differences from the per-pixel calibration of 1–2 % of the bandwidth, shown in notebook 00).
- The all-sky cube has no variance plane (errors in notebook 02 come from blank apertures); two planes next to the dichroic (detector 3 channel 17, detector 4 channel 1) are empty in DR1; the channels near 1.08 µm contain helium airglow.
- The CIGALE filter curves of the SPHEREx channels are approximations built from the channel table (Gaussian pixel response convolved with the channel's wavelength range). The photo-z test uses 51 bright (r < 17.5), isolated, low-redshift (z < 0.2) SDSS galaxies and a small model grid; it is not representative of fainter galaxies.
- Archive services occasionally fail (HTTP 502, timeouts, empty answers). The code retries; if a service is down, try again later.
