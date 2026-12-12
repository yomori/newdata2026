"""Small public SPT-3G EDF-S downloads from NASA LAMBDA, cached next to the notebooks."""
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep

import requests

DATA_DIR = Path(__file__).resolve().parent / "data"
BASE = "https://lambda.gsfc.nasa.gov/data/suborbital/SPT/spt_3g_euclid/"
# Short names, archive filenames and approximate compressed sizes in decimal MB.
PRODUCTS = {
    "sources": ("spt3g_edfs_emissive_source_catalog_A25.fits", 0.115),
    "clusters": ("spt3g_edfs_cluster_catalog_A25.fits", 0.060),
    "mask": ("pixel_mask_edfs_ZEA.fits.gz", 0.121),
    "thumbs": ("bright_source_thumbnail_maps.fits.gz", 6.68),
    "beams": ("beams_B_ell_95_150_220GHz.txt", 2.50),
    "sn05": ("cluster_snmap_SFL_thetacore_0p5.fits.gz", 25.38),
    "sn15": ("cluster_snmap_SFL_thetacore_1p5.fits.gz", 25.15),
    "T95": ("coadd_map_ZEA_95GHz.fits.gz", 36.79),
    "T150": ("coadd_map_ZEA_150GHz.fits.gz", 37.18),
    "T220": ("coadd_map_ZEA_220GHz.fits.gz", 37.38),
}
NOTEBOOKS = {
    "00": ("sources", "clusters", "mask"),
    "01": ("mask", "sources", "clusters"),
    "02": ("sources",),
    "03": ("sources",),
    "04": ("clusters",),
    "05": ("sources", "thumbs"),
    "06": ("beams",),
    "07": ("clusters", "sn05", "sn15"),
    "08": ("clusters", "T150"),
    "09": ("clusters", "T95", "T150", "T220"),
}


def fetch(key, outdir=DATA_DIR, force=False):
    """Return a local path. Replace the cached copy only after a successful download."""
    name, _ = PRODUCTS[key]
    path = Path(outdir) / name
    if not force and path.is_file() and path.stat().st_size:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        with NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False) as output:
            tmp = Path(output.name)
            try:
                with requests.get(BASE + name, stream=True, timeout=(15, 120)) as response:
                    response.raise_for_status()
                    if "text/html" in response.headers.get("Content-Type", ""):
                        raise requests.RequestException(f"Expected {name}, got HTML")
                    for chunk in response.iter_content(1024 * 256):
                        output.write(chunk)
                if not output.tell():
                    raise requests.RequestException(f"Empty response for {name}")
                output.close()
                tmp.replace(path)
                return path
            except requests.RequestException:
                if attempt == 2:
                    raise
            finally:
                tmp.unlink(missing_ok=True)
        sleep(2 ** attempt)
