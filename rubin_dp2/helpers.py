"""Data-access helpers shared by the Rubin DP2 notebooks and download_data.py.

Rubin Data Preview 2 (DP2) is NOT anonymously public: only Rubin data-rights
holders may use it. There are two legitimate ways in, and every function here
works with both:

* SOURCE = "nersc": the copy of the DP2 catalogues (HATS format) and deep coadd
  images kept by LSST DESC at NERSC. Readable by members of the NERSC unix group
  ``lsst``. Catalogues are read with ``lsdb``; images with ``astropy``.
* SOURCE = "rsp": the Rubin Science Platform (https://data.lsst.cloud). Needs an
  RSP account and a personal access token. Catalogues come from the TAP service,
  image cutouts from the SODA cutout service. (Photo-z are only served as HATS
  files inside the RSP Notebook Aspect, so they need lsdb there.)
  THE RSP ROUTE WAS WRITTEN FROM THE OFFICIAL DP2 DOCUMENTATION AND HAS NOT BEEN
  TESTED (we had no token when writing these notebooks).

Every function that reads data saves its result in the data folder and, when
called again, reads the saved copy instead. The notebooks and download_data.py
call the same functions, so the file names are identical.

DP2 data are proprietary: never put files from data/ in a public place.
The science steps (selections, plots, measurements) stay in the notebooks.
"""

import io
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Where things are
# ---------------------------------------------------------------------------

# Downloads go into a "data" folder next to the notebooks (git ignores it).
# download_data.py --outdir changes this with set_data_dir().
DATA_DIR = Path(__file__).resolve().parent / "data"

SOURCE = "nersc"          # set with configure("nersc") or configure("rsp")

# NERSC copy (LSST DESC, unix group "lsst")
NERSC_HATS = Path("/global/cfs/cdirs/lsst/shared/rubin/DP2/HATS")
NERSC_VISIT_DETECTOR = NERSC_HATS / "public-files" / "visit_detector.parquet"
# DP2 deep coadds: one FITS file per tract / patch / band, in the butler run that DP2 released
NERSC_COADDS = Path("/global/cfs/cdirs/lsst/shared/rubin/rucio/dp2/LSSTCam/runs/DRP/DP2/v30_0_8/DM-55060/"
                    "deep_coadd_rewrite/20260618T031503Z/deep_coadd")

# Rubin Science Platform (RSP)
RSP_TAP_URL = "https://data.lsst.cloud/api/tap"
RSP_SIA_URL = "https://data.lsst.cloud/api/sia/dp2/query"
RSP_TAP_SCHEMA = "dp2"
# HATS (lsdb) files inside the RSP Notebook Aspect (first existing one is used)
RSP_HATS_CANDIDATES = [Path("/rubin/lsdb_data/dp2"), Path("/rubin/lsdb_data")]

# Public, non-Rubin data used for comparisons
DESI_DR1_NERSC = Path("/global/cfs/cdirs/desi/public/dr1/spectro/redux/iron")
DESI_DR1_URL = "https://data.desi.lbl.gov/public/dr1/spectro/redux/iron"
SCHEMA_URL = "https://raw.githubusercontent.com/lsst/sdm_schemas/main/python/lsst/sdm/schemas/drp_base.yaml"
SPT_LAMBDA_URL = "https://lambda.gsfc.nasa.gov/data/suborbital/SPT/"

BANDS = ["u", "g", "r", "i", "z", "y"]
# Colours used for the six bands in every plot (blue -> red, like the wavelengths)
BAND_COLORS = {"u": "#56b4e9", "g": "#008060", "r": "#ff4000", "i": "#850000", "z": "#6600cc", "y": "#000000"}

PIXEL_SCALE = 0.2         # arcsec per pixel, LSSTCam and the DP2 deep coadds

# Milky Way dust: A_band = R_band * E(B-V), with E(B-V) from the Object column "ebv" (SFD98).
# R_band values from the DP2 tutorial 311.1 (rubin_sim DustValues, CCM89 curve, R_V = 3.1).
EXTINCTION_R = {"u": 4.757, "g": 3.661, "r": 2.701, "i": 2.054, "z": 1.590, "y": 1.308}


# ---------------------------------------------------------------------------
# Basic plumbing
# ---------------------------------------------------------------------------

def configure(source):
    """Choose the data source ("nersc" or "rsp") and check that it can be reached.

    Files that are already in data/ are always used first, whatever the source.
    """
    global SOURCE
    source = source.lower().strip()
    if source not in ("nersc", "rsp"):
        raise ValueError('SOURCE must be "nersc" or "rsp"')
    SOURCE = source
    if source == "nersc":
        if not NERSC_HATS.is_dir():
            print("WARNING: the NERSC DP2 folder is not readable from here:\n"
                  f"  {NERSC_HATS}\n"
                  "You need a NERSC account in the unix group 'lsst' (LSST DESC members).\n"
                  "Elsewhere, use SOURCE = 'rsp'. Files already in data/ still work.")
        else:
            print(f"Using the NERSC copy of DP2: {NERSC_HATS}")
    else:
        token = rsp_token(required=False)
        print("Using the Rubin Science Platform (TAP + SODA cutouts).")
        if token is None:
            print("WARNING: no RSP token found. Set the environment variable RSP_TOKEN, or put the token in\n"
                  "  ~/.rsp-token (a file only you can read). Inside the RSP Notebook Aspect the token is found\n"
                  "  automatically. Files already in data/ still work.")
        hats = rsp_hats_base()
        if hats is not None:
            print(f"HATS (lsdb) catalogues found inside the RSP: {hats}")
    return SOURCE


