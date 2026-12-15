# newdata2026

**56 Jupyter notebooks across six astronomy datasets.** These exercises assume undergraduate
physics or astronomy and some Python. You can start with any notebook. Run one cell at a time, check the
plot or number it produces, then change a parameter in **Things to try**.

## Pick a short exercise

| Question | Notebook | Data saved |
|---|---|---|
| How large is the Einstein ring around NGC 6505? | [Euclid 06](euclid_q1/06_einstein_radius.ipynb) | 5.4 MB |
| Can two oxygen lines be resolved? | [SPHEREx 04](spherex_dr1/04_line_resolution.ipynb) | 4.2 MB |
| How often do two catalogues match by chance? | [Roman 06](roman/06_chance_matches.ipynb) | 1.4 MB |
| Are neighbouring pixels independent? | [Rubin 06](rubin_dp2/06_pixel_correlations.ipynb) · data rights required | 1.6 MB |
| Can you see the average signal of faint clusters? | [SPT-3G 08](spt3g_edfs/08_cluster_stack.ipynb) | 37.2 MB |
| How many galaxies do we gain by going half a magnitude deeper? | [KEDFS 02](kedfs_dr1/02_magnitude_limit.ipynb) | 0.46 MB |

Every folder has the same three entry points:

* `00_download_and_data_products.ipynb`: a short tour of every data product, with one small example of each.
* `DATA.md`: the data description page, a complete reference for every file, column, flag and access route.
* `download_data.py`: downloads the data. `--list` shows what it would fetch, `--only 00` gets one example of every product,
  and running it with no options gets everything the folder's notebooks use.

Data description pages: [Euclid Q1](euclid_q1/DATA.md) · [SPHEREx DR1](spherex_dr1/DATA.md) · [Roman](roman/DATA.md) ·
[Rubin DP2](rubin_dp2/DATA.md) · [SPT-3G EDF-S](spt3g_edfs/DATA.md) · [KEDFS DR1](kedfs_dr1/DATA.md)

Each folder's README links its notebooks and lists runtimes, file sizes and caveats. The notebooks and `download_data.py`
use the same `helpers.py` to cache files in the folder’s `data/` directory.

## The datasets

