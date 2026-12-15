# newdata2026

**74 short Jupyter notebooks for six new astronomy datasets**, for people trying data analysis for the first time.
Every folder starts with `00`, a plain overview of what data are there. Every other notebook asks one question and
answers it in a few short steps, with one figure (some have a slider to drag). Start anywhere, run one cell at a
time, then try the changes suggested at the end.

## Pick an exercise

| Question | Notebook |
|---|---|
| How large is the Einstein ring around NGC 6505? | [Euclid 03](euclid_q1/03_einstein_radius.ipynb) |
| Which emission lines does a galaxy show at its redshift? | [SPHEREx 09](spherex_dr1/09_galaxy_emission_lines.ipynb) |
| How often do two catalogues match by chance? | [Roman 06](roman/06_chance_matches.ipynb) |
| Find a variable star's period | [Rubin 11](rubin_dp2/11_rr_lyrae_period.ipynb) · data rights required |
| What is the power spectrum of the 150 GHz map? | [SPT-3G 10](spt3g_edfs/10_power_spectrum.ipynb) |
| How many galaxies do we gain by going half a magnitude deeper? | [KEDFS 02](kedfs_dr1/02_magnitude_limit.ipynb) |

Every folder has the same three entry points:

* `00_download_and_data_products.ipynb`: what data are there, and a first look at them.
* `DATA.md`: the data description page, a complete reference for every file, column, flag and access route.
* `download_data.py`: downloads the data. `--list` shows what it would fetch, no option gets everything the folder's
  notebooks use, and `--examples` gets one small example of every product described in `DATA.md`.

Data description pages: [Euclid Q1](euclid_q1/DATA.md) · [SPHEREx DR1](spherex_dr1/DATA.md) · [Roman](roman/DATA.md) ·
[Rubin DP2](rubin_dp2/DATA.md) · [SPT-3G EDF-S](spt3g_edfs/DATA.md) · [KEDFS DR1](kedfs_dr1/DATA.md)

## The datasets

| Folder | Dataset | Public? | Notebooks |
|---|---|---|---|
| [`euclid_q1/`](euclid_q1/README.md) | **Euclid Quick Release 1** (ESA; March 2025; ~63 deg² in three deep fields). | yes, no login | 14: colour images, sharpness, an Einstein ring, depth, photometric redshifts, emission lines, SPT clusters |
| [`spherex_dr1/`](spherex_dr1/README.md) | **SPHEREx Data Release 1** (NASA; 12 Nov 2026; 0.75–5 µm spectral images of the whole sky and an all-sky spectral cube). | yes, no login | 13: observing pattern, sky and flags, spectra of a star and a galaxy, depth, redshifts with CIGALE |
| [`roman/`](roman/README.md) | **Roman Space Telescope commissioning data** (NASA; public in MAST since 8 Dec 2026; no numbered data release yet) and the **OpenUniverse2024** simulations. | yes, no login | 14: a first image, stars vs galaxies, depth, Gaia astrometry, sharpness, blending, simulated recovery |
| [`rubin_dp2/`](rubin_dp2/README.md) | **Vera C. Rubin Observatory Data Preview 2** (LSSTCam, April 2025 – January 2026). | **no: Rubin data-rights holders only** | 15: colour pictures, stars vs galaxies, depth, proper motions, photometric redshifts, variable stars, supernovae |
| [`spt3g_edfs/`](spt3g_edfs/README.md) | **SPT-3G observations of Euclid Deep Field South** at 95, 150 and 220 GHz ([NASA LAMBDA](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_info.html)). | yes, no login | 12: sources and clusters, beams, filters, stacking, power spectra |
| [`kedfs_dr1/`](kedfs_dr1/README.md) | **KEDFS** Ks-band survey of Euclid Deep Field South ([DR1 paper](https://arxiv.org/abs/2612.00329)). | DR1 not yet in the ESO archive (14 Dec 2026); [merged catalogue details](kedfs_dr1/DATA.md#merged-catalogue) | 6: clean samples, depth, completeness, chance matches |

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
./install_cigale.sh                      # only needed for spherex_dr1/12 (CIGALE is not on PyPI)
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
Rubin pages show the instructions and code only. Choose **Download notebook** on a notebook page
to save the Jupyter file, or **View source** to find it on GitHub.

To build the site from a checkout, install [Quarto](https://quarto.org/docs/download/) and
use Python 3. Run the following command from the repository root.

```bash
./render.sh
```

The script runs `quarto render` with the cache on local storage, which avoids cache-database
errors on NERSC's shared filesystem. The build reads the survey guides and saved notebooks
without executing any cells, and copies every notebook, with its folder's `helpers.py` and
`download_data.py`, into `_site/`. The script then zips the site as `newdata2026-site.zip`.
To read offline, unzip it and open `newdata2026/index.html`. Git ignores the generated pages,
the zip and the temporary notebook list.

## Notes

* Archive services occasionally time out or return HTTP 502; the download code retries automatically. If a run
  still fails, run the cell (or `download_data.py`) again — completed files are kept.
* The notebooks were executed on a NERSC login node in December 2026; runtimes in the folder READMEs refer to that.
  Archive layouts and table names do change between releases, so if a query breaks, check the official
  documentation linked at the top of each notebook.
* Please cite the data releases and tools you use (each notebook links the relevant papers and acknowledgement pages).
* Figures use `newdata2026.mplstyle` (LaTeX-style Computer Modern fonts, no LaTeX installation needed) and are saved
  as SVG (vector graphics), so lines and text stay sharp at any zoom. Images and very dense scatter plots inside a
  figure are stored as 200-dpi pictures to keep the files small.
* Sliders are drawn in advance (`helpers.slider`), so they work in Jupyter, VS Code and on the website without a
  running kernel or any extension; GitHub shows the starting picture.
