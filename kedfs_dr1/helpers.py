"""KEDFS DR1 catalogue columns and published catalogue statistics."""
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import time

from astropy.io import fits
from bs4 import BeautifulSoup
import numpy as np
import pandas as pd
import requests

DATA_DIR = Path(__file__).resolve().parent / "data"
CATALOG = DATA_DIR / "KEDFS_DR1_Ks_catalog.fits"
PAPER = "https://arxiv.org/html/2612.00329v1"
PAPER_FILE = "kedfs_2612.00329v1.html"


def read_catalog(*columns, path=CATALOG):
    """Read only selected numeric columns of the merged DR1 FITS binary table."""
    with fits.open(path, memmap=True) as hdus:
        for hdu in hdus:
            if not isinstance(hdu, fits.BinTableHDU):
                continue
            names = set(hdu.columns.names)
            if "ID_DR1_GROUP" in names:
                raise ValueError("This is a tile list. Use the merged KEDFS DR1 catalogue.")
            if set(columns) <= names:
                # FITS numbers are big-endian. Copy just these columns into native byte order.
                data = {}
                for name in columns:
                    values = hdu.data[name]
                    data[name] = values.astype(values.dtype.newbyteorder("="))
                return pd.DataFrame(data, copy=False)
    raise ValueError(f"No KEDFS catalogue table with columns {columns} in {path}")


def fetch_paper(outdir=DATA_DIR, force=False):
    """Cache the HTML containing the published counts for offline use."""
    path = Path(outdir) / PAPER_FILE
    if not force and path.is_file() and path.stat().st_size:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        with NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False) as out:
            temp = Path(out.name)
        try:
            response = requests.get(PAPER, timeout=(15, 60))
            response.raise_for_status()
            temp.write_bytes(response.content)
            _paper_rows(temp, "S6.T2", 22)
            _paper_rows(temp, "A1.T3", 17)
            _totals(temp)
            temp.replace(path)
            return path
        except (requests.RequestException, OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
        finally:
            temp.unlink(missing_ok=True)


def _totals(path):
    """Read the seven source counts in section 5.2.3 of the fixed v1 paper."""
    html = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    paragraph = html.find(id="S5.SS2.SSS3.p1")
    if paragraph is None:
        raise ValueError("Cannot find the merged catalogue totals in section 5.2.3")
    text = " ".join(paragraph.get_text(" ", strip=True).split())
    numbers = re.findall(r"\b\d{1,3}(?: \d{3})+\b", text)
    names = ["sources", "detections", "stars", "galaxies", "clean", "clean_stars", "clean_galaxies"]
    totals = dict(zip(names, (int(n.replace(" ", "")) for n in numbers), strict=True))
    for prefix, total in [("", "sources"), ("clean_", "clean")]:
        if totals[prefix + "stars"] + totals[prefix + "galaxies"] != totals[total]:
            raise ValueError("Inconsistent published KEDFS source counts")
    return totals


def published_totals():
    return _totals(fetch_paper())


def published_groups():
    """Four actual group sizes derived from the DR1 class and clean-sample totals."""
    t = published_totals()
    return pd.DataFrame({
        "clean": [True, True, False, False],
        "star": [False, True, False, True],
        "sources": [t["clean_galaxies"], t["clean_stars"],
                    t["galaxies"] - t["clean_galaxies"], t["stars"] - t["clean_stars"]],
    })


def _paper_rows(path, table_id, count):
    """Read one arXiv v1 table, avoiding duplicate MathML and TeX values."""
    html = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    table = html.find("figure", id=table_id)
    if table is None:
        raise ValueError(f"Missing paper table {table_id}")
    for math in table.select("math[alttext]"):
        math.replace_with(math["alttext"])
    rows = [[c.get_text(strip=True).replace("\u2009", "") for c in row.select("td, th")]
            for row in table.select("tr")[1:]]
    if len(rows) != count:
        raise ValueError(f"Unexpected row count for {table_id}")
    return rows


def areas():
    """Table 3. The last two rows give tile sums and the overlap-free field."""
    rows = _paper_rows(fetch_paper(), "A1.T3", 17)
    columns = ["tile", "trim_deg2", "clean_deg2", "clean_sources"]
    values = [[row[0], *row[3:]] for row in rows]
    return pd.DataFrame(values, columns=columns).set_index("tile").apply(pd.to_numeric)


def galaxy_counts():
    """Table 2. Missing COSMOS2020 ratios at the bright end stay missing."""
    rows = _paper_rows(fetch_paper(), "S6.T2", 22)
    columns = ["ks_ab", "galaxies", "area_deg2", "log_density", "ratio"]
    for row in rows:
        row[3] = row[3].split(r"\pm")[0]
        if row[4] == "–":
            row[4] = None
    return pd.DataFrame(rows, columns=columns).apply(pd.to_numeric)
