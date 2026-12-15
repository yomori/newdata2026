# SPHEREx DR1 notebooks

SPHEREx is a NASA space telescope that measures a low-resolution spectrum (0.75–5 µm, 102 channels) of every point on the sky.
Data Release 1 (DR1, public since 12 November 2026) holds the first year of calibrated spectral images and an all-sky spectral cube, but no source catalogue yet.
Each notebook below answers one question with a small piece of the data; start with 00.

Every DR1 product, file, column and flag is described in [DATA.md](DATA.md).

## Notebooks

| Notebook | What it does | Runtime | Data |
|---|---|---|---|
| [00 · What data are there?](00_download_and_data_products.ipynb) | Lists the DR1 products, then shows one spectral image with the wavelength of each pixel, the all-sky cube at one wavelength and a star's spectrum from the cube. | ~50 s first run, ~10 s after | 11 MB |
| [01 · How often was one star observed?](01_observing_cadence.ipynb) | Groups the archive's image list by observation to build a timeline of visits to one star. | ~10 s | 0.3 MB |
| [02 · Could two emission lines be separated?](02_line_resolution.ipynb) | Compares the separation of the redshifted [O III] doublet with the resolving power of the SPHEREx channels. | ~10 s | 4 MB |
| [03 · Which pixels should define the sky?](03_sky_and_flags.ipynb) | Uses quality flags and the zodiacal-light model to measure the sky level in one image. | ~10 s | 4 MB |
| [04 · Does more coverage reduce scatter?](04_hits_and_scatter.ipynb) | Tests whether cube pixels with more observations scatter less, as 1/√N predicts. | ~10 s | 2 MB |
| [05 · Which channels have usable sky pixels?](05_cube_quality.ipynb) | Counts good pixels and measures the sky in all 102 cube channels, with a slider that steps through a selection of them. | ~30 s first run, ~10 s after | 47 MB |
| [06 · Does a point source look the same everywhere?](06_psf_across_detector.ipynb) | Maps how concentrated the PSF models are across one detector. | ~10 s | 4 MB |
| [07 · How bright is a star in one image?](07_psf_fit_one_image.ipynb) | Fits a PSF plus background to one star in one image and converts the result to mJy. | ~10 s | 4 MB |
| [08 · What does a star's spectrum look like?](08_star_spectrum.ipynb) | Forced photometry of one star in all ~230 of its images, averaged into a spectrum and checked against 2MASS and WISE. | ~2.5 min first run, ~30 s after | 45 MB |
| [09 · Which emission lines does a galaxy show at its redshift?](09_galaxy_emission_lines.ipynb) | Measures a star-forming galaxy's spectrum and marks its emission lines, with a redshift slider. | ~2 min first run, ~30 s after | 45 MB |
| [10 · Do optically bright galaxies also look bright in the infrared?](10_galaxy_stack.ipynb) | Compares the median cube spectra of optically brighter and fainter SDSS galaxies. | ~30 s first run, ~10 s after | 47 MB |
| [11 · How faint a source can one cube channel detect?](11_cube_depth.ipynb) | Measures the noise in empty apertures and turns it into a 5σ depth for every channel. | ~40 s first run, ~15 s after | 47 MB |
| [12 · Can SPHEREx alone tell a galaxy's redshift?](12_photoz_with_cigale.ipynb) | Fits the cube spectra of 51 SDSS galaxies with CIGALE (in the `newdata2026` kernel) and compares photometric with spectroscopic redshifts. | ~1 min | 52 MB |

## Getting the data

Each notebook downloads what it needs into `data/` the first time it runs. To fetch everything first, run `python download_data.py` (about 125 MB on disk, ~350 MB transferred, about 4 minutes).
`python download_data.py --list` shows the files, `--only 08` fetches one notebook's files, and `--examples` saves one small example of every product in [DATA.md](DATA.md).