def set_data_dir(path):
    """Use another folder for downloads (used by download_data.py --outdir)."""
    global DATA_DIR
    DATA_DIR = Path(path).resolve()


def data_path(filename):
    """Return <data folder>/<filename>, creating the folder if needed."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR / filename


def retry(func, *args, tries=4, wait=15, what="request", **kwargs):
    """Call func(*args, **kwargs); if it fails, wait and try again.

    Web services sometimes time out or return 502 errors for a minute or two,
    so a few retries usually fix things.
    """
    for attempt in range(1, tries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as err:  # we really do want to catch everything here
            if attempt == tries:
                raise RuntimeError(
                    f"{what} failed {tries} times. The service may be down or slow, or you may be offline; "
                    f"try again later. Last error: {err}"
                ) from err
            print(f"{what} failed (attempt {attempt}/{tries}): {err}\n  retrying in {wait} s ...")
            time.sleep(wait)


def plain_dtypes(df):
    """Convert Arrow-backed columns to ordinary numpy columns (easier for students and matplotlib).

    Missing numbers become NaN; integer columns with missing values become float;
    missing True/False flags become False (the matching flux is NaN anyway).
    """
    out = pd.DataFrame(index=range(len(df)))
    for name in df.columns:
        col = df[name]
        kind = str(col.dtype)
        if "bool" in kind:
            out[name] = col.fillna(False).to_numpy(dtype=bool)
        elif "int" in kind:
            if col.isna().any():
                out[name] = col.to_numpy(dtype=float, na_value=np.nan)
            else:
                out[name] = col.to_numpy(dtype=np.int64)
        elif "float" in kind or "double" in kind:
            out[name] = col.to_numpy(dtype=float, na_value=np.nan)
        else:
            values = col.astype(object).where(col.notna(), None)
            values = values.map(lambda v: v.decode() if isinstance(v, bytes) else v)   # TAP text can be bytes
            present = values.dropna()
            if len(present) and present.map(lambda v: isinstance(v, (bool, np.bool_))).all():
                out[name] = values.fillna(False).to_numpy(dtype=bool)      # masked True/False column from TAP
            else:
                out[name] = values.to_numpy()
    return out


def cached_frame(filename, make_frame):
    """Read data/<filename> (Parquet) if it exists; otherwise call make_frame(), save and return the result."""
    path = data_path(filename)
    if path.exists():
        return pd.read_parquet(path)
    frame = plain_dtypes(make_frame())
    tmp = path.with_name("tmp_" + path.name)       # write to a temporary name first, so an interrupted
    frame.to_parquet(tmp, index=False)              # run never leaves a half-written file behind
    tmp.rename(path)
    print(f"saved {filename} ({len(frame)} rows, {path.stat().st_size / 1e6:.1f} MB)")
    return frame


def cached_table(filename, make_table):
    """Like cached_frame, for astropy Tables of public (non-Rubin) data saved as .ecsv."""
    from astropy.table import Table
    path = data_path(filename)
    if path.exists():
        return Table.read(path)
    table = make_table()
    table.meta = {}
    for name in table.colnames:                     # text columns from web services are 'object' type
        if table[name].dtype == object:
            table[name] = [str(value) for value in table[name]]
    tmp = path.with_name("tmp_" + path.name)
    table.write(tmp, overwrite=True, format="ascii.ecsv")
    tmp.rename(path)
    print(f"saved {filename} ({len(table)} rows)")
    return table


def download(url, path, timeout=600):
    """Download a public file to path, unless it already exists (a simple cache)."""
    import requests
    path = Path(path)
    if path.exists():
        return path

    def _get():
        tmp = path.with_name(path.name + ".part")
        with requests.get(url, stream=True, timeout=timeout) as resp:
            resp.raise_for_status()
            with open(tmp, "wb") as f:
                for chunk in resp.iter_content(chunk_size=2**20):
                    f.write(chunk)
        tmp.rename(path)

    retry(_get, what=f"download of {path.name}")
    print(f"downloaded {path.name} ({path.stat().st_size / 1e6:.1f} MB)")
    return path


# ---------------------------------------------------------------------------
# Units
# ---------------------------------------------------------------------------

def njy_to_abmag(flux_njy):
    """AB magnitude from a flux in nanojansky: m = -2.5 log10(f / 3631 Jy) = 31.4 - 2.5 log10(f / nJy).

    Zero or negative fluxes (possible for faint objects, because of noise) give NaN.
    """
    flux = np.asarray(flux_njy, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(flux > 0, 31.4 - 2.5 * np.log10(flux), np.nan)


def njy_err_to_magerr(flux_njy, flux_err_njy):
    """Magnitude uncertainty from flux and flux uncertainty: sigma_m = 1.0857 * sigma_f / f."""
    flux = np.asarray(flux_njy, dtype=float)
    err = np.asarray(flux_err_njy, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(flux > 0, 2.5 / np.log(10) * err / flux, np.nan)


# ---------------------------------------------------------------------------
# RSP access (token, TAP, SODA) -- NOT TESTED, written from the DP2 docs
# ---------------------------------------------------------------------------

def rsp_token(required=True):
    """Return the RSP access token, or None.

    Looks, in this order, at: the environment variable RSP_TOKEN; the file named
    in RSP_TOKEN_FILE (default ~/.rsp-token); inside the RSP Notebook Aspect,
    the token the platform provides. Never write a token into a notebook.
    """
    token = os.environ.get("RSP_TOKEN")
    if token:
        return token.strip()
    token_file = Path(os.environ.get("RSP_TOKEN_FILE", Path.home() / ".rsp-token"))
    if token_file.is_file():
        return token_file.read_text().strip()
    try:                                   # inside the RSP Notebook Aspect
        from lsst.rsp import get_access_token
        return get_access_token()
    except Exception:  # noqa: BLE001
        pass
    if os.environ.get("ACCESS_TOKEN"):     # also set inside the RSP Notebook Aspect
        return os.environ["ACCESS_TOKEN"].strip()
    if required:
        raise RuntimeError("No RSP token found. Create one at https://data.lsst.cloud (Settings -> Access tokens, "
                           "scopes read:tap and read:image), then `export RSP_TOKEN=...` before starting Jupyter, "
                           "or save it in ~/.rsp-token (chmod 600).")
    return None


def rsp_session():
    """A requests.Session that sends the token with every request (HTTP 'Authorization: Bearer' header)."""
    import requests
    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {rsp_token()}"
    return session


def rsp_tap(adql):
    """Run an ADQL query on the RSP TAP service (asynchronous job, as the DP2 docs recommend); return a DataFrame."""
    import pyvo
    session = rsp_session()          # fails at once (no retries) if there is no token

    def _run():
        service = pyvo.dal.TAPService(RSP_TAP_URL, session=session)
        job = service.submit_job(adql)
        job.run()
        job.wait(phases=["COMPLETED", "ERROR"])
        if job.phase == "ERROR":
            job.raise_if_error()
        table = job.fetch_result().to_table()
        job.delete()
        return table.to_pandas()

    return retry(_run, what="RSP TAP query")


def _id_list(ids):
    return ", ".join(str(int(i)) for i in ids)


def rsp_tap_by_ids(adql_template, ids, chunk=500):
    """Run a query with 'IN ({ids})' for many identifiers, a few hundred at a time."""
    ids = list(ids)
    parts = []
    for start in range(0, len(ids), chunk):
        parts.append(rsp_tap(adql_template.format(ids=_id_list(ids[start:start + chunk]))))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def cone_adql(table, ra_col, dec_col, columns, ra, dec, radius_arcsec, extra_where=""):
    """ADQL for a cone search, written the way the DP2 docs recommend (CONTAINS + CIRCLE, no ra < x cuts)."""
    return (f"SELECT {', '.join(columns)} FROM {RSP_TAP_SCHEMA}.{table} "
            f"WHERE CONTAINS(POINT('ICRS', {ra_col}, {dec_col}), "
            f"CIRCLE('ICRS', {ra:.6f}, {dec:.6f}, {radius_arcsec / 3600:.6f})) = 1 {extra_where}")


# ---------------------------------------------------------------------------
# HATS catalogues with lsdb (NERSC, or inside the RSP)
# ---------------------------------------------------------------------------

def rsp_hats_base():
    """Folder of the DP2 HATS catalogues inside the RSP, or None when not running there."""
    for path in RSP_HATS_CANDIDATES:
        if (path / "object_collection").exists():
            return path
    return None


def hats_base():
    """Folder that holds the DP2 HATS catalogues for the current SOURCE (None if there is none)."""
    if SOURCE == "nersc":
        return NERSC_HATS
    return rsp_hats_base()


def lsdb_available():
    """True if the HATS catalogues can be read here with lsdb."""
    base = hats_base()
    return base is not None and base.exists()


def open_hats(collection, columns=None, ra=None, dec=None, radius_arcsec=None):
    """Open a DP2 HATS collection lazily with lsdb (nothing is read yet), optionally limited to a cone."""
    import lsdb
    base = hats_base()
    if base is None:
        raise RuntimeError("The DP2 HATS catalogues are only readable at NERSC (lsst group) or inside the RSP "
                           "Notebook Aspect.")
    kwargs = {}
    if columns is not None:
        kwargs["columns"] = columns
    if radius_arcsec is not None:
        kwargs["search_filter"] = lsdb.ConeSearch(ra=ra, dec=dec, radius_arcsec=radius_arcsec)
    try:
        return lsdb.open_catalog(base / collection, **kwargs)
    except ValueError as err:
        if "no coverage" in str(err):
            raise ValueError(f"DP2 {collection} has no data within {radius_arcsec}\" of ({ra}, {dec}): "
                             "this position is outside the DP2 footprint of that table.") from err
        raise


def compute(catalog):
    """Read the data of a (cone-limited) lsdb catalogue into memory.

    lsdb warns about the size of the files it has to open; the result itself is
    small, so that warning is silenced here.
    """
    import logging
    logging.disable(logging.WARNING)
    try:
        return catalog.compute()
    finally:
        logging.disable(logging.NOTSET)


def flatten_nested(nested_frame, nested_column, id_column):
    """Turn a nested column (one small table per object) into one long table with an id column.

    Example: objectForcedSource -> one row per (object, visit), with objectId added.
    """
    frame = nested_frame.reset_index(drop=True)
    flat = frame[nested_column].nest.to_flat()
    row = flat.index.to_numpy()                       # which object each measurement belongs to
    flat = flat.reset_index(drop=True)
    flat.insert(0, id_column, frame[id_column].to_numpy()[row])
    return flat


# ---------------------------------------------------------------------------
# DP2 catalogues: Object, photo-z, DiaObject, light curves, visits
# ---------------------------------------------------------------------------

def object_cone(ra, dec, radius_arcsec, columns, filename):
    """Rows of the DP2 Object table within radius_arcsec of (ra, dec); saved as data/<filename>."""
    def _make():
        if SOURCE == "nersc" or lsdb_available():
            cat = open_hats("object_collection", columns=columns, ra=ra, dec=dec, radius_arcsec=radius_arcsec)
            return compute(cat)
        return rsp_tap(cone_adql("Object", "coord_ra", "coord_dec", columns, ra, dec, radius_arcsec))
    return cached_frame(filename, _make)


def photoz_cone(ra, dec, radius_arcsec, filename, columns=None):
    """DP2 photometric redshifts (all 6 methods) within radius_arcsec of (ra, dec); saved as data/<filename>.

    The photo-z are only served as HATS files (no TAP table), so this needs lsdb:
    at NERSC, or inside the RSP Notebook Aspect.
    """
    def _make():
        if not lsdb_available():
            raise RuntimeError("The DP2 photo-z are only available as HATS files: run at NERSC (lsst group) or "
                               "inside the RSP Notebook Aspect (/rubin/lsdb_data). They are not in the TAP service.")
        cat = open_hats("object_photoz", columns=columns or "all", ra=ra, dec=dec, radius_arcsec=radius_arcsec)
        return compute(cat)
    return cached_frame(filename, _make)


def dia_object_cone(ra, dec, radius_arcsec, columns, filename):
    """Rows of the DP2 DiaObject table (summary of variable/transient objects) in a cone; data/<filename>."""
    def _make():
        if SOURCE == "nersc" or lsdb_available():
            cat = open_hats("dia_object_collection", columns=columns, ra=ra, dec=dec, radius_arcsec=radius_arcsec)
            return compute(cat)
        return rsp_tap(cone_adql("DiaObject", "ra", "dec", columns, ra, dec, radius_arcsec))
    return cached_frame(filename, _make)


# Columns of one forced-photometry measurement (same names in HATS and TAP; the time comes from the Visit table in TAP)
FORCED_COLUMNS = ["visit", "detector", "band", "midpointMjdTai",
                  "psfFlux", "psfFluxErr", "psfFlux_flag",
                  "psfDiffFlux", "psfDiffFluxErr", "psfDiffFlux_flag",
                  "pixelFlags_bad", "pixelFlags_edge", "pixelFlags_nodata", "pixelFlags_saturatedCenter",
                  "pixelFlags_suspectCenter", "pixelFlags_crCenter", "pixelFlags_interpolatedCenter",
                  "invalidPsfFlag"]

DIA_SOURCE_COLUMNS = ["diaSourceId", "visit", "band", "midpointMjdTai", "ra", "dec",
                      "psfFlux", "psfFluxErr", "snr", "reliability", "scienceFlux", "scienceFluxErr"]


def _tap_forced(table, id_column, ids):
    """Forced photometry from TAP for a list of ids, with the visit mid-time joined from the Visit table."""
    cols = [c for c in FORCED_COLUMNS if c != "midpointMjdTai"]
    select = ", ".join([f"fs.{id_column}"] + [f"fs.{c}" for c in cols] + ["v.expMidptMJD AS midpointMjdTai"])
    template = (f"SELECT {select} FROM {RSP_TAP_SCHEMA}.{table} AS fs "
                f"JOIN {RSP_TAP_SCHEMA}.Visit AS v ON fs.visit = v.visit "
                f"WHERE fs.{id_column} IN ({{ids}})")
    return rsp_tap_by_ids(template, ids)


def object_lightcurves(ra, dec, radius_arcsec, filename):
    """Forced photometry (one row per object and visit) for every Object within radius_arcsec; data/<filename>.

    psfFlux is measured on the visit image ("direct" image), psfDiffFlux on the
    difference image, both at the fixed Object position.
    """
    def _make():
        if SOURCE == "nersc" or lsdb_available():
            columns = ["objectId", "coord_ra", "coord_dec"] + [f"objectForcedSource.{c}" for c in FORCED_COLUMNS]
            cat = open_hats("object_collection", columns=columns, ra=ra, dec=dec, radius_arcsec=radius_arcsec)
            return flatten_nested(compute(cat), "objectForcedSource", "objectId")
        ids = rsp_tap(cone_adql("Object", "coord_ra", "coord_dec", ["objectId"], ra, dec, radius_arcsec))["objectId"]
        return _tap_forced("ForcedSource", "objectId", ids)
    return cached_frame(filename, _make)


def dia_lightcurves(ra, dec, radius_arcsec, min_dia_sources, filename):
    """Forced photometry on the difference images for every DiaObject in a cone with at least
    min_dia_sources detections (one row per DiaObject and visit); data/<filename>."""
    def _make():
        if SOURCE == "nersc" or lsdb_available():
            columns = ["diaObjectId", "nDiaSources"] + [f"diaObjectForcedSource.{c}" for c in FORCED_COLUMNS]
            cat = open_hats("dia_object_collection", columns=columns, ra=ra, dec=dec, radius_arcsec=radius_arcsec)
            cat = cat.query(f"nDiaSources >= {int(min_dia_sources)}")
            return flatten_nested(compute(cat), "diaObjectForcedSource", "diaObjectId")
        ids = rsp_tap(cone_adql("DiaObject", "ra", "dec", ["diaObjectId"], ra, dec, radius_arcsec,
                                extra_where=f"AND nDiaSources >= {int(min_dia_sources)}"))["diaObjectId"]
        return _tap_forced("ForcedSourceOnDiaObject", "diaObjectId", ids)
    return cached_frame(filename, _make)


def dia_sources(ra, dec, radius_arcsec, min_dia_sources, filename):
    """The DiaSources (detections on difference images) of every DiaObject in a cone with at least
    min_dia_sources detections; data/<filename>."""
    def _make():
        if SOURCE == "nersc" or lsdb_available():
            columns = ["diaObjectId", "nDiaSources"] + [f"diaSource.{c}" for c in DIA_SOURCE_COLUMNS]
            cat = open_hats("dia_object_collection", columns=columns, ra=ra, dec=dec, radius_arcsec=radius_arcsec)
            cat = cat.query(f"nDiaSources >= {int(min_dia_sources)}")
            return flatten_nested(compute(cat), "diaSource", "diaObjectId")
        ids = rsp_tap(cone_adql("DiaObject", "ra", "dec", ["diaObjectId"], ra, dec, radius_arcsec,
                                extra_where=f"AND nDiaSources >= {int(min_dia_sources)}"))["diaObjectId"]
        template = (f"SELECT diaObjectId, {', '.join(DIA_SOURCE_COLUMNS)} FROM {RSP_TAP_SCHEMA}.DiaSource "
                    "WHERE diaObjectId IN ({ids})")
        return rsp_tap_by_ids(template, ids)
    return cached_frame(filename, _make)


VISIT_DETECTOR_COLUMNS = ["visitId", "detector", "band", "ra", "dec", "expMidptMJD", "expTime",
                          "seeing", "magLim", "zeroPoint", "skyBg"]


def visit_detectors_near(ra, dec, radius_deg, filename):
    """Rows of the VisitDetector table (one per CCD image) whose CCD centre is within radius_deg; data/<filename>.

    At NERSC this reads only a few columns of public-files/visit_detector.parquet
    (1.3 GB; it is never copied whole).
    """
    def _make():
        if SOURCE == "nersc":
            import pyarrow.dataset as ds
            import pyarrow.compute as pc
            dataset = ds.dataset(NERSC_VISIT_DETECTOR, format="parquet")
            # quick box cut first (cheap), exact circle below
            cosdec = max(np.cos(np.radians(dec)), 1e-3)
            box = ((pc.field("dec") > dec - radius_deg) & (pc.field("dec") < dec + radius_deg) &
                   (pc.field("ra") > ra - radius_deg / cosdec) & (pc.field("ra") < ra + radius_deg / cosdec))
            frame = dataset.to_table(columns=VISIT_DETECTOR_COLUMNS, filter=box).to_pandas()
            sep = sep_deg(ra, dec, frame["ra"].to_numpy(), frame["dec"].to_numpy())
            return frame[sep < radius_deg].reset_index(drop=True)
        return rsp_tap(cone_adql("VisitDetector", "ra", "dec", VISIT_DETECTOR_COLUMNS, ra, dec, radius_deg * 3600))
    return cached_frame(filename, _make)


def sep_deg(ra0, dec0, ra, dec):
    """Angular distance in degrees (haversine formula; fine for any separation)."""
    ra0, dec0, ra, dec = (np.radians(x) for x in (ra0, dec0, np.asarray(ra, float), np.asarray(dec, float)))
    s = np.sin((dec - dec0) / 2) ** 2 + np.cos(dec) * np.cos(dec0) * np.sin((ra - ra0) / 2) ** 2
    return np.degrees(2 * np.arcsin(np.sqrt(s)))


# ---------------------------------------------------------------------------
# Deep coadd images
# ---------------------------------------------------------------------------

def coadd_file(tract, patch, band):
    """Path of one DP2 deep_coadd FITS file at NERSC (one file per tract, patch and band)."""
    folder = NERSC_COADDS / str(int(tract)) / str(int(patch)) / band
    files = sorted(folder.glob("deep_coadd_*.fits")) if folder.is_dir() else []
    if not files:
        raise FileNotFoundError(f"no deep_coadd file for tract {tract}, patch {patch}, band {band} in {folder}")
    return files[0]


def coadd_cutout(ra, dec, band, size_arcsec, tract, patch, filename):
    """Square cutout (image, mask and variance planes) of a DP2 deep coadd; saved as data/<filename> (FITS).

    tract/patch: the sky-map cell that contains (ra, dec), e.g. from the Object table.
    nersc: read directly from the coadd FITS file (only the needed pixels are decompressed).
    rsp:   SIA search + SODA "cutout-sync-maskedimage" service (NOT TESTED).
    """
    path = data_path(filename)
    if path.exists():
        return path
    if SOURCE == "nersc":
        hdus = _nersc_cutout(ra, dec, band, size_arcsec, tract, patch)
        hdus.writeto(path.with_name("tmp_" + path.name), overwrite=True)
    else:
        content = _rsp_cutout(ra, dec, band, size_arcsec, tract, patch)
        path.with_name("tmp_" + path.name).write_bytes(content)
    path.with_name("tmp_" + path.name).rename(path)
    print(f"saved {filename} ({path.stat().st_size / 1e6:.2f} MB)")
    return path


def _nersc_cutout(ra, dec, band, size_arcsec, tract, patch):
    from astropy.io import fits
    from astropy.wcs import WCS
    source_file = coadd_file(tract, patch, band)
    half = int(round(size_arcsec / PIXEL_SCALE / 2))
    out = fits.HDUList([fits.PrimaryHDU()])
    with fits.open(source_file) as hdul:
        out[0].header["ORIGFILE"] = source_file.name[:68]
        for key in ["TELESCOP", "INSTRUME"]:
            out[0].header[key] = hdul[0].header.get(key, "")
        wcs = WCS(hdul["IMAGE"].header)
        x, y = (float(v) for v in wcs.world_to_pixel_values(ra, dec))
        ny, nx = hdul["IMAGE"].shape
        x0, x1 = max(0, int(round(x)) - half), min(nx, int(round(x)) + half)
        y0, y1 = max(0, int(round(y)) - half), min(ny, int(round(y)) + half)
        if x1 <= x0 or y1 <= y0:
            raise ValueError("position is not inside this patch")
        for name in ["IMAGE", "MASK", "VARIANCE"]:
            hdu = hdul[name]
            data = hdu.section[y0:y1, x0:x1]             # decompress only these pixels
            header = wcs[y0:y1, x0:x1].to_header()       # WCS of the cutout
            for key, value in hdu.header.items():         # keep units and mask-plane definitions
                if key.startswith(("BUNIT", "MSK")):
                    header[key] = value
            out.append(fits.ImageHDU(data=data, header=header, name=name))
        # PSF model of the 150x150-pixel cell that contains the centre (deep coadds have one PSF per cell)
        psf = hdul["PSF"].data                            # shape (cells_y, cells_x, 35, 35)
        cell_y = min(int(y) // 150, psf.shape[0] - 1)
        cell_x = min(int(x) // 150, psf.shape[1] - 1)
        out.append(fits.ImageHDU(data=np.array(psf[cell_y, cell_x]), name="PSF"))
    return out


def _rsp_cutout(ra, dec, band, size_arcsec, tract, patch):
    """SODA cutout from the RSP, following the DP2 API tutorials 102.2 and 102.3 (NOT TESTED)."""
    import pyvo
    from pyvo.dal.adhoc import DatalinkResults, SodaQuery
    import astropy.units as u
    session = rsp_session()

    def _run():
        sia = pyvo.dal.SIA2Service(RSP_SIA_URL, session=session, check_baseurl=False)
        found = sia.search(pos=(ra, dec, 0.001), calib_level=3, dpsubtype="lsst.deep_coadd").to_table()
        rows = [row for row in found if str(row["lsst_band"] if "lsst_band" in found.colnames
                                            else row["em_filter_name"]).strip() == band]
        if "lsst_tract" in found.colnames:          # several overlapping patches: prefer the requested one
            same = [row for row in rows if int(row["lsst_tract"]) == int(tract) and int(row["lsst_patch"]) == int(patch)]
            rows = same or rows
        if not rows:
            raise RuntimeError(f"no {band}-band deep coadd found at ({ra}, {dec})")
        datalink = DatalinkResults.from_result_url(rows[0]["access_url"], session=session)
        soda = SodaQuery.from_resource(datalink, datalink.get_adhocservice_by_id("cutout-sync-maskedimage"),
                                       session=session)
        soda.circle = (ra * u.deg, dec * u.deg, size_arcsec / 2 * u.arcsec)
        content = soda.execute_stream().read()
        soda.raise_if_error()
        return content

    return retry(_run, what="RSP cutout")


def read_cutout(path):
    """Read a cutout saved by coadd_cutout(): returns a dict with image, mask, variance, wcs, mask_bits (and psf)."""
    from astropy.io import fits
    from astropy.wcs import WCS
    result = {}
    with fits.open(path) as hdul:
        names = [h.name for h in hdul]
        # SODA files may name/number extensions differently: fall back to HDU 1, 2, 3
        index = {plane: names.index(plane) if plane in names else default
                 for plane, default in [("IMAGE", 1), ("MASK", 2), ("VARIANCE", 3)]}
        result["image"] = hdul[index["IMAGE"]].data.astype(float)
        result["mask"] = hdul[index["MASK"]].data
        result["variance"] = hdul[index["VARIANCE"]].data.astype(float)
        result["wcs"] = WCS(hdul[index["IMAGE"]].header)
        mask_header = hdul[index["MASK"]].header
        result["mask_bits"] = {mask_header[k]: mask_header[k.replace("MSKN", "MSKM")]
                               for k in mask_header if k.startswith("MSKN")}
        result["psf"] = hdul["PSF"].data if "PSF" in names else None
    return result


# ---------------------------------------------------------------------------
# Column descriptions (public: the Rubin schema on GitHub)
# ---------------------------------------------------------------------------

def schema_columns():
    """Every DP2 catalogue column with its unit and description (public lsst/sdm_schemas file); data/dp2_schema_columns.csv."""
    path = data_path("dp2_schema_columns.csv")
    if path.exists():
        return pd.read_csv(path, keep_default_na=False)
    import requests
    import yaml
    text = retry(lambda: requests.get(SCHEMA_URL, timeout=60).text, what="schema download")
    rows = []
    for table in yaml.safe_load(text)["tables"]:
        for column in table["columns"]:
            rows.append({"table": table["name"], "column": column["name"],
                         "unit": column.get("ivoa:unit", ""), "datatype": column.get("datatype", ""),
                         "description": " ".join(str(column.get("description", "")).split())})
    frame = pd.DataFrame(rows)
    frame.to_csv(path, index=False)
    print(f"saved dp2_schema_columns.csv ({len(frame)} column descriptions)")
    return frame


def describe(columns, table="Object"):
    """Print the unit and description of some columns of a DP2 table (e.g. describe(['r_psfFlux']))."""
    schema = schema_columns()
    schema = schema[schema["table"] == table].set_index("column")
    for name in columns:
        if name in schema.index:
            row = schema.loc[name]
            unit = f" [{row['unit']}]" if row["unit"] else ""
            print(f"{name}{unit}: {row['description']}")
        else:
            print(f"{name}: (not in the {table} schema; columns added in the HATS files, e.g. <band>_psfMag, "
                  "are conversions of the flux columns)")


# ---------------------------------------------------------------------------
# Public comparison data: Gaia DR3, DESI DR1, SPT
# ---------------------------------------------------------------------------

GAIA_COLUMNS = ["source_id", "ra", "dec", "ra_error", "dec_error", "pmra", "pmdec", "pmra_error",
                "pmdec_error", "parallax", "ref_epoch", "phot_g_mean_mag", "phot_bp_mean_mag",
                "phot_rp_mean_mag", "ruwe"]


def gaia_cone(ra, dec, radius_deg, filename, max_g=21.0):
    """Gaia DR3 sources within radius_deg (ESA Gaia archive, public); saved as data/<filename> (.ecsv)."""
    def _make():
        from astroquery.gaia import Gaia
        Gaia.ROW_LIMIT = -1
        adql = (f"SELECT {', '.join(GAIA_COLUMNS)} FROM gaiadr3.gaia_source "
                f"WHERE 1 = CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {ra}, {dec}, {radius_deg})) "
                f"AND phot_g_mean_mag < {max_g}")
        return retry(lambda: Gaia.launch_job_async(adql, verbose=False).get_results(), what="Gaia query")
    return cached_table(filename, _make)


def gaia_rrlyrae_cone(ra, dec, radius_deg, filename):
    """Gaia DR3 RR Lyrae stars (vari_rrlyrae: classification and periods) within radius_deg; data/<filename>."""
    def _make():
        from astroquery.gaia import Gaia
        Gaia.ROW_LIMIT = -1
        adql = ("SELECT r.source_id, g.ra, g.dec, g.phot_g_mean_mag, r.best_classification, "
                "r.pf, r.p1_o, r.peak_to_peak_g "
                "FROM gaiadr3.vari_rrlyrae AS r JOIN gaiadr3.gaia_source AS g ON r.source_id = g.source_id "
                f"WHERE 1 = CONTAINS(POINT('ICRS', g.ra, g.dec), CIRCLE('ICRS', {ra}, {dec}, {radius_deg}))")
        return retry(lambda: Gaia.launch_job_async(adql, verbose=False).get_results(), what="Gaia RR Lyrae query")
    return cached_table(filename, _make)


DESI_PROGRAMS = [("main", "dark"), ("main", "bright"), ("sv1", "dark"), ("sv1", "bright"), ("sv1", "other"),
                 ("sv3", "dark"), ("sv3", "bright")]


def desi_dr1_cone(ra, dec, radius_deg, filename):
    """DESI DR1 redshifts (Redrock fits) within radius_deg; saved as data/<filename> (.parquet; public data).

    DESI stores its results in HEALPix pixels (nside 64, nested). We read the
    small 'redrock' file of each pixel that touches the cone, for the main
    survey and the survey-validation programmes. At NERSC the files are read
    from disk; elsewhere they are downloaded from data.desi.lbl.gov (~50 MB).
    """
    def _make():
        import healpy as hp
        import requests
        from astropy.io import fits
        pixels = hp.query_disc(64, hp.ang2vec(ra, dec, lonlat=True), np.radians(radius_deg),
                               nest=True, inclusive=True)
        parts = []
        for survey, program in DESI_PROGRAMS:
            for pix in pixels:
                rel = f"healpix/{survey}/{program}/{pix // 100}/{pix}/redrock-{survey}-{program}-{pix}.fits"
                local = DESI_DR1_NERSC / rel
                if DESI_DR1_NERSC.is_dir():
                    if not local.exists():
                        continue                 # this programme did not observe this pixel
                    hdul = fits.open(local)
                else:
                    resp = retry(requests.get, f"{DESI_DR1_URL}/{rel}", timeout=300, what=f"DESI {rel}")
                    if resp.status_code == 404:
                        continue
                    resp.raise_for_status()
                    hdul = fits.open(io.BytesIO(resp.content))
                with hdul:
                    z = hdul["REDSHIFTS"].data
                    fibermap = hdul["FIBERMAP"].data      # same row order as REDSHIFTS
                    part = pd.DataFrame({
                        "TARGETID": z["TARGETID"].astype(np.int64),
                        "RA": fibermap["TARGET_RA"].astype(float), "DEC": fibermap["TARGET_DEC"].astype(float),
                        "Z": z["Z"].astype(float), "ZERR": z["ZERR"].astype(float),
                        "ZWARN": z["ZWARN"].astype(np.int64), "DELTACHI2": z["DELTACHI2"].astype(float),
                        "SPECTYPE": np.char.strip(z["SPECTYPE"].astype(str)),
                        "SURVEY": survey, "PROGRAM": program})
                parts.append(part)
        frame = pd.concat(parts, ignore_index=True)
        frame = frame[sep_deg(ra, dec, frame["RA"], frame["DEC"]) < radius_deg]
        # the same target can be observed in several programmes: keep its most confident fit
        frame = frame.sort_values("DELTACHI2", ascending=False).drop_duplicates("TARGETID")
        return frame.reset_index(drop=True)
    return cached_frame(filename, _make)


def spt_lambda_file(path):
    """Download (once) a public SPT file from NASA LAMBDA; saved as data/<file name>."""
    return download(SPT_LAMBDA_URL + path, data_path(path.split("/")[-1]))


# ---------------------------------------------------------------------------
# Small helpers used by several notebooks
# ---------------------------------------------------------------------------

def match_radec(ra1, dec1, ra2, dec2, max_sep_arcsec=1.0):
    """For each position 1, the index of the nearest position 2 and the distance (arcsec).

    Returns (index, sep_arcsec, ok) where ok marks matches closer than max_sep_arcsec.
    """
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    c1 = SkyCoord(np.asarray(ra1, float) * u.deg, np.asarray(dec1, float) * u.deg)
    c2 = SkyCoord(np.asarray(ra2, float) * u.deg, np.asarray(dec2, float) * u.deg)
    index, sep, _ = c1.match_to_catalog_sky(c2)
    sep = sep.to(u.arcsec).value
    return index, sep, sep < max_sep_arcsec


def good_forced(lc):
    """True for forced measurements without warning flags (failed fit, saturation, edge, bad pixels, ...)."""
    bad = np.zeros(len(lc), dtype=bool)
    for name in ["psfFlux_flag", "pixelFlags_bad", "pixelFlags_edge", "pixelFlags_nodata",
                 "pixelFlags_saturatedCenter", "pixelFlags_suspectCenter", "pixelFlags_crCenter",
                 "pixelFlags_interpolatedCenter", "invalidPsfFlag"]:
        if name in lc:
            bad |= lc[name].to_numpy(dtype=bool)
    return ~bad & np.isfinite(lc["psfFlux"].to_numpy(float)) & np.isfinite(lc["psfFluxErr"].to_numpy(float))


# Shared COSMOS query. The cached table must have the same columns for all readers.
def cosmos_objects():
    """The complete two-arcminute Object sample from notebook 00."""
    ra, dec = 150.119, 2.206
    columns = ["objectId", "coord_ra", "coord_dec", "tract", "patch", "refBand", "refExtendedness", "ebv",
               "detect_isIsolated"]
    for band in ["g", "r", "i"]:
        columns += [f"{band}_{name}" for name in ["psfFlux", "psfFluxErr", "cModelFlux", "cModelFluxErr",
                                                  "kronFlux", "kronFluxErr", "gaap1p0Flux", "gaap1p0FluxErr",
                                                  "ap12Flux", "ap12FluxErr", "extendedness", "psfFlux_flag",
                                                  "pixelFlags_saturatedCenter", "pixelFlags_edge"]]
    for band in ["u", "z", "y"]:
        columns += [f"{band}_psfFlux", f"{band}_psfFluxErr", f"{band}_cModelFlux", f"{band}_cModelFluxErr"]
    return object_cone(ra, dec, 120, columns, "cosmos_2arcmin_object.parquet")


def cosmos_cutout(objects, band="r"):
    """Use the nearest object's tract and patch to extract the central arcminute."""
    ra, dec = 150.119, 2.206
    nearest = ((objects["coord_ra"] - ra) ** 2 + (objects["coord_dec"] - dec) ** 2).idxmin()
    tract, patch = int(objects.loc[nearest, "tract"]), int(objects.loc[nearest, "patch"])
    return coadd_cutout(ra, dec, band, 60, tract, patch, f"cosmos_deep_coadd_{band}_60as.fits")
