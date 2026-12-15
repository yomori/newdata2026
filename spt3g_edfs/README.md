# SPT-3G observations of Euclid Deep Field South

How does a cluster look at millimetre wavelengths? The SPT-3G camera on the South Pole Telescope mapped
this field at 95, 150 and 220 GHz. Start with the two catalogues or go straight to notebook 08 to stack
cluster images. All files are public and available from [NASA LAMBDA](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_get.html).

Data description page: [DATA.md](DATA.md)

## Notebooks

| Notebook | What you do | Cached runtime | Download |
|---|---|---|---|
| [00_download_and_data_products](00_download_and_data_products.ipynb) | Take a short tour of every product in the release, from maps and masks to the two catalogues. Read headers and strips of large files without downloading them whole. | ~20 s | 68 MB |
| [01_euclid_footprint](01_euclid_footprint.ipynb) | Measure the sky area selected by the survey mask. Convert catalogue coordinates to pixel positions and check which sources and clusters fall inside. | ~5–10 s | 0.30 MB |
| [02_detection_thresholds](02_detection_thresholds.ipynb) | Apply a signal-to-noise threshold at 95, 150 and 220 GHz. Compare the number of distinct sources that pass in one, two or all three bands. | ~5–10 s | 0.12 MB |
| [03_spectral_indices](03_spectral_indices.ipynb) | Calculate how quickly flux density changes between 150 and 220 GHz. Compare the slopes you measure with the catalogue’s indicator of dust emission. | ~5–10 s | 0.12 MB |
| [04_cluster_angular_sizes](04_cluster_angular_sizes.ipynb) | Estimate a cluster’s physical radius from its mass and redshift. Convert that radius to an angle and compare clusters of similar mass at different distances. | ~5–10 s | 0.06 MB |
| [05_bright_source_thumbnails](05_bright_source_thumbnails.ipynb) | Follow a catalogue entry to its separate thumbnail file. Compare the same bright source at three frequencies using a common temperature scale. | ~5–10 s | 6.8 MB |
| [06_beam_response](06_beam_response.ipynb) | Read the beam response in each frequency band. Find the angular scale where smoothing by the telescope leaves half the original fluctuation power. | ~5–10 s | 2.5 MB |
| [07_filter_scales](07_filter_scales.ipynb) | Measure the detection significance at the same cluster positions using two filter sizes. Compare the stronger response with the result of the full catalogue search. | ~5–10 s | 50.6 MB |
| [08_cluster_stack](08_cluster_stack.ipynb) | Average small 150 GHz maps centred on cluster candidates. Repeat at shifted positions to check how much of the central signal survives away from clusters. | ~5–10 s | 37.2 MB |
| [09_cluster_frequency_maps](09_cluster_frequency_maps.ipynb) | Measure the mean temperature within one arcminute of a cluster at three frequencies. Look for a change in the strength of the cold spot near 220 GHz. | ~5–10 s | 111.4 MB |

Cached times include kernel startup on NERSC. The first run adds download time. The ten notebooks
share about **193 MB** of files in `data/` (about 218 MB to download). Notebooks 01–04 together need only about 0.3 MB.

## Run one example

Open a notebook in this directory with the `newdata2026` kernel and run from the top.
Each example fetches its own files. For other machines, see the [environment instructions](../README.md#getting-started).
This set uses NumPy, Astropy, Matplotlib and Requests.

To download ahead of time, run these commands from `spt3g_edfs/` as needed. `--only 00` fetches one
example of every product described on the data description page, [DATA.md](DATA.md).

```bash
python download_data.py --list          # files and sizes, counting shared files once
python download_data.py --only 07 08    # two exercises
python download_data.py                 # everything used in 00–09
```

`--outdir PATH` sends files elsewhere. The notebooks use `data/` by default.
`--force` refreshes selected files. Large maps are compressed on disk and take more memory when opened.

## Reading the products

* **Catalogues** give sky coordinates in degrees. In the source table, `s150` is a flux density in mJy
  and `sn150` is its signal-to-noise ratio. In the cluster table, `xi` is the detection significance,
  `theta_core` is the filter radius in arcminutes, and `m500` is in units of $10^{14} M_\odot/h_{70}$.
  Exclude missing masses and redshifts before computing sizes.
* **Sky coordinates** come from each FITS header. The temperature maps used here and the EDF-S mask
  have a ZEA projection. The filtered cluster maps use SFL. Equal array shapes do not imply aligned pixels.
  The EDF-S mask reproduces the SPT catalogue flags. Check actual [Euclid Q1 coverage](../euclid_q1/03_spt_clusters_in_q1.ipynb)
  separately for an optical study.
* **Temperature maps** give CMB temperature fluctuations in µK. Some bright sources were removed from
  the field maps. Look for their separate thumbnails using `thumb`. A cluster selected on the same maps
  can have a noise-biased stacked signal.
* **Beam curves** describe angular smoothing. The archive also provides map transfer functions,
  apodization masks and noise products for more detailed analyses. [DATA.md](DATA.md) describes
  every file, column and known issue.

For the methods and data citation, see [Archipley et al. and the corrigendum](https://arxiv.org/abs/2506.00298),
the [SPT release page](https://pole.uchicago.edu/public/data/edfs25/) and
[NASA LAMBDA’s product notes](https://lambda.gsfc.nasa.gov/product/spt/spt3g_euclid_deep_field_south_info.html).
For the optical view of these clusters, see [Euclid 03](../euclid_q1/03_spt_clusters_in_q1.ipynb)
and [Rubin 04](../rubin_dp2/04_spt_clusters_red_sequence.ipynb) (Rubin data rights required).
