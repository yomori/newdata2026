# Vera C. Rubin Observatory: Data Preview 2 (DP2)

Rubin's 8.4 m telescope and 3.2-gigapixel camera LSSTCam will image the southern sky for ten years in six filters
(u g r i z y). **Data Preview 2** is the first large LSSTCam data set: observations from April 2025 to January 2026, with
deep images and catalogues over about 3,000 deg² ([dp2.lsst.io](https://dp2.lsst.io)). DP2 is **not public**: you need
Rubin data rights and either a NERSC account in the unix group `lsst` (the route used to run these notebooks) or a Rubin
Science Platform account (written from the documentation, untested); the notebooks here are stored without outputs.

Data description page: [DATA.md](DATA.md) (every product and column, access routes, data rights, known issues).

| Notebook | What it does | Runtime | Data |
|---|---|---|---|
| [00 · What data are there?](00_download_and_data_products.ipynb) | Overview of the DP2 products: one deep image, a few rows of the Object catalogue and one light curve. | ~5 s | 2.5 MB |
| [01 · Make a colour picture of a galaxy cluster](01_colour_picture.ipynb) | Combine g, r and i deep images of an SPT cluster into a colour picture, with a slider for the image stretch. | ~5 s | 10 MB |
| [02 · Stars or galaxies?](02_stars_or_galaxies.ipynb) | Separate stars from galaxies with the PSF − cModel magnitude, and use a magnitude slider to see where it fails. | ~5 s | 11 MB |
| [03 · Where do stars sit in a colour–colour plot?](03_stellar_locus.ipynb) | Draw the stellar locus in g − r against r − i and measure how narrow it is. | ~5 s | 11 MB |
| [04 · How faint do the deep images go?](04_number_counts.ipynb) | Count objects per magnitude in six bands and find where the counts turn over. | ~5 s | 11 MB |
| [05 · Do sharper images reach fainter sources?](05_seeing_and_depth.ipynb) | Compare the seeing and the limiting magnitude of many r-band exposures of COSMOS. | ~5 s | 0.1 MB |
| [06 · Are neighbouring pixels independent?](06_pixel_correlations.ipynb) | Measure how the sky noise of a deep image is correlated between nearby pixels. | ~5 s | 1.6 MB |
| [07 · Do stars move?](07_gaia_proper_motions.ipynb) | Match DP2 stars to Gaia DR3 and correct for ten years of proper motion. | ~5 s | 11 MB |
| [08 · Can you see a cluster's red sequence?](08_cluster_red_sequence.ipynb) | Subtract the background galaxies around an SPT cluster and find its red sequence in r − i. | ~5 s | 1 MB |
| [09 · How good are the photometric redshifts?](09_photoz_vs_desi.ipynb) | Compare DP2 photo-z with DESI DR1 spectroscopic redshifts, with a slider for the magnitude limit. | ~5 s | 45 MB |
| [10 · Which galaxies give photo-z methods trouble?](10_photoz_agreement.ipynb) | Rank galaxies by how much the six DP2 photo-z methods disagree. | ~5 s | 1 MB |
| [11 · Find a variable star's period](11_rr_lyrae_period.ipynb) | Find the period of an RR Lyrae star with a periodogram, fold its light curve with a period slider, and compare with Gaia. | ~10 s | 0.1 MB |
| [12 · Can you find a supernova?](12_supernova_search.ipynb) | Select transient candidates from the difference-image detections in EDFS and plot the best light curve. | ~5 s | 9 MB |
| [13 · Can weak visits improve a flux estimate?](13_weighted_flux.ipynb) | Average many noisy measurements of a faint source, and see with a slider how an S/N cut biases the mean. | ~5 s | 0.9 MB |
| [14 · When does a change become a detection?](14_detections_and_forced_flux.ipynb) | Join forced difference fluxes to detections and measure the detected fraction against significance. | ~5 s | 9 MB |

Runtimes are for data already in `data/`; the first run at NERSC reads the DP2 files and takes up to about a minute.

## Getting the data

`python download_data.py` fetches what all notebooks read (~80 MB, into `data/`); `--list` shows the files and `--only NN` limits it to some notebooks.
`python download_data.py --examples` fetches one small example of every DP2 product described in [DATA.md](DATA.md) (~55 MB).
The default `--source nersc` reads the DESC copy at NERSC (unix group `lsst`); `--source rsp` uses the Rubin Science Platform (untested).
