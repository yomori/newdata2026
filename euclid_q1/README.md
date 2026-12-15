# Euclid Q1 notebooks

[Euclid](https://www.cosmos.esa.int/web/euclid) is an ESA space telescope with a sharp optical camera (VIS) and a near-infrared
camera and spectrograph (NISP). Its Quick Release 1 (Q1, March 2025) covers 63 deg² in three deep fields and is public.
Each notebook below asks one question and answers it with a small piece of Q1 data.

What every product, file and column is: [DATA.md](DATA.md).

| notebook | what it does | runtime | data |
|---|---|---|---|
| [00 · What data are there?](00_download_and_data_products.ipynb) | A first look at a Q1 image, a catalogue and a spectrum. | ~5 s | 8 MB |
| [01 · Make a colour image of an Einstein ring](01_colour_image_einstein_ring.ipynb) | Combine VIS, Y and H images of NGC 6505 into one colour image, with a slider for the brightness stretch. | ~5 s | 16 MB |
| [02 · Which camera gives sharper images, VIS or NISP?](02_vis_vs_nisp_sharpness.ipynb) | Measure the width of five stars in the four Euclid bands. | ~5 s | 0.4 MB |
| [03 · Measure an Einstein ring](03_einstein_radius.ipynb) | Remove the smooth light of NGC 6505 and find the radius of the ring around it. | ~3 s | 5 MB |
| [04 · How elongated is a source?](04_source_shapes.ipynb) | Use the segmentation map to measure the long and short axes of one galaxy. | ~3 s | 1.4 MB |
| [05 · How noisy is a patch of blank sky?](05_blank_apertures.ipynb) | Compare sums of empty sky in boxes with the noise map, with a slider for the box size. | ~3 s | 2.7 MB |
| [06 · How faint can Euclid see?](06_how_faint.ipynb) | Count objects per magnitude and find where the signal-to-noise ratio drops to 10. | ~3 s | 5 MB |
| [07 · How far away are the galaxies in this patch?](07_redshift_distribution.ipynb) | Plot photometric redshifts and look-back times, with a slider for a magnitude limit. | ~3 s | 5 MB |
| [08 · How does galaxy colour change with redshift?](08_colour_and_redshift.ipynb) | Follow the optical to near-infrared colour of galaxies from z = 0 to 2. | ~3 s | 5 MB |
| [09 · Do photo-z agree with spectroscopic redshifts?](09_photoz_vs_specz.ipynb) | Compare Euclid photometric redshifts with OzDES spectroscopic redshifts: bias, scatter and outliers. | ~3 s | 0.7 MB |
| [10 · Where are galaxies crowded together?](10_neighbour_density.ipynb) | Map galaxy density from the distance to the fifth-nearest neighbour. | ~3 s | 5 MB |
| [11 · How much light is in one emission line?](11_line_flux.ipynb) | Find the H-alpha line in a Euclid spectrum with a redshift slider and measure its flux. | ~3 s | 5 MB |
| [12 · What does a galaxy cluster look like to SPT and to Euclid?](12_spt_cluster_images.ipynb) | Show an SPT-3G cluster as a cold spot in the 150 GHz map and as red galaxies in a Euclid colour image. | ~10 s | 74 MB |
| [13 · Do galaxies near an SPT cluster share a redshift?](13_cluster_redshift_peak.ipynb) | Compare the photometric redshifts of galaxies near the cluster with a control region. | ~3 s | 1.3 MB |

Runtimes are for a second run, once the data are in `data/`.

## Getting the data

Each notebook downloads what it needs into `data/` the first time it runs. `python download_data.py` fetches everything the notebooks use (~190 MB) in one go.
Options: `--list` shows files and sizes, `--only 01 12` picks notebooks, `--examples` fetches one small example of every product in DATA.md.
Run the notebooks with the `newdata2026` kernel (on NERSC), or create the environment elsewhere with `conda env create -f ../environment.yml`.
