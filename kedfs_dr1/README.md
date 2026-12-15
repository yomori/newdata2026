# KEDFS DR1 · Working with the source catalogue

KEDFS measured near-infrared $K_s$ magnitudes in Euclid Deep Field South.
Data description page: [DATA.md](DATA.md)

**Status on 14 December 2026:** the DR1 images and catalogues are announced in the
[paper](https://arxiv.org/abs/2612.00329) but are not yet in the ESO archive, and the
[collection DOI](https://doi.org/10.18727/archive/117) does not resolve. Notebook 00 checks again
each time it runs. The raw telescope frames of the survey are public.

Notebook 00 is a tour of the data products. Notebooks 01–05 are short exercises of four steps each,
built on the paper's published tables. Start anywhere with the
[`newdata2026` kernel](../README.md#getting-started).

| Notebook | What you do | Published input |
|---|---|---|
| [00 · Data products](00_download_and_data_products.ipynb) | Check whether DR1 is public yet. See what each product contains and open the raw frames and the archive services that already work. | §5, Tables 1–4 and the ESO archive |
| [01 · Clean galaxies](01_clean_galaxies.ipynb) | Separate quality cuts from star–galaxy classification. Count clean galaxy candidates and compare the fractions of likely stars and galaxies that pass the quality cuts. | §5.2.3 |
| [02 · Magnitude limits](02_magnitude_limit.ipynb) | Count clean galaxy candidates down to two different magnitude limits. Read the cumulative curve to see how many extra objects the next half magnitude contributes. | Table 2 |
| [03 · Completeness](03_galaxy_counts.ipynb) | Compare KEDFS counts with the deeper COSMOS2020 catalogue. Estimate the magnitudes where the counts reach 80% and 50% of the reference level. | Table 2 |
| [04 · Chance matches](04_chance_matches.ipynb) | Estimate the probability that an unrelated catalogue source falls near a random sky position. Vary the search radius to see how quickly chance matches accumulate. | Table 3 |
| [05 · Unique sources](05_unique_sources.ipynb) | Compare the number of detections in overlapping tiles with the number of unique sources. Use the clean survey area to estimate how crowded the field is. | §5.2.3 and Table 3 |

The exercises 01–05 share one 0.46 MB download, the cached [paper](https://arxiv.org/html/2612.00329v1).
With the file cached, each took about 3–9 seconds on NERSC including kernel startup.
Notebook 00 downloads about 11 MB; it took about 30 seconds with the files cached and about 1 minute on the first run.

## Getting the data

Run these commands from `kedfs_dr1/`. The full description of every product is in [DATA.md](DATA.md).

```bash
python download_data.py --list       # show the files and their sizes, download nothing
python download_data.py              # everything the notebooks use (about 11 MB)
python download_data.py --only 03    # only what notebook 03 needs (the paper)
```

`--only 00` fetches one small example of every product that is public now: the list of raw frames,
the headers and one detector of a raw frame, and a VHS catalogue cone and image cutout for practice.
Use `--force` to download again or `--outdir PATH` to save a separate copy.
The notebooks read from `data/`, which Git ignores.

Once ESO publishes DR1, `--dr1 cone` saves a small piece of the KEDFS catalogue and
`--dr1 full` saves the whole 1.28 GB merged catalogue as `data/KEDFS_DR1_Ks_catalog.fits`.
Until then both print that the release is not available.

## Using the merged catalogue

If `data/KEDFS_DR1_Ks_catalog.fits` is present, notebooks **00, 01, 02 and 05** read the relevant
[DR1 columns](https://arxiv.org/html/2612.00329v1#A5.T4) directly and print which input they used.

* **00** and **01** group sources by `CLEAN` and `STAR_FLAG`.
* **02** selects clean galaxy candidates and bins `MAG_AUTO - A_KS` to correct for Galactic dust.
* **05** sums `N_DET` and compares it with the number of unique rows.

Use the full merged table for these comparisons. A single tile or a cutout covers less sky than
the survey area used in the exercises. **03–04** always use the published statistics.

For DR1 work, cite the [paper](https://arxiv.org/abs/2612.00329) and the collection DOI.
