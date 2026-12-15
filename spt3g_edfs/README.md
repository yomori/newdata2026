# SPT-3G observations of Euclid Deep Field South

The SPT-3G camera on the South Pole Telescope mapped 57 deg² around Euclid Deep Field South (EDF-S) at 95, 150 and
220 GHz in late 2024. The public release has temperature maps, a catalogue of 601 compact sources and a catalogue of
217 galaxy-cluster candidates. Notebook 00 shows what is there; each of the others asks one question of the data.

Data description page: [DATA.md](DATA.md)

## Notebooks

| Notebook | What you do | Runtime | Data |
|---|---|---|---|
| [00 · What data are there?](00_download_and_data_products.ipynb) | See the main products: the 150 GHz map and the first rows of the source and cluster catalogues. | ~5 s | 38 MB |
| [01 · Which sources lie inside EDF-S?](01_euclid_footprint.ipynb) | Use the EDF-S mask and the sky coordinates of each source to find which ones lie in the field. | ~5 s | 0.3 MB |
| [02 · How many sources are detected in more than one band?](02_detection_thresholds.ipynb) | Apply a signal-to-noise threshold and count sources detected in one, two or three bands, with a threshold slider. | ~5 s | 0.1 MB |
| [03 · Does a source brighten with frequency?](03_spectral_indices.ipynb) | Compute spectral indices between 150 and 220 GHz and separate dusty galaxies from radio sources. | ~5 s | 0.1 MB |
| [04 · How large does a cluster look on the sky?](04_cluster_angular_sizes.ipynb) | Turn cluster masses and redshifts into radii in Mpc and angles in arcmin. | ~5 s | 0.06 MB |
| [05 · How does a bright source look in three bands?](05_bright_source_thumbnails.ipynb) | Find the thumbnail images of the brightest source and compare them at 95, 150 and 220 GHz. | ~5 s | 6.8 MB |
| [06 · Which angular scales survive the beam?](06_beam_response.ipynb) | Find the angular scale at which the telescope's blur removes half of the power in each band. | ~5 s | 2.5 MB |
| [07 · Which filter size finds a cluster best?](07_filter_scales.ipynb) | Compare the signal-to-noise of strong clusters in maps made with a small and a large filter. | ~5 s | 51 MB |
| [08 · Can you see faint clusters by stacking?](08_cluster_stack.ipynb) | Average the 150 GHz map around 66 clusters and watch a cold spot appear, with a slider for the number averaged. | ~5 s | 37 MB |
| [09 · Does a cluster look cold in every band?](09_cluster_frequency_maps.ipynb) | Measure the cold spot of the strongest cluster at 95, 150 and 220 GHz. | ~5 s | 111 MB |
| [10 · What is the power spectrum of the 150 GHz map?](10_power_spectrum.ipynb) | Fourier-transform a masked map, average the power in rings of multipole and compare the three bands with a dropdown. | ~15 s | 183 MB |
| [11 · Does the corrected power spectrum match the CMB?](11_power_spectrum_vs_cmb.ipynb) | Divide out the beam and the filtering and compare the spectrum with the Planck best-fit CMB model. | ~5 s | 76 MB |

Runtimes are for running all cells with the data already downloaded (NERSC login node, measured); the first run adds the download.

## Getting the data

Each notebook downloads its files into `data/` on first use. To fetch everything at once (about 320 MB), run `python download_data.py`.
Options: `--only 07 08` (some notebooks), `--examples` (one example of every product in DATA.md), `--list` (sizes only), `--outdir`, `--force`.
All files are public on [NASA LAMBDA](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_get.html) (notebook 11 also gets the Planck best-fit spectrum from [IRSA](https://irsa.ipac.caltech.edu/data/Planck/release_3/ancillary-data/)); no account is needed.
