# Nancy Grace Roman Space Telescope

NASA's Roman Space Telescope (launched 2026-08-30) has a 2.4 m mirror and a near-infrared camera with 0.11″ pixels and 8 filters from 0.5 to 2.3 µm.
Its first real data, from commissioning, have been public in MAST since 2026-12-08; there is no numbered data release yet (the surveys start in January 2027).
These notebooks use the real commissioning images and catalogues of the COSMOS field, the OpenUniverse2024 simulation (which comes with the true catalogue) and GalSim's model of the telescope.

Every product, file, column and caveat: [DATA.md](DATA.md).

| Notebook | What it does | Runtime | Data |
|---|---|---|---|
| [00 · What data are there?](00_download_and_data_products.ipynb) | Lists the Roman data products and shows one real image and five rows of its catalogue. | ~5 s | 24 MB |
| [01 · Look at a real Roman image of COSMOS](01_real_image_cosmos.ipynb) | Displays a real F158 mosaic with an adjustable stretch and marks the catalogue sources. | ~5 s | 24 MB |
| [02 · Stars or galaxies?](02_stars_or_galaxies.ipynb) | Separates stars from galaxies by plotting size against magnitude. | ~2 s | 0.8 MB |
| [03 · How faint can one Roman visit go?](03_depth_of_one_visit.ipynb) | Finds the magnitude where the signal-to-noise ratio of one visit drops to 5. | ~2 s | 0.8 MB |
| [04 · How much light fits in a small aperture?](04_curve_of_growth.ipynb) | Compares how the enclosed flux grows with aperture radius for compact and extended sources. | ~2 s | 0.8 MB |
| [05 · What does ellipticity measure?](05_axis_ratios.ipynb) | Tests which ellipticity definition the catalogue uses and plots the galaxy axis ratios. | ~2 s | 0.8 MB |
| [06 · How often can two catalogues match by chance?](06_chance_matches.ipynb) | Matches the F158 and F062 catalogues and shifts one to count chance matches. | ~2 s | 1.4 MB |
| [07 · Can you recover a catalogue flux from pixels?](07_image_to_njy.ipynb) | Sums the pixels around one source, converts MJy/sr to nJy and checks the catalogue flux. | ~3 s | 24 MB |
| [08 · Do Roman positions agree with Gaia?](08_positions_vs_gaia.ipynb) | Moves Gaia stars to the Roman date with their proper motions and compares positions. | ~5 s | 0.8 MB |
| [09 · How sharp is Roman at each wavelength?](09_psf_vs_wavelength.ipynb) | Draws GalSim's Roman PSF in every filter and compares its width with λ/D. | ~10 s | none |
| [10 · How sharp is Roman compared with Euclid and Rubin?](10_roman_euclid_rubin.ipynb) | Draws the same simulated galaxies with Roman, Euclid-like and Rubin-like blur. | ~5 s | none |
| [11 · How does image blur mix neighbouring sources?](11_blending_with_truth.ipynb) | Counts how often neighbours add light to simulated sources as the blur grows. | ~3 s | 42 MB |
| [12 · How many simulated galaxies do we recover?](12_completeness_with_truth.ipynb) | Detects sources in a simulated image and measures the fraction of true objects found. | ~5 s | 42 MB |
| [13 · How close are measured magnitudes to the truth?](13_measured_vs_true_magnitude.ipynb) | Compares aperture magnitudes with true magnitudes for circles of different sizes. | ~5 s | 42 MB |

## Getting the data

* Each notebook downloads what it needs into `data/` on its first run; `python download_data.py` fetches everything at once (about 70 MB; `--list` shows the files, `--only 12` one notebook's data).
* `python download_data.py --examples` fetches one small example of every product described in DATA.md (about 350 MB).
* Use the `newdata2026` kernel (`conda env create -f ../environment.yml`). Runtimes are for a NERSC login node with the data in `data/`; the first run of 00, 01 and 07 reads about 110 MB to cut the image from a 500 MB mosaic.
