# Vera C. Rubin Observatory: Data Preview 2 (DP2)

Rubin's 8.4 m Simonyi Survey Telescope and its 3.2-gigapixel camera LSSTCam (0.2″ pixels, 9.6 deg² per image, filters
u g r i z y) will carry out the 10-year Legacy Survey of Space and Time (LSST). **Data Preview 2** is the first large LSSTCam data
set: LSSTCam observations from April 2025 to January 2026, processed with the LSST Science Pipelines v30, with coadded images and
catalogues over about 3,000 deg² and single-epoch catalogues over about 15,000 deg² ([dp2.lsst.io](https://dp2.lsst.io)).
"Early DP2" (EDP2, 27 July 2026) contains all catalogues and the deep coadd images; the full DP2 (planned for 15 December 2026,
[RTN-011](https://rtn-011.lsst.io)) adds visit, difference and template images. These notebooks use EDP2 products (on 14 December 2026
the full DP2 was not yet out, and the NERSC copy held EDP2 only).

Data description page: [DATA.md](DATA.md) (every DP2 product: structure, columns, flags, access routes, units, known issues, citation).

## Before you start: you need data rights

DP2 is **not** anonymously public. From [dp2.lsst.io](https://dp2.lsst.io): *"Only Rubin data rights holders may have an account
in the Rubin Science Platform (RSP) and access to Data Preview 2. All scientists and students in the US and Chile, plus named
members of international in-kind teams, have Rubin data rights."* ([Rubin data policy](https://rubinobservatory.org/for-scientists/data-products/data-policy))

You need **one** of:

1. **A NERSC account in the unix group `lsst`** (LSST DESC members). The notebooks then read the DESC copy of DP2:
   catalogues in HATS format in `/global/cfs/cdirs/lsst/shared/rubin/DP2/HATS/` and the deep coadds in
   `/global/cfs/cdirs/lsst/shared/rubin/rucio/dp2/LSSTCam/runs/DRP/DP2/v30_0_8/DM-55060/deep_coadd_rewrite/20260618T031503Z/deep_coadd/`
   (plain FITS files, readable with astropy; no LSST software needed). **This is the route the notebooks were executed with.**
2. **A Rubin Science Platform account** (https://data.lsst.cloud). Catalogues come from the RSP TAP service and image cutouts
   from the SODA service, authenticated with a personal access token (scopes `read:tap`, `read:image`), which the code reads from
   the environment variable `RSP_TOKEN` or the file `~/.rsp-token`. Never write a token into a notebook. The photo-z table is
   served only as HATS files, so notebooks 02, 04 and 09 need the RSP **Notebook Aspect** (`/rubin/lsdb_data`) for it.
   **This route was written from the official DP2 documentation and API tutorials 102.1–102.3, but has not been tested**
   (we had no RSP token).

Every notebook starts with a **"Where are you running?"** cell: set `SOURCE = "nersc"` or `SOURCE = "rsp"`.

## Why the notebooks on GitHub have no outputs

This repository is public and DP2 is proprietary. The notebooks committed here are therefore stored **without any outputs**
(no images, tables or numbers from DP2), and their text describes what you *should* see rather than quoting DP2 measurements
(numbers from official Rubin documents are quoted with links). Run them yourself to see the results.

* Executed copies (with outputs) live **only on NERSC**, in `rubin_dp2/executed/` next to these notebooks (git-ignored). On NERSC
  this folder and `data/` inherit the permissions of the repository folder (group-readable); restrict them (`chmod -R go-rwx`) if
  that group includes people without Rubin data rights. Do not copy them to public places.
* Before committing, strip outputs: `jupyter nbconvert --clear-output --inplace rubin_dp2/*.ipynb`.

## Notebooks

| Notebook | What it does | Runtime* | Data |
|---|---|---|---|
| [00_download_and_data_products](00_download_and_data_products.ipynb) | Short tour of every DP2 product, one small example and one plot each: footprint, sky map (tracts, patches, cells), access routes; Object, Source, ForcedSource, DiaObject/DiaSource/ForcedSourceOnDiaObject, SSObject/SSSource (+ MPC tables), ShearObject, IsolatedStarStellarMotions, photo-z, Visit, VisitDetector, visit_summary, coadd metadata; deep coadd file (HDUs, mask bits, colour image), full-DP2 images; survey property maps, deblender models, passbands; units cheat sheet, citation | ~1 min | 51 MB |
| [01_objects_colors_and_stars](01_objects_colors_and_stars.ipynb) | 12′ COSMOS cone: flags and dust correction, star/galaxy separation (extendedness, PSF − cModel), stellar locus in g−r vs r−i, number counts and 5σ depth per band (vs the DP2 docs), Gaia DR3 astrometry with proper motions | < 1 min | 12 MB |
| [02_photoz_vs_specz](02_photoz_vs_specz.ipynb) | DP2 photo-z (6 methods) vs public DESI DR1 redshifts in COSMOS: matching, bias / σ_NMAD / outlier fraction computed in code, dependence on magnitude, 68 % interval coverage, n(z); why this test is not independent of the photo-z training | < 1 min | 46 MB |
| [03_light_curves](03_light_curves.ipynb) | Difference imaging and the DIA tables; DiaObjects in EDFS; transient (supernova) candidates with forced difference light curves and host-galaxy cutouts; Gaia DR3 RR Lyrae: six-band DP2 light curve, multi-band Lomb–Scargle period vs Gaia, folded light curve | 1–2 min | 16 MB |
| [04_spt_clusters_red_sequence](04_spt_clusters_red_sequence.ipynb) | SPT-3G EDFS clusters (public, NASA LAMBDA): DP2 colour images, background-subtracted red sequence in r−i vs i, photo-z of red-sequence galaxies vs the SPT redshift | < 1 min | 32 MB |
| [05_seeing_and_depth](05_seeing_and_depth.ipynb) | Compare stellar image widths and limiting magnitudes across equal-length visits to COSMOS. Repeat the comparison on darker nights to investigate the role of sky brightness. | ~5–15 s cached | 0.14 MB |
| [06_pixel_correlations](06_pixel_correlations.ipynb) | Select unflagged sky pixels in a deep r-band image. Measure how strongly their brightness fluctuations are related at different horizontal and vertical separations. | ~5–15 s cached | 1.6 MB |
| [07_weighted_flux](07_weighted_flux.ipynb) | Combine repeated flux measurements of a faint source, giving more weight to precise visits. Check how a signal-to-noise threshold changes the mean. | ~5–15 s cached | 0.9 MB |
| [08_detections_and_forced_flux](08_detections_and_forced_flux.ipynb) | Join detections and measurements at fixed positions using both object and visit IDs. Measure how often a change in brightness produces a reported detection. | ~5–15 s cached | 9.1 MB |
| [09_photoz_agreement](09_photoz_agreement.ipynb) | Compare six photometric redshift estimates for each COSMOS galaxy. Rank the disagreements and inspect which methods differ most. Requires HATS access. | ~5–15 s cached | 1 MB |

\*00–04 give first-run times at NERSC. The shorter exercises 05–09 give cached times and reuse files from 00 and 03.
All files go to `data/` next to the notebooks (git-ignored), about 160 MB in total. Each notebook fetches what it needs, so they
can be run in any order; 00 is the introduction.

Comparison data are public: Gaia DR3 (ESA archive via `astroquery`), DESI DR1 (`redrock` files, from the public DESI folder at NERSC
or https://data.desi.lbl.gov), the SPT-3G EDFS cluster catalogue (NASA LAMBDA), and the Rubin schema descriptions (GitHub
`lsst/sdm_schemas`). No ACT data are used.

## Getting the data in one go

What each product is and where it lives: [DATA.md](DATA.md).

```bash
python download_data.py --list                       # what would be downloaded (DP2 vs public files, sizes)
python download_data.py --only 00                    # one small example of every DP2 product (~50 MB)
python download_data.py                              # everything from NERSC (default --source nersc), ~2.5 min
python download_data.py --source rsp --only 00 01    # via the RSP (token needed; untested)
python download_data.py --outdir /path --force       # other folder / download again
```

At NERSC, `--only 00` reports three products as "skipped": the TAP-only tables `mpc_orbits` and `CoaddPatches`, and visit images
(full DP2 only). With `--source rsp` the script tries them (untested).

The script calls the same `helpers.py` functions with the same arguments as the notebooks, so the file names (and columns) are
identical. At NERSC it cuts small cones out of the HATS catalogues and small cutouts out of the deep coadds; it never copies whole
DP2 files (e.g. it reads 11 columns of the 1.3 GB `visit_detector.parquet`).

## How to run

* **NERSC Jupyter** (https://jupyter.nersc.gov): kernel `newdata2026`. In a terminal, `export PYTHONNOUSERSITE=1` first.
* **Execute a copy with outputs** (keeps the committed notebook clean):
  ```bash
  cd rubin_dp2
  jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=1800 \
      --ExecutePreprocessor.kernel_name=newdata2026 --output-dir executed 00_download_and_data_products.ipynb
  ```
* **Elsewhere / on the RSP:** `conda env create -f ../environment.yml`, then `pip install lsdb healsparse` (see `EXTRA_PACKAGES.txt`). Inside
  the RSP Notebook Aspect, `lsdb`, `pyvo` and the token are already available.
* Key packages: `lsdb` 0.12 (HATS reader, with `hats` and `nested-pandas`), `healsparse` (survey property maps), `pyvo`
  (TAP/SIA/SODA), `astropy` (FITS, WCS, Lomb–Scargle), `astroquery` (Gaia), `healpy`, `pandas`/`pyarrow`.

## Files

* `helpers.py`: data access for both routes (lsdb cone searches, flattening of nested light curves, deep-coadd cutouts, TAP/SODA,
  Gaia, DESI, SPT), with caching in `data/`. The science steps stay in the notebooks.
* `download_data.py`: fetches everything the notebooks need (`--list`, `--only`, `--source`, `--outdir`, `--force`).
* `EXTRA_PACKAGES.txt`: packages added to the shared environment (`lsdb`, `healsparse` and their dependencies).
* `DATA.md`: the data description page (reference for every DP2 product).
* `executed/` (NERSC only, git-ignored): executed copies with outputs. `data/` (git-ignored): downloaded files.

## Key links

* DP2 documentation: https://dp2.lsst.io (products, [known issues](https://dp2.lsst.io/overview/known_issues.html),
  [observations and depths](https://dp2.lsst.io/overview/observations.html), [data access](https://dp2.lsst.io/access/index.html))
* Release plan and schedule: [RTN-011](https://rtn-011.lsst.io); DP2 photo-z: [RTN-124](https://rtn-124.lsst.io)
* Official tutorials (RSP): [dp2.lsst.io/tutorials](https://dp2.lsst.io/tutorials/index.html), source at
  [github.com/lsst/tutorial-notebooks](https://github.com/lsst/tutorial-notebooks); API (outside the RSP): tutorials 102.1–102.3
* LSDB and HATS: https://docs.lsdb.io, [LSDB DP2 tutorial](https://docs.lsdb.io/en/latest/tutorials/pre_executed/rubin_dp2.html)
* Column descriptions: https://sdm-schemas.lsst.io/dp2.html
* Getting an RSP account: https://rsp.lsst.io

## Caveats

* The **RSP route is untested** (no token available when the notebooks were written); the NERSC route was run end to end.
* EDP2 has deep coadds only; visit, difference and template **images** are not used (their measurements are in the catalogues).
  Notebook 00 shows untested RSP code for them, to use after the full DP2 release.
* The photo-z were trained on spectroscopic samples that include DESI DR1, so notebook 02 is a consistency check, not an
  independent validation ([RTN-124](https://rtn-124.lsst.io)). The technote calls the photo-z provisional.
* Known DP2 issues that matter here ([known issues page](https://dp2.lsst.io/overview/known_issues.html)): small offsets from the
  AB system (about 0.07 mag in u, ≤ 0.02 mag elsewhere; not corrected here), a wrong reference band for some blended objects
  (affects forced photometry; `refBand = 'i'` objects are safe), an early DIA `reliability` model, and `inputCount` being wrong.
* The DP2 data were taken during commissioning: depth, seeing and cadence vary strongly between fields and are not representative
  of the LSST.
