# KEDFS DR1 notebooks

KEDFS imaged 24.5 deg² of Euclid Deep Field South in the near-infrared $K_s$ band (2.2 µm) with ESO's VISTA telescope.
Its first data release (DR1, [Pannella et al. 2026](https://arxiv.org/abs/2612.00329)) is announced but not yet in the
ESO archive (checked 14 December 2026), so the exercises use the tables published in the paper.
Every product, file and column is described in [DATA.md](DATA.md).

| Notebook | What you do | Runtime | Data |
|---|---|---|---|
| [00 · What data are there?](00_download_and_data_products.ipynb) | Check whether DR1 is public yet, list its products, and look at the survey footprint, the per-tile table and one raw frame. | ~30 s | 10 MB |
| [01 · Which sources enter the clean galaxy sample?](01_clean_galaxies.ipynb) | Use two catalogue flags to count clean galaxy candidates and compare how often stars and galaxies pass the quality cuts. | ~10 s | 0.5 MB |
| [02 · What happens when we go half a magnitude deeper?](02_magnitude_limit.ipynb) | Count the galaxies gained by a fainter magnitude limit, with a slider for the limit. | ~10 s | 0.5 MB |
| [03 · Where do faint galaxies start to go missing?](03_galaxy_counts.ipynb) | Compare KEDFS galaxy counts with a deeper survey to find where 80% and 50% of galaxies are still detected. | ~10 s | 0.5 MB |
| [04 · How often would a random position have a match?](04_chance_matches.ipynb) | Predict the chance of an unrelated source inside a search circle and test it on a mock sky with a radius slider. | ~10 s | 0.5 MB |
| [05 · How many distinct sources are there?](05_unique_sources.ipynb) | Count the repeat detections in overlapping tiles and work out the density of clean sources. | ~10 s | 0.5 MB |

## Getting the data

`python download_data.py` saves what the notebooks use (about 10 MB) in `data/`; `--list` shows the files and `--only NN` fetches one notebook's files.
`python download_data.py --examples` fetches one small example of every public product described in [DATA.md](DATA.md).
Once ESO releases DR1, `python download_data.py --dr1 full` fetches the 1.28 GB merged catalogue, which notebooks 01, 02 and 05 then read.
