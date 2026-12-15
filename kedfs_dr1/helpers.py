"""KEDFS DR1 helpers: published tables, ESO archive checks and the public raw frames.

The KEDFS DR1 images and catalogues were not in the ESO archive on 14 December 2026.
These functions read the tables published in the paper (Pannella et al., arXiv:2612.00329),
check the archive for the release, and fetch small examples of data that are public now:
the raw VIRCAM frames of the programme and, for practice, VHS DR5 (the survey that KEDFS
is calibrated against) through the same ESO services that will serve KEDFS.
The notebooks and download_data.py share these functions, so file names always match.
"""
from datetime import datetime, timezone
import io
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import time
import warnings

from astropy.io import fits
from astropy.io import votable
from astropy.table import Table
from astropy.utils.exceptions import AstropyWarning
from bs4 import BeautifulSoup
import numpy as np
import pandas as pd
import requests

DATA_DIR = Path(__file__).resolve().parent / "data"
CATALOG = DATA_DIR / "KEDFS_DR1_Ks_catalog.fits"
PAPER = "https://arxiv.org/html/2612.00329v1"
PAPER_FILE = "kedfs_2612.00329v1.html"

# ESO archive services and identifiers (Sect. 5.4 of the paper; https://archive.eso.org/programmatic/).
DOI = "https://doi.org/10.18727/archive/117"
PROGRAMME = "106.21LU.001"
TAP_OBS = "https://archive.eso.org/tap_obs"
TAP_CAT = "https://archive.eso.org/tap_cat"
DATAPORTAL = "https://dataportal.eso.org/dataPortal/file/"
SODA = "https://dataportal.eso.org/dataPortal/soda/sync"
NOT_RELEASED = ("KEDFS DR1 is not in the ESO archive yet. Check again later with "
                "helpers.release_status(); the collection DOI is " + DOI)

# Public raw data of the programme: the list of frames, and one frame read in pieces.
RAW_LIST_FILE = "kedfs_raw_frames.csv"
RAW_FRAME = "VCAM.2020-12-19T00:43:08.636"   # first science frame of the programme (tile 1_4)
RAW_DETECTOR = 10                            # VIRCAM detector whose pixels are downloaded
RAW_FILE = f"kedfs_raw_frame_det{RAW_DETECTOR:02d}.fits"
RAW_HEADERS_FILE = "kedfs_raw_frame_headers.txt"

# Practice data: VHS DR5 around the galaxy NGC 1494 in KEDFS tile 2_4.
VHS_TABLE = "safcat.VHS_CAT_V3"              # VHS DR5 catalogue (release description 144)
VHS_IMAGE = "ADP.2014-12-22T14:59:56.350"    # VHS Ks tile image that contains NGC 1494
PRACTICE_RA, PRACTICE_DEC = 59.4273625, -48.91136111   # NGC 1494 (CDS Sesame)
PRACTICE_RADIUS = 0.05                       # degrees (3 arcmin)
VHS_CONE_FILE = "vhs_dr5_ngc1494_cone.xml"
VHS_CUTOUT_FILE = "vhs_dr5_ngc1494_ks_cutout.fits"
VHS_COLUMNS = ("SOURCEID, RA2000, DEC2000, KSAPERMAG3, KSAPERMAG3ERR, KSPETROMAG, "
               "KSPETROMAGERR, MERGEDCLASS, PSTAR, PRIMARY_SOURCE, EBV, AKS")

# Paper tables cached in the HTML: table id -> number of data rows.
PAPER_TABLES = {"S2.T1": 16, "S6.T2": 22, "A1.T3": 17, "A5.T4": 17}

