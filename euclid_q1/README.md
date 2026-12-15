# Euclid Q1 notebooks

[Euclid](https://www.cosmos.esa.int/web/euclid) is an ESA space telescope (launched July 2023) that images
the sky in one sharp optical band (VIS, 0.1″ pixels) and three near-infrared bands (NISP Y, J, H, 0.3″ pixels), and takes slitless
near-infrared spectra of every object. **Quick Release 1 (Q1)**, public since 19 March 2025, covers 63 deg² in the three Euclid Deep
Fields (North, South, Fornax; one pass, about the depth of the Euclid Wide Survey) plus a small field in the dark cloud LDN 1641.
It contains image mosaics, catalogues of about 30 million objects with photometric redshifts, spectroscopic redshifts and 1D spectra.
These notebooks show an undergraduate who has never used the data how to get small pieces of it and do something useful with them.

Data description page: [DATA.md](DATA.md) (every product, file name, column, flag bit and access route in one place).

## Notebooks

| notebook | what it does | runtime (first run / cached) | data |
|---|---|---|---|
| [00_download_and_data_products](00_download_and_data_products.ipynb) | A short tour of every Q1 data product: coverage and tiles, the S3 bucket, MER mosaics with RMS, flag, background, PSF and segmentation maps, the MER, PHZ and SPE catalogues, 1D and 2D spectra, single VIS/NISP exposures, raw frames, VMPZ HEALPix masks and IRSA's HATS catalogue; for each, one small read, one plot and one gotcha; access routes and a units cheat sheet | about 10 min / 20 s | 30 MB |
| [01_cutouts_and_color_images](01_cutouts_and_color_images.ipynb) | The Einstein ring in NGC 6505 in four bands; PSF width VIS vs NISP measured on stars; a native-pixel NISP exposure read from the cloud and reprojected; unsharp masking; colour images; catalogue overlay | 1.2 min / 15 s | 22 MB |
| [02_photoz_and_spectra](02_photoz_and_spectra.ipynb) | Number counts and depth; n(z) from photo-z; photo-z tested against OzDES spectroscopic redshifts (bias, NMAD, outliers); reliability of Q1 Euclid spectroscopic redshifts; H-alpha emitters and their red-grism spectra | 1.7 min / 10 s | 6 MB |
| [03_spt_clusters_in_q1](03_spt_clusters_in_q1.ipynb) | The SZ effect; all public SPT cluster catalogues tested against the Q1 footprint; three SPT-3G clusters in EDF-South in the SPT-3G 150 GHz map and in Euclid colour images; photo-z peaks against a control field; red sequences | 2 min / 20 s | 152 MB |
| [04_blank_apertures](04_blank_apertures.ipynb) | Add up the light in empty patches of the Hubble Ultra Deep Field. Compare the scatter with the noise predicted by Euclid’s optical camera. | ~5–15 s cached | 2.7 MB |
| [05_source_shapes](05_source_shapes.ipynb) | Use the pixels assigned to one detection to measure its long and short axes. Overlay the axes on the image to check the shape. | ~5–15 s cached | 1.4 MB |
| [06_einstein_radius](06_einstein_radius.ipynb) | Subtract the smooth light of NGC 6505 and look for a peak in concentric rings. Check whether the measured radius follows the lensed arcs. | ~5–15 s cached | 5.4 MB |
| [07_colour_and_redshift](07_colour_and_redshift.ipynb) | Calculate an optical–infrared colour for galaxies in Fornax. Follow the median colour with redshift and see how much individual galaxies vary around it. | ~5–15 s cached | 4.7 MB |
| [08_neighbour_density](08_neighbour_density.ipynb) | Estimate local galaxy density from the distance to the fifth neighbour. Exclude incomplete search circles at the edge before mapping crowded regions. | ~5–15 s cached | 4.7 MB |
| [09_line_flux](09_line_flux.ipynb) | Use a galaxy’s redshift to locate a possible Hα line. Estimate the underlying spectrum on both sides and integrate the excess light. | ~5–15 s cached | 5.1 MB |

Runtimes were measured on a NERSC login node (first run with downloads / later runs with cached data). Notebooks 04–09 use small subsets of the earlier downloads and list cached times only. All ten include saved outputs.

## Getting the data

What each product is, its file names, columns and flag bits: [DATA.md](DATA.md).

Each notebook downloads what it needs into `data/` (next to the notebooks) the first time it runs and reuses the files afterwards.
To get everything first and then work offline, run once:

```bash
python download_data.py            # all notebooks, about 210 MB into data/
python download_data.py --list     # show the files and approximate sizes, download nothing
python download_data.py --only 00 02           # only the files for some notebooks (00 = one small example of every product)
python download_data.py --outdir /some/folder  # somewhere else (the notebooks read data/ next to them)
python download_data.py --force    # delete the files of the chosen notebooks and download them again
```

The script calls the same functions (in `helpers.py`) as the notebooks, so file names are identical. Existing files are skipped,
network errors are retried, and catalogue query results are saved as `.ecsv` tables, so the notebooks can read them offline.
A full run takes up to about half an hour, depending on how busy the archives are (notebook 00 alone about 10 minutes).
`data/` is not tracked by git.

## How to run

* **NERSC:** open the notebooks in NERSC Jupyter and choose the kernel `newdata2026`.
* **Elsewhere:** `conda env create -f ../environment.yml`, activate it, and start `jupyter lab` in this folder.
  The notebooks need `numpy astropy astroquery pyvo s3fs fsspec healpy reproject scipy matplotlib pandas requests`.
* Run notebook 00 first if you are new to the data; the others do not depend on it.

## Key links

* ESA Q1 pages: [overview](https://www.cosmos.esa.int/web/euclid/euclid-q1-overview), [data access](https://www.cosmos.esa.int/web/euclid/q1-data),
  [tutorials](https://www.cosmos.esa.int/web/euclid/q1-tutorials-help)
* Q1 documentation: [data product description and explanatory supplement](https://euclid.esac.esa.int/dr/q1/)
  (including the [known issues](https://euclid.esac.esa.int/dr/q1/expsup/Ch15.S2.html))
* IRSA: [Q1 overview](https://irsa.ipac.caltech.edu/data/Euclid/docs/overview_q1.html), [official Euclid notebooks](https://caltech-ipac.github.io/irsa-tutorials/euclid)
* Q1 release paper: [Euclid Collaboration: Aussel et al., arXiv:2503.15302](https://arxiv.org/abs/2503.15302)
* SPT data on NASA LAMBDA: [SPT-3G EDF-South release](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_info.html)

## Caveats

* **Q1 versus DR1.** ESA released "DR1-Foundation" (about 1,900 deg²) on 12 November 2026, and IRSA already serves its tables
  (`euclid_dr1_*`). The official IRSA tutorials now use DR1. These notebooks use Q1 (`euclid_q1_*` tables, collection
  `euclid_DpdMerBksMosaic`); the same code works for DR1 with the DR1 table and collection names. Do not mix Q1 and DR1 fluxes.
* **Archive services** (IRSA TAP/SIA/cutouts, VizieR, ESA) are sometimes slow or down; the helpers retry a few times. At the time of
  writing the main CDS VizieR server returned errors, so the helpers fall back to the CfA mirror.
* **Q1 spectroscopic redshifts** are unreliable for most objects (one pass of slitless spectroscopy); notebook 02 shows this against
  OzDES. Use strict cuts and look at the spectra.
* **Coverage maps.** The MOC published with the CDS HiPS maps of the Q1 VIS mosaics covers 67 deg², slightly more than the official
  63.1 deg² because it follows the image edges. The `q1/MOC/euclid_q1.moc.fits` file in the S3 bucket covers 89 deg², so do not use it for
  areas; notebooks 00 and 03 use the CDS MOC for the footprint.
* **Catalogue issues** are documented in the [MER release notes](https://euclid.esac.esa.int/dr/q1/expsup/Ch15.S2.SS3.html); for example,
  big bright galaxies such as NGC 6505 have unreliable model fits, and some DECam fluxes of bright cluster galaxies were affected by pixel flags.
* IRSA TAP uploads only accept numeric columns (text columns give a server error).
* Data licence: Euclid Q1 data are CC BY-NC 3.0 IGO; cite the Q1 DOI [10.57780/esa-2853f3b](https://doi.org/10.57780/esa-2853f3b).
  No ACT data are used anywhere.