| Folder | Dataset | Public? | Notebook topics |
|---|---|---|---|
| [`euclid_q1/`](euclid_q1/README.md) | **Euclid Quick Release 1** (ESA; March 2025; ~63 deg² in three deep fields at about wide-survey depth). Euclid's larger *DR1 Foundation* came out in November 2026; the same tools apply. | yes, no login (IRSA, AWS S3, ESA archive) | 00 data products and access · 01 cutouts and colour images (the NGC 6505 Einstein ring) · 02 photo-z vs spectroscopic redshifts and red-grism spectra · 03 SPT galaxy clusters seen by Euclid · 04–09 blank apertures, image shapes, Einstein radius, colours, neighbours and line flux |
| [`spherex_dr1/`](spherex_dr1/README.md) | **SPHEREx Data Release 1** (NASA; 12 Nov 2026; first year of 0.75–5 µm spectral images of the whole sky, 102 channels, plus an all-sky spectral cube). No source catalogue yet. | yes, no login (IRSA, AWS S3) | 00 data products and access · 01 forced photometry: spectra of a star and a galaxy · 02 photometric redshifts with CIGALE · 03–09 observing times, line resolution, flags, PSF, coverage, cube quality and galaxy spectra |
| [`roman/`](roman/README.md) | **Roman Space Telescope commissioning data** (NASA; launched 2026-08-30; commissioning "prompt" products public in MAST since 2026-12-08). There is no numbered data release ("DR1") yet; survey releases are expected no earlier than late 2027. Also the **OpenUniverse2024** Roman/Rubin simulations. | yes, no login (MAST, AWS S3) | 00 status, data levels, ASDF files, downloads · 01 real catalogue and image in COSMOS · 02 simulated photometry vs truth · 03 GalSim PSF and mock images · 04–09 aperture curves, shapes, chance matches, flux units, counting noise and blending |
| [`rubin_dp2/`](rubin_dp2/README.md) | **Vera C. Rubin Observatory Data Preview 2** (LSSTCam data from April 2025 – January 2026; "Early DP2" with all catalogues and deep coadds since 27 July 2026, full DP2 planned for 15 December 2026). | **no — Rubin data-rights holders only** (Rubin Science Platform account, or NERSC `lsst` group for the DESC copy) | 00 data products, HATS and access routes · 01 star/galaxy separation, stellar locus, depth, Gaia astrometry · 02 DP2 photo-z vs DESI DR1 · 03 difference imaging, transients and RR Lyrae light curves · 04 red sequences of SPT-3G clusters · 05–09 seeing, pixel correlations, weighted fluxes, detections and photo-z agreement |
| [`spt3g_edfs/`](spt3g_edfs/README.md) | **South Pole Telescope (SPT-3G) observations of Euclid Deep Field South** at 95, 150 and 220 GHz. [Release and data products](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_info.html) | yes, no login (NASA LAMBDA) | 00–04 files, footprint, detections, spectra and cluster radii · 05–09 thumbnails, beams, filter scales, stacking and frequency maps |
| [`kedfs_dr1/`](kedfs_dr1/README.md) | **KEDFS** near-infrared source catalogue for Euclid Deep Field South in the Ks band. [DR1 paper](https://arxiv.org/abs/2612.00329) | DR1 not yet in the ESO archive (checked 14 Dec 2026); raw frames public; exercises use the paper's published tables. [Optional local merged catalogue](kedfs_dr1/README.md#using-the-merged-catalogue) | 00 data products and how to get them · 01 clean galaxies · 02 magnitude cuts · 03 completeness · 04 chance matches · 05 unique sources |

**Rubin DP2 is proprietary and this repository is public.** The notebooks in `rubin_dp2/` are therefore committed
*without outputs*, and their text does not quote DP2 measurements. Executed copies are written to
`rubin_dp2/executed/`, which git ignores. Keep these copies private.

## Getting started

**On NERSC (Perlmutter):** open the notebooks in [NERSC Jupyter](https://jupyter.nersc.gov) and choose the kernel
**`Python (newdata2026)`**. The environment lives in `/global/cfs/cdirs/mp107c/yomori/envs/newdata2026` and already
includes CIGALE. If you use it from a terminal, run `export PYTHONNOUSERSITE=1` first so that packages in
`~/.local` do not leak in. To register the kernel for your own account:

```bash
export PYTHONNOUSERSITE=1
/global/cfs/cdirs/mp107c/yomori/envs/newdata2026/bin/python -m ipykernel install --user \
    --name newdata2026 --display-name "Python (newdata2026)" --env PYTHONNOUSERSITE 1
```

**Anywhere else (laptop, other cluster):**

```bash
conda env create -f environment.yml      # or: mamba env create -f environment.yml
conda activate newdata2026
python -m ipykernel install --user --name newdata2026 --display-name "Python (newdata2026)"
./install_cigale.sh                      # only needed for spherex_dr1/02 (CIGALE is not on PyPI)
```

`install_cigale.sh` clones CIGALE v2025.1, applies a one-line fix for recent NumPy versions (`np.trapz` was removed;
`np.trapezoid` is the same function), builds CIGALE's model database (~10–20 min) and installs it.

**Getting the data.** Each notebook downloads what it needs the first time it runs and reuses the files afterwards.
To fetch everything for one folder up front (for example before working offline):

```bash
cd spherex_dr1
python download_data.py --list      # what would be downloaded, and how much
python download_data.py             # download it into ./data
python download_data.py --only 01   # only the data of notebook 01
```

(`rubin_dp2/download_data.py` additionally takes `--source nersc|rsp`; see that folder's README.)

Downloaded data stay out of git: every `data/` folder and common data formats (`*.fits`, `*.asdf`, `*.parquet`, …)
are listed in `.gitignore`.

## Browse the Quarto site

Open `_site/index.html` in a browser to search by topic, select a survey, or switch between
short exercises and longer walkthroughs. The site includes saved public plots and tables.
Rubin pages show the instructions and code only. Choose **View source** on a notebook page
to find the Jupyter file on GitHub.

To build the site from a checkout, install [Quarto](https://quarto.org/docs/download/) and
use Python 3. Run the following command from the repository root.

```bash
quarto render
```

On NERSC, if Quarto cannot open its cache database on the shared filesystem, use
`XDG_CACHE_HOME="$(mktemp -d)" quarto render` to put the cache on local storage.
The build reads the survey guides and saved notebooks without executing any cells.
To read offline, copy the whole `_site/` directory and open its `index.html`. Git ignores the
generated pages and the temporary notebook list.

## Notes

* Archive services occasionally time out or return HTTP 502; the download code retries automatically. If a run
  still fails, run the cell (or `download_data.py`) again — completed files are kept.
* The notebooks were executed on a NERSC login node in December 2026; runtimes in the folder READMEs refer to that.
  Archive layouts and table names do change between releases, so if a query breaks, check the official
  documentation linked at the top of each notebook.
* Please cite the data releases and tools you use (each notebook links the relevant papers and acknowledgement pages).