# Flag-map bits of the DR1 images and FLAGMAP_CEN (Sect. 3.2.3 of the paper).
FLAG_BITS = {
    1: "border (trimmed edge of the tile)",
    2: "bright-star shapes (cores and spikes)",
    4: "negative sky bowl around a bright star",
    8: "hand-drawn region (IC 2000)",
    16: "coverage below half the modal number of OB stacks",
    32: "no data",
}
# SExtractor FLAGS bits (https://sextractor.readthedocs.io/en/latest/Flagging.html).
SEXTRACTOR_FLAGS = {
    1: "photometry may be biased by neighbours or >10% bad pixels",
    2: "object was deblended",
    4: "at least one pixel is saturated",
    8: "footprint truncated at the image boundary",
    16: "aperture data incomplete or corrupted",
    32: "isophotal data incomplete or corrupted",
    64: "memory overflow during deblending",
    128: "memory overflow during extraction",
}
# STAR_FLAG = 1 x class + 2 x morpho (Sect. 5.2.2 of the paper).
STAR_FLAG = {
    0: "galaxy: neither test",
    1: "star: CLASS_STAR > 0.9 and MAG_AUTO < 18 (class bit)",
    2: "star: size on the stellar locus and MAG_AUTO < 20 (morpho bit)",
    3: "star: both tests",
}
# Correlated noise (Sect. 3.2.2): measured empty-aperture noise divided by the noise
# predicted from the weight map (F) or by the SExtractor error FLUXERR_APER (K).
APERTURES_ARCSEC = [1, 1.5, 2, 3, 4, 6]
NOISE_F = [2.23, 2.46, 2.60, 2.81, 2.96, 3.21]
NOISE_K = [2.50, 2.88, 3.10, 3.32, 3.52, 3.82]

ZERO_POINT_AB = 28.9      # DR1 images: 1 ADU = 10 nJy (Sect. 3.2.3)
PIXEL_ARCSEC = 0.2        # DR1 tile pixel (Sect. 2.1)
VEGA_TO_AB_KS = 1.827     # Ks(AB) = Ks(Vega) + 1.827 (Sect. 3.2.4)

_RETRY_STATUS = {429, 500, 502, 503, 504}
_SESSION = requests.Session()     # reuse connections: the raw-frame reader makes ~20 small requests
_BLOCK = 2880
_END = b"END" + b" " * 77


# ---------------------------------------------------------------------------
# Generic download tools
# ---------------------------------------------------------------------------

def _request(method, url, tries=4, check=True, **kwargs):
    """HTTP request that retries timeouts, dropped connections and 5xx errors."""
    kwargs.setdefault("timeout", (15, 120))
    for attempt in range(tries):
        try:
            response = _SESSION.request(method, url, **kwargs)
        except (requests.ConnectionError, requests.Timeout):
            if attempt == tries - 1:
                raise
        else:
            if response.status_code not in _RETRY_STATUS or attempt == tries - 1:
                if check:
                    response.raise_for_status()
                return response
        wait = 2 ** attempt
        print(f"  {url}: no answer, retrying in {wait} s")
        time.sleep(wait)


def _cached(path, force, build):
    """Return path if it exists; otherwise build it in a temporary file first."""
    path = Path(path)
    if not force and path.is_file() and path.stat().st_size:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False) as out:
        temp = Path(out.name)
    try:
        build(temp)
        mask = os.umask(0)
        os.umask(mask)
        temp.chmod(0o666 & ~mask)        # temporary files start as owner-only
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


def _tap_query(service, adql):
    """Run a synchronous ADQL query; return the VOTable bytes and the parsed Table."""
    data = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "votable", "QUERY": adql}
    response = _request("POST", f"{service}/sync", check=False, data=data)
    if response.status_code not in (200, 400):    # 400 = bad query, explained in the VOTable
        response.raise_for_status()
    table = _votable(response.content)
    response.raise_for_status()
    return response.content, table


def _votable(content):
    """Parse VOTable bytes into an astropy Table, raising ValueError on a TAP error."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", AstropyWarning)
            document = votable.parse(io.BytesIO(content))
    except Exception as err:
        raise ValueError(f"The archive did not return a VOTable: {err}") from err
    for resource in document.resources:
        for info in resource.infos:
            if info.name == "QUERY_STATUS" and info.value == "ERROR":
                raise ValueError(f"TAP query failed: {(info.content or '').strip()}")
    return document.get_first_table().to_table(use_names_over_ids=True)


def tap(service, adql):
    """Run an ADQL query on an ESO TAP service (TAP_OBS or TAP_CAT); return a Table."""
    return _tap_query(service, adql)[1]


def read_votable(path):
    """Read a saved VOTable (units and column descriptions are kept)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", AstropyWarning)
        return Table.read(path, format="votable")


