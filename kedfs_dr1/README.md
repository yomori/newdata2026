# KEDFS DR1 · Working with the source catalogue

KEDFS measured near-infrared $K_s$ magnitudes in Euclid Deep Field South.
Each exercise takes four short steps. Start anywhere with the
[`newdata2026` kernel](../README.md#getting-started). All five share one **0.46 MB** download
and run on catalogue statistics alone.

| Notebook | What you do | Published input |
|---|---|---|
| [00 · Unique sources](00_download_and_data_products.ipynb) | Compare the number of detections in overlapping tiles with the number of unique sources. Use the clean survey area to estimate how crowded the field is. | §5.2.3 and Table 3 |
| [01 · Clean galaxies](01_clean_galaxies.ipynb) | Separate quality cuts from star–galaxy classification. Count clean galaxy candidates and compare the fractions of likely stars and galaxies that pass the quality cuts. | §5.2.3 |
| [02 · Magnitude limits](02_magnitude_limit.ipynb) | Count clean galaxy candidates down to two different magnitude limits. Read the cumulative curve to see how many extra objects the next half magnitude contributes. | Table 2 |
| [03 · Completeness](03_galaxy_counts.ipynb) | Compare KEDFS counts with the deeper COSMOS2020 catalogue. Estimate the magnitudes where the counts reach 80% and 50% of the reference level. | Table 2 |
| [04 · Chance matches](04_chance_matches.ipynb) | Estimate the probability that an unrelated catalogue source falls near a random sky position. Vary the search radius to see how quickly chance matches accumulate. | Table 3 |

The first run caches [Pannella et al.](https://arxiv.org/html/2612.00329v1) in `data/`.
The examples use the paper’s measured group totals, magnitude bins and survey areas.
With the file cached, each took about 3–9 seconds on NERSC including kernel startup.

For offline use, run these commands from `kedfs_dr1/` as needed.

```bash
python download_data.py --list     # show the shared input and local catalogue status
python download_data.py            # save the published catalogue statistics
```

Use `--force` to refresh the paper or `--outdir PATH` to save a separate copy.
The notebooks read from `data/`, which Git ignores.

## Using the merged catalogue

If `data/KEDFS_DR1_Ks_catalog.fits` is present, notebooks **00–02** read the relevant
[DR1 columns](https://arxiv.org/html/2612.00329v1#A5.T4) directly and print which input they used.

* **00** sums `N_DET` and compares it with the number of unique rows.
* **01** groups sources by `CLEAN` and `STAR_FLAG`.
* **02** selects clean galaxy candidates and bins `MAG_AUTO - A_KS` to correct for Galactic dust.

Use the full merged table for these comparisons. A single tile or a cutout covers less sky than
the survey area used in the exercises. **03–04** always use the published statistics.

[Section 5.4](https://arxiv.org/html/2612.00329v1#S5.SS4) describes the 1.28 GB catalogue.
On 12 December 2026, the [collection DOI](https://doi.org/10.18727/archive/117) did not resolve and
the [ESO catalogue service](https://archive.eso.org/tap_cat/) did not list KEDFS. The downloader
only fetches the paper. For DR1 work, cite the [paper](https://arxiv.org/abs/2612.00329) and the collection DOI.