def cone_adql(table, ra, dec, radius_deg, ra_col="RAJ2000", dec_col="DEJ2000", columns="*"):
    """ADQL for all rows of a catalogue table within radius_deg of (ra, dec)."""
    return (f"SELECT {columns} FROM {table} WHERE CONTAINS(POINT('ICRS', {ra_col}, {dec_col}), "
            f"CIRCLE('ICRS', {ra}, {dec}, {radius_deg})) = 1")


# ---------------------------------------------------------------------------
# The paper and its tables
# ---------------------------------------------------------------------------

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
    def build(temp):
        temp.write_bytes(_request("GET", PAPER).content)
        for table_id, count in PAPER_TABLES.items():
            _paper_rows(temp, table_id, count)
        _totals(temp)
    return _cached(Path(outdir) / PAPER_FILE, force, build)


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


def source_groups(path=CATALOG):
    """Sources in each (clean, star) group, read from the local merged catalogue if it exists,
    otherwise taken from the published totals. Used by notebook 01."""
    path = Path(path)
    if path.is_file():
        cat = read_catalog("CLEAN", "STAR_FLAG", path=path)
        flags = pd.DataFrame({"clean": cat.CLEAN == 1, "star": cat.STAR_FLAG > 0})
        groups = flags.value_counts().rename("sources").reset_index()
        groups = groups.sort_values(["clean", "star"], ascending=[False, True], ignore_index=True)
        print(f"Input: local merged catalogue {path.name}")
        return groups
    print("Input: published totals (paper, Sect. 5.2.3)")
    return published_groups()


def galaxies_per_bin(path=CATALOG):
    """Table 2: clean galaxy candidates in 0.5 mag bins of dust-corrected Ks (AB).

    If the local merged catalogue exists, the galaxies column is recounted from it
    (CLEAN = 1, STAR_FLAG = 0, MAG_AUTO - A_KS). Used by notebook 02.
    """
    path = Path(path)
    counts = galaxy_counts()
    if path.is_file():
        cat = read_catalog("CLEAN", "STAR_FLAG", "MAG_AUTO", "A_KS", path=path)
        keep = (cat.CLEAN == 1) & (cat.STAR_FLAG == 0)
        edges = np.append(counts.ks_ab - 0.25, counts.ks_ab.iloc[-1] + 0.25)
        counts["galaxies"], _ = np.histogram(cat.MAG_AUTO[keep] - cat.A_KS[keep], bins=edges)
        print(f"Input: local merged catalogue {path.name}, binned like Table 2")
    else:
        print("Input: published counts (paper, Table 2)")
    return counts


def detection_totals(path=CATALOG):
    """(unique sources, tile detections): from N_DET of the local merged catalogue if it
    exists, otherwise from the published totals. Used by notebook 05."""
    path = Path(path)
    if path.is_file():
        cat = read_catalog("N_DET", path=path)
        print(f"Input: local merged catalogue {path.name}")
        return len(cat), int(cat.N_DET.sum())
    totals = published_totals()
    print("Input: published totals (paper, Sect. 5.2.3)")
    return totals["sources"], totals["detections"]


def _paper_rows(path, table_id, count, sep=""):
    """Read one arXiv v1 table, avoiding duplicate MathML and TeX values."""
    html = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    table = html.find("figure", id=table_id)
    if table is None:
        raise ValueError(f"Missing paper table {table_id}")
    for math in table.select("math[alttext]"):
        math.replace_with(math["alttext"])
    rows = [[c.get_text(sep, strip=True).replace("\u2009", sep) for c in row.select("td, th")]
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


def published_tiles():
    """Table 1 for the 15 tiles: centre, nights, OB stacks, frames, exposure, FWHM, depth."""
    rows = _paper_rows(fetch_paper(), "S2.T1", 16)
    columns = ["tile", "ra_deg", "dec_deg", "nights", "ob_stacks", "frames_collected",
               "frames_combined", "texp_h", "fwhm_arcsec", "m5sigma_ab"]
    table = pd.DataFrame(rows, columns=columns).set_index("tile")
    return table.drop(index="Sum / median").apply(pd.to_numeric)


def published_stacks():
    """Table 3 for the 15 tiles: internal stack version and AB zero point before rescaling."""
    rows = _paper_rows(fetch_paper(), "A1.T3", 17)[:15]
    table = pd.DataFrame([row[:3] for row in rows], columns=["tile", "version", "magzero"])
    return table.set_index("tile").astype({"magzero": float})


def _tidy(text):
    """Turn the TeX fragments of Table 4 into plain text."""
    for tex, plain in [(r"A_{K_{\rm s}}", "A_Ks"), (r"\ast", "*"), (r"\pm", "±"), (r"\sigma", "σ"), ("arcsec -2", "arcsec^-2"),
                       (r"\{", "{"), (r"\}", "}"), ("$", "")]:
        text = text.replace(tex, plain)
    text = re.sub(r"\s*_\s+|\s+_", "_", text)
    text = re.sub(r"\s+([,);:])", r"\1", text)
    text = re.sub(r"([({])\s+", r"\1", text)
    text = re.sub(r"\s+}", "}", text)
    return " ".join(text.split())


def published_columns():
    """Table 4: groups of columns of the merged catalogue with units and meaning."""
    rows = _paper_rows(fetch_paper(), "A5.T4", 17, sep=" ")
    rows = [[_tidy(cell) for cell in row] for row in rows]
    return pd.DataFrame(rows, columns=["columns", "unit", "meaning"])


def decode_bits(value, bits=FLAG_BITS):
    """Meanings of the bits set in an integer flag value."""
    return [meaning for bit, meaning in bits.items() if int(value) & bit]


# ---------------------------------------------------------------------------
# Is DR1 in the ESO archive yet?
# ---------------------------------------------------------------------------

def find_dr1_products():
    """ObsCore rows of KEDFS DR1 files in the ESO archive (empty before the release)."""
    adql = ("SELECT dp_id, obs_creator_did, obs_collection, dataproduct_type, dataproduct_subtype, "
            "access_estsize, obs_release_date FROM ivoa.ObsCore "
            f"WHERE proposal_id LIKE '{PROGRAMME[:8]}%' OR obs_collection LIKE 'KEDFS%'")
    return tap(TAP_OBS, adql).to_pandas()


def find_dr1_tables():
    """Names of KEDFS tables in the ESO catalogue service (empty before the release)."""
    tests = " OR ".join(f"{column} LIKE '%{word}%'" for column in
                        ["table_name", "title", "description", "collection"]
                        for word in ["KEDFS", "kedfs"])
    return list(tap(TAP_CAT, f"SELECT table_name FROM TAP_SCHEMA.tables WHERE {tests}")["table_name"])


def count_raw_frames():
    """Number of public raw science frames of the programme in the ESO archive."""
    adql = f"SELECT COUNT(*) AS n FROM dbo.raw WHERE prog_id = '{PROGRAMME}' AND dp_cat = 'SCIENCE'"
    return int(tap(TAP_OBS, adql)["n"][0])


def release_status():
    """Check the DOI and both ESO TAP services. None means the check itself failed."""
    status = {"checked": datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")}
    checks = {
        "DOI landing page (HTTP status)": lambda: _request("GET", DOI, check=False).status_code,
        "DR1 files in ivoa.ObsCore": lambda: len(find_dr1_products()),
        "KEDFS tables in tap_cat": lambda: len(find_dr1_tables()),
        "public raw frames (dbo.raw)": count_raw_frames,
    }
    for name, check in checks.items():
        try:
            status[name] = check()
        except (requests.RequestException, ValueError) as err:
            print(f"Could not check {name}: {err}")
            status[name] = None
    return status


def check_release():
    """Print in two lines whether KEDFS DR1 is in the ESO archive yet (used by notebook 00)."""
    status = release_status()
    doi = status["DOI landing page (HTTP status)"]
    files = status["DR1 files in ivoa.ObsCore"]
    tables = status["KEDFS tables in tap_cat"]
    raw = status["public raw frames (dbo.raw)"]
    found = f"DOI: HTTP {doi}, DR1 files: {files}, catalogue tables: {tables}"
    if None in (doi, files, tables):
        verdict = "could not be checked, try again later"
    elif files or tables or doi == 200:
        verdict = "yes, fetch it with: python download_data.py --dr1 full"
    else:
        verdict = "not yet"
    print(f"Checked {status['checked']}. DR1 in the ESO archive: {verdict} ({found}).")
    print(f"Public raw frames of the survey: {raw:,}" if raw is not None else
          "Public raw frames of the survey: could not be checked")


def fetch_dr1_catalog(outdir=DATA_DIR, force=False):
    """Download the full 1.28 GB merged catalogue once ESO has published it."""
    path = Path(outdir) / CATALOG.name
    if not force and path.is_file() and path.stat().st_size:
        return path
    rows = find_dr1_products()
    match = rows[rows.obs_creator_did.fillna("").str.endswith(CATALOG.name)]
    if match.empty:
        raise FileNotFoundError(NOT_RELEASED)

    def build(temp):
        with _request("GET", DATAPORTAL + match.dp_id.iloc[0], stream=True,
                      timeout=(15, 600)) as response, open(temp, "wb") as out:
            for chunk in response.iter_content(1 << 20):
                out.write(chunk)
        with open(temp, "rb") as check:
            if check.read(6) != b"SIMPLE":
                raise ValueError("The archive did not return a FITS file")
    return _cached(path, True, build)


def fetch_dr1_cone(outdir=DATA_DIR, force=False, ra=PRACTICE_RA, dec=PRACTICE_DEC,
                   radius_deg=PRACTICE_RADIUS):
    """Save the merged-catalogue rows in a small cone, once the table is in tap_cat."""
    tables = [name for name in find_dr1_tables() if "srctbl" not in name.lower()]
    if not tables:
        raise FileNotFoundError(NOT_RELEASED)

    def build(temp):
        temp.write_bytes(_tap_query(TAP_CAT, cone_adql(tables[0], ra, dec, radius_deg))[0])
    return _cached(Path(outdir) / "KEDFS_DR1_Ks_cone.xml", force, build)


# ---------------------------------------------------------------------------
# Public raw frames of the programme
# ---------------------------------------------------------------------------

def fetch_raw_list(outdir=DATA_DIR, force=False):
    """Save the archive's list of all raw science frames of programme 106.21LU.001."""
    adql = ("SELECT dp_id, date_obs, mjd_obs, object, ob_id, tpl_start, tpl_expno, tpl_nexp, "
            "ra, dec, exposure, det_dit, det_ndit, filter_path, tel_airm_start, "
            "tel_ambi_fwhm_start, access_estsize, release_date FROM dbo.raw "
            f"WHERE prog_id = '{PROGRAMME}' AND dp_cat = 'SCIENCE' ORDER BY date_obs")

    def build(temp):
        frames = tap(TAP_OBS, adql).to_pandas()
        if len(frames) < 12000:
            raise ValueError(f"Expected about 12 425 raw frames, got {len(frames)}")
        frames.to_csv(temp, index=False)
    return _cached(Path(outdir) / RAW_LIST_FILE, force, build)


def raw_frames(path=None):
    """The raw frame list as a DataFrame, with the tile name taken from OBJECT."""
    frames = pd.read_csv(path or DATA_DIR / RAW_LIST_FILE, parse_dates=["date_obs"])
    frames["tile"] = frames.object.str.removeprefix("EDFS_")
    return frames


def _byte_range(url, start, stop):
    response = _request("GET", url, headers={"Range": f"bytes={start}-{stop - 1}"})
    if response.status_code != 206 or len(response.content) != stop - start:
        raise ValueError(f"The server ignored the byte range for {url}")
    return response.content


def _header(raw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", AstropyWarning)   # ESO raw headers have a few non-standard cards
        header = fits.Header.fromstring(raw.decode("ascii"))
        for card in header.cards:
            card.verify("silentfix")
        return header


def _read_header(url, offset):
    """Bytes of the FITS header that starts at offset, read eight blocks at a time."""
    raw = b""
    while True:
        raw += _byte_range(url, offset + len(raw), offset + len(raw) + 8 * _BLOCK)
        for k in range(0, len(raw), 80):
            if raw[k:k + 80] == _END:
                return raw[:(k // _BLOCK + 1) * _BLOCK]


def _data_bytes(header):
    """Size of the data unit after a header, padded to whole 2880-byte blocks."""
    if header.get("NAXIS", 0) == 0:
        return 0
    count = 1
    for axis in range(1, header["NAXIS"] + 1):
        count *= header[f"NAXIS{axis}"]
    size = abs(header["BITPIX"]) // 8 * header.get("GCOUNT", 1) * (count + header.get("PCOUNT", 0))
    return -(-size // _BLOCK) * _BLOCK


def fetch_raw_example(outdir=DATA_DIR, force=False):
    """Headers of one public raw frame plus the pixels of one detector (about 7 MB).

    The archive file holds 16 compressed detector images (109 MB). HTTP byte ranges let us
    read every header and only one detector's data. The FITS file written here keeps the
    original bytes of the primary header and of that detector extension.
    """
    outdir = Path(outdir)
    fits_path, text_path = outdir / RAW_FILE, outdir / RAW_HEADERS_FILE
    if not force and fits_path.is_file() and text_path.is_file():
        return fits_path, text_path
    url = DATAPORTAL + RAW_FRAME
    size = int(_request("HEAD", url).headers["Content-Length"])
    hdus, offset = [], 0
    while offset < size:
        raw = _read_header(url, offset)
        hdus.append((offset, raw, _data_bytes(_header(raw))))
        offset += len(raw) + hdus[-1][2]
    if len(hdus) != 17:
        raise ValueError(f"Expected a primary header and 16 detectors, found {len(hdus)} HDUs")
    start, raw, length = hdus[RAW_DETECTOR]
    data = _byte_range(url, start + len(raw), start + len(raw) + length)

    def build_fits(temp):
        temp.write_bytes(hdus[0][1] + raw + data)
        with fits.open(temp) as check:
            if check[1].data.shape != (2048, 2048):
                raise ValueError("Unexpected detector image shape")

    def build_text(temp):
        text = [_header(h).tostring(sep="\n", padding=False) for _, h, _ in hdus]
        temp.write_text("\n".join(text) + "\n")

    _cached(text_path, True, build_text)
    _cached(fits_path, True, build_fits)
    return fits_path, text_path


def detector_outlines(headers):
    """RA and Dec (degrees) of the four corners of each detector, from the raw-frame WCS."""
    from astropy.wcs import WCS, FITSFixedWarning
    x = np.array([0.5, 2048.5, 2048.5, 0.5, 0.5]) - 1      # pixel edges, 0-based
    outlines = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FITSFixedWarning)
        for header in headers:
            if header.get("EXTNAME", "").startswith("DET1.CHIP"):
                outlines.append(WCS(header).pixel_to_world_values(x, np.roll(x, 1)))
    return outlines


def approximate_coverage(frames, headers, bin_deg=0.05):
    """Approximate sky coverage: the detectors of one frame placed at every pointing.

    Frames of a tile whose pointings agree within bin_deg are merged into one pointing.
    All pointings are given the detector layout and rotation of the example frame, so the
    outlines are approximate (the paper gives tile rotations of 26 to 32 degrees).
    Returns a list of (tile, ra, dec): one outline per detector and pointing, in degrees.
    """
    from astropy.coordinates import SkyCoord
    centre = SkyCoord(headers[0]["RA"], headers[0]["DEC"], unit="deg")
    shapes = []
    for ra, dec in detector_outlines(headers):
        corners = SkyCoord(ra, dec, unit="deg")
        shapes.append((centre.position_angle(corners), centre.separation(corners)))
    x_bin = np.round(frames.ra * np.cos(np.radians(frames.dec)) / bin_deg).rename("x_bin")
    y_bin = np.round(frames.dec / bin_deg).rename("y_bin")
    pointings = frames.groupby([frames.tile, x_bin, y_bin])[["ra", "dec"]].mean()
    outlines = []
    for (tile, _, _), row in pointings.iterrows():
        pointing = SkyCoord(row.ra, row.dec, unit="deg")
        for angle, separation in shapes:
            corners = pointing.directional_offset_by(angle, separation)
            outlines.append((tile, corners.ra.deg, corners.dec.deg))
    return outlines


def footprint_patches(outdir=DATA_DIR):
    """Approximate sky outline of every detector at every telescope position, from the raw frames.

    Downloads the raw-frame list and one raw frame once (about 10 MB). Used by notebook 00.
    Returns a list of (tile, ra, dec) in degrees, as approximate_coverage does.
    """
    frames = raw_frames(fetch_raw_list(outdir))
    _, header_path = fetch_raw_example(outdir)
    return approximate_coverage(frames, raw_headers(header_path))


def raw_pixels(outdir=DATA_DIR):
    """Raw counts of detector RAW_DETECTOR of the example raw frame (downloads about 7 MB once)."""
    fits_path, _ = fetch_raw_example(outdir)
    return fits.getdata(fits_path, 1).astype(float)


def raw_headers(path=None):
    """The 17 headers (primary + 16 detectors) saved by fetch_raw_example."""
    headers, cards = [], []
    for line in Path(path or DATA_DIR / RAW_HEADERS_FILE).read_text().splitlines():
        if not line.strip():
            continue
        if line.rstrip() == "END":
            headers.append(_header("".join(card.ljust(80) for card in cards).encode()
                                   + _END))
            cards = []
        else:
            cards.append(line)
    return headers


# ---------------------------------------------------------------------------
# Practice on VHS DR5 with the routes that KEDFS DR1 will use
# ---------------------------------------------------------------------------

def fetch_vhs_cone(outdir=DATA_DIR, force=False):
    """VHS DR5 sources within 3 arcmin of NGC 1494, from the ESO catalogue service."""
    adql = cone_adql(VHS_TABLE, PRACTICE_RA, PRACTICE_DEC, PRACTICE_RADIUS,
                     ra_col="RA2000", dec_col="DEC2000", columns=VHS_COLUMNS)

    def build(temp):
        content, table = _tap_query(TAP_CAT, adql)
        if len(table) == 0:
            raise ValueError("The VHS cone query returned no rows")
        temp.write_bytes(content)
    return _cached(Path(outdir) / VHS_CONE_FILE, force, build)


def fetch_vhs_cutout(outdir=DATA_DIR, force=False):
    """A 6 arcmin wide cutout of the VHS Ks tile image around NGC 1494 (ESO SODA service)."""
    params = {"ID": f"ivo://eso.org/ID?{VHS_IMAGE}",
              "CIRCLE": f"{PRACTICE_RA} {PRACTICE_DEC} {PRACTICE_RADIUS}"}

    def build(temp):
        temp.write_bytes(_request("GET", SODA, params=params).content)
        with fits.open(temp) as check:
            if not any(h.is_image and h.data is not None and h.data.ndim == 2 for h in check):
                raise ValueError("The cutout contains no image")
    return _cached(Path(outdir) / VHS_CUTOUT_FILE, force, build)


# ---------------------------------------------------------------------------
# Inspecting any FITS file
# ---------------------------------------------------------------------------

def describe_fits(path):
    """One row per HDU: name, type, shape, data type and the BUNIT keyword."""
    rows = []
    with warnings.catch_warnings(), fits.open(path) as hdus:
        warnings.simplefilter("ignore", AstropyWarning)
        for index, hdu in enumerate(hdus):
            header = hdu.header
            if isinstance(hdu, fits.BinTableHDU):
                shape, dtype = f"{header['NAXIS2']} rows x {header['TFIELDS']} columns", "table"
            elif hdu.is_image and header.get("NAXIS", 0):
                shape = " x ".join(str(header[f"NAXIS{i}"]) for i in range(header["NAXIS"], 0, -1))
                dtype = str(hdu.data.dtype)
            else:
                shape, dtype = "no data", ""
            rows.append({"hdu": index, "name": hdu.name, "type": type(hdu).__name__,
                         "shape (rows x cols)": shape, "dtype": dtype,
                         "BUNIT": header.get("BUNIT", "")})
    return pd.DataFrame(rows).set_index("hdu")


def read_image(path, hdu=1):
    """Pixels and celestial WCS of one image extension, without FITS-fixing chatter."""
    from astropy.wcs import WCS, FITSFixedWarning
    with warnings.catch_warnings(), fits.open(path) as hdus:
        warnings.simplefilter("ignore", FITSFixedWarning)
        return hdus[hdu].data.astype(float), WCS(hdus[hdu].header)


def keywords(header, names):
    """Value and comment of selected header keywords as a small table."""
    rows = [(name, header.get(name, "(missing)"), header.comments[name] if name in header else "")
            for name in names]
    return pd.DataFrame(rows, columns=["keyword", "value", "comment"]).set_index("keyword")


def flux_to_ab(flux, zero_point=ZERO_POINT_AB):
    """AB magnitude of a flux in image units (10 nJy per ADU for the DR1 images)."""
    return zero_point - 2.5 * np.log10(flux)


# ---------------------------------------------------------------------------------------------
# Interactive figures that work everywhere (Jupyter, JupyterLab, VS Code, GitHub, the website).
# Copy this block verbatim into a folder's helpers.py; it needs only matplotlib and IPython.
# ---------------------------------------------------------------------------------------------
import base64 as _base64
import io as _io
import json as _json
import uuid as _uuid


def slider(draw, values, label="value", fmt="{:.3g}", start=0, image_format="svg"):
    """Show a figure with a slider under it.

    draw(fig, value) draws one version of the figure on an empty matplotlib figure. Every value in
    `values` is drawn once, in advance; dragging the slider switches between the pictures, so no
    running Python is needed. start = index of the value shown first. image_format="svg" (default)
    keeps lines and text sharp at any zoom; use "jpeg" for pictures of the sky (much smaller files).
    Viewers that cannot run the slider (e.g. GitHub) show the starting picture.
    """
    import matplotlib.pyplot as plt
    from IPython.display import display

    mime = {"svg": "image/svg+xml", "jpeg": "image/jpeg", "png": "image/png"}[image_format]
    frames, texts = [], []
    for value in values:
        fig = plt.figure()
        draw(fig, value)
        width, height = fig.get_size_inches() * 100          # shown at 100 pixels per inch
        buffer = _io.BytesIO()
        options = {"pil_kwargs": {"quality": 85}} if image_format == "jpeg" else {}
        fig.savefig(buffer, format=image_format, dpi=200, **options)   # pictures at 200 dpi = sharp on any screen
        plt.close(fig)
        frames.append(_base64.b64encode(buffer.getvalue()).decode())
        texts.append(f"{label} = {fmt.format(value)}")
    uid = _uuid.uuid4().hex[:8]
    html = f"""<div style="max-width:{width:.0f}px">
<img id="img{uid}" src="data:{mime};base64,{frames[start]}" style="width:100%;height:auto" alt="{texts[start]}">
<div style="display:flex;gap:12px;align-items:center;font-family:serif">
<input id="rng{uid}" type="range" min="0" max="{len(frames) - 1}" value="{start}" style="flex:1">
<span id="lab{uid}">{texts[start]}</span></div></div>
<script>(function() {{
  var frames = {_json.dumps(frames)}, texts = {_json.dumps(texts)};
  var r = document.getElementById("rng{uid}"), i = document.getElementById("img{uid}"), l = document.getElementById("lab{uid}");
  r.addEventListener("input", function() {{ i.src = "data:{mime};base64," + frames[r.value]; l.textContent = texts[r.value]; }});
}})();</script>"""
    fallback = _base64.b64decode(frames[start]).decode() if image_format == "svg" else frames[start]
    display({"text/html": html, mime: fallback},
            metadata={} if image_format == "svg" else {mime: {"width": int(width), "height": int(height)}}, raw=True)
