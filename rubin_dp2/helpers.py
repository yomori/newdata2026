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

# The same DESC copy also holds the original "Butler" files of DP2 (one Parquet or FITS file per tract,
# patch or visit), which include products that are not in HATS format: Source, ShearObject,
# IsolatedStarStellarMotions, SSObject/SSSource, Visit, visit_summary, survey property maps, ...
# Each product lives in one or more "run" folders; the patterns below find them without a broad search.
NERSC_RUCIO = Path("/global/cfs/cdirs/lsst/shared/rubin/rucio/dp2/LSSTCam")
NERSC_DRP = NERSC_RUCIO / "runs" / "DRP" / "DP2"
BUTLER_PATTERNS = {
    "visit_table": "v30_0_0/DM-53881/stage2/*/visit_table/*.parq",
    "visit_summary": "v30_0_0/DM-53881/stage2/*/visit_summary/{day_obs}/{band}/*/{visit}/*.fits",
    "source": "v30_0_0/DM-53881/stage4/*/source/{day_obs}/{band}/*/{visit}/*.parq",
    "isolated_star_stellar_motions": "v30_0_6/DM-53881/stage2/*/isolated_star_stellar_motions/{tract}/*.parq",
    "object_shear_all": "v30_0_8/DM-55060/stage3/*/object_shear_all/{tract}/*.parq",
    "object_scarlet_models": "v30_0_8/DM-55060/stage3/*/object_scarlet_models/{tract}/{patch}/*.scarlet",
    "deep_coadd_input_summary": "v30_0_8/DM-55060/stage3/*/deep_coadd_input_summary/*.parq",
    "ss_object": "v30_0_8/DM-55060/stage4/*/ss_object/*.parq",
    "ss_source": "v30_0_8/DM-55060/stage4/*/ss_source/*.parq",
    "property_map": "v30_0_8/DM-55060/stage3/*/{map_name}/{band}/*.hsp",
}
NERSC_PASSBANDS = NERSC_RUCIO / "calib" / "fgcmcal" / "DM-50154" / "standard_passband"


class NotAvailable(RuntimeError):
    """Raised when a DP2 product cannot be reached from the current SOURCE (e.g. a Butler-only product on the RSP API)."""


# Rubin Science Platform (RSP)
RSP_TAP_URL = "https://data.lsst.cloud/api/tap"
RSP_SIA_URL = "https://data.lsst.cloud/api/sia/dp2/query"
RSP_TAP_SCHEMA = "dp2"
# HATS (lsdb) files inside the RSP Notebook Aspect (first existing one is used)
RSP_HATS_CANDIDATES = [Path("/rubin/lsdb_data/dp2"), Path("/rubin/lsdb_data")]

# Public, non-Rubin data used for comparisons
DESI_DR1_NERSC = Path("/global/cfs/cdirs/desi/public/dr1/spectro/redux/iron")
DESI_DR1_URL = "https://data.desi.lbl.gov/public/dr1/spectro/redux/iron"
# Official column descriptions: lsst/sdm_schemas (dp2.yaml lists the DP2 columns, drp_base.yaml defines them).
# Pinned to a weekly tag so that the descriptions do not change under the notebooks.
SCHEMA_TAG = "w.2026.50"
SCHEMA_URL = f"https://raw.githubusercontent.com/lsst/sdm_schemas/{SCHEMA_TAG}/python/lsst/sdm/schemas/drp_base.yaml"
SCHEMA_DP2_URL = f"https://raw.githubusercontent.com/lsst/sdm_schemas/{SCHEMA_TAG}/python/lsst/sdm/schemas/dp2.yaml"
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
    out = {}                                           # build all columns first, then one DataFrame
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
    return pd.DataFrame(out, index=range(len(df)))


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
            raise NotAvailable("The DP2 photo-z are only available as HATS files: run at NERSC (lsst group) or "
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


def _rsp_cutout(ra, dec, band, size_arcsec, tract, patch, dpsubtype="lsst.deep_coadd", calib_level=3):
    """SODA cutout from the RSP, following the DP2 API tutorials 102.2 and 102.3 (NOT TESTED).

    dpsubtype: lsst.deep_coadd (default), lsst.template_coadd, lsst.visit_image or lsst.difference_image.
    """
    import pyvo
    from pyvo.dal.adhoc import DatalinkResults, SodaQuery
    import astropy.units as u
    session = rsp_session()

    def _run():
        sia = pyvo.dal.SIA2Service(RSP_SIA_URL, session=session, check_baseurl=False)
        query = {"pos": (ra, dec, 0.001), "dpsubtype": dpsubtype}
        if calib_level is not None:
            query["calib_level"] = calib_level
        found = sia.search(**query).to_table()
        rows = [row for row in found if str(row["lsst_band"] if "lsst_band" in found.colnames
                                            else row["em_filter_name"]).strip() == band]
        if tract is not None and "lsst_tract" in found.colnames:   # several overlapping patches: prefer the requested one
            same = [row for row in rows if int(row["lsst_tract"]) == int(tract) and int(row["lsst_patch"]) == int(patch)]
            rows = same or rows
        if not rows:
            raise RuntimeError(f"no {band}-band {dpsubtype} image found at ({ra}, {dec})")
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
        # one-line meaning of each mask plane (MSKDnnnn keywords; present in DP2 deep coadds)
        result["mask_descriptions"] = {mask_header[k]: mask_header.get(k.replace("MSKN", "MSKD"), "")
                                       for k in mask_header if k.startswith("MSKN")}
        result["psf"] = hdul["PSF"].data if "PSF" in names else None
    return result


# ---------------------------------------------------------------------------
# Column descriptions (public: the Rubin schema on GitHub)
# ---------------------------------------------------------------------------

def schema_columns():
    """Every column of every DP2 TAP table, with unit, data type and description; data/dp2_schema_columns.csv.

    Built from the public Rubin schema files on GitHub (lsst/sdm_schemas, tag SCHEMA_TAG):
    dp2.yaml lists which columns each DP2 table has, and drp_base.yaml holds their
    definitions. The result has exactly the columns of the DP2 TAP tables
    (e.g. 1,248 for Object, as on dp2.lsst.io).
    """
    path = data_path("dp2_schema_columns.csv")
    if path.exists():
        frame = pd.read_csv(path, keep_default_na=False)
        if "schema_version" in frame.columns:      # files from an older version of this function are rebuilt
            return frame
    import requests
    import yaml
    def _get(url):
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()                    # an HTTP error (e.g. 503) is retried, not parsed as YAML
        return resp.text

    dp2 = yaml.safe_load(retry(_get, SCHEMA_DP2_URL, what="schema download"))
    base = yaml.safe_load(retry(_get, SCHEMA_URL, what="schema download"))
    definitions = {t["name"]: {c["name"]: c for c in t["columns"]} for t in base["tables"]}
    rows = []
    for table in dp2["tables"]:
        for base_table, columns in table["columnRefs"]["base"].items():
            for name, override in columns.items():
                column = dict(definitions[base_table][name])
                column.update(override or {})
                rows.append({"table": table["name"], "column": name,
                             "unit": column.get("ivoa:unit", ""), "datatype": column.get("datatype", ""),
                             "description": " ".join(str(column.get("description", "")).split()),
                             "schema_version": f"dp2 {dp2.get('version', '')} ({SCHEMA_TAG})"})
    frame = pd.DataFrame(rows)
    frame.to_csv(path, index=False)
    print(f"saved dp2_schema_columns.csv ({len(frame)} columns in {frame['table'].nunique()} tables)")
    return frame


def schema_table(table):
    """The official columns of one DP2 TAP table (name, unit, datatype, description) as a DataFrame."""
    schema = schema_columns()
    out = schema[schema["table"] == table].drop(columns=["table", "schema_version"]).reset_index(drop=True)
    if out.empty:
        raise ValueError(f"no DP2 table called {table!r}; tables are: {sorted(schema['table'].unique())}")
    return out


def column_stems(table):
    """Columns of a DP2 table with the band prefix replaced by '{band}_' (one row per kind of column).

    Example: u_psfFlux ... y_psfFlux become one row '{band}_psfFlux' with n_bands = 6.
    """
    frame = schema_table(table)
    frame["stem"] = [("{band}_" + c[2:].replace(f"_{c[0]}_", "_{band}_")) if c[:2] in [f"{b}_" for b in BANDS] else c
                     for c in frame["column"]]
    frame["description"] = [d.replace(c[:2].rstrip("_") + "-band", "{band}-band") if s.startswith("{band}") else d
                            for c, s, d in zip(frame["column"], frame["stem"], frame["description"])]
    grouped = frame.groupby("stem", sort=False).agg(n_bands=("column", "size"), unit=("unit", "first"),
                                                    datatype=("datatype", "first"),
                                                    description=("description", "first")).reset_index()
    return grouped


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
            print(f"{name}: (not in the {table} TAP schema; the HATS files add a few columns, e.g. <band>_kronMag, "
                  "and the nested light curves add midpointMjdTai and psfMag: see https://docs.lsdb.io, "
                  "'About the EDP2 HATS Catalogs')")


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
    """Object table within 2' of the COSMOS centre (used by notebooks 00, 06 and 10); data/cosmos_2arcmin_object.parquet."""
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


# ---------------------------------------------------------------------------
# More DP2 products (download_data.py --examples fetches one small example of each; see DATA.md)
#
# At NERSC these read the original "Butler" files of the DESC copy (see
# BUTLER_PATTERNS). On the RSP, products that are in the TAP service are read
# with TAP (NOT TESTED); products that are only served by the Butler raise
# NotAvailable (use the Butler inside the RSP Notebook Aspect instead).
# ---------------------------------------------------------------------------

def day_obs_of(visit):
    """Observing night (YYYYMMDD) of a DP2 visit: the first 8 digits of the visit number (as in the Butler file paths)."""
    return int(str(int(visit))[:8])


def butler_file(dataset_type, **keys):
    """Path of one DP2 Butler file in the DESC copy at NERSC (searched only in the known run folders)."""
    if SOURCE != "nersc":
        raise NotAvailable(f"'{dataset_type}' is read from the Butler files of the NERSC copy; on the RSP use the "
                           "Butler in the Notebook Aspect (see dp2.lsst.io, 'Butler tips').")
    pattern = BUTLER_PATTERNS[dataset_type].format(**keys)
    files = sorted(NERSC_DRP.glob(pattern))
    if not files:
        raise FileNotFoundError(f"no {dataset_type} file matching {NERSC_DRP / pattern}")
    return files[-1]                     # several runs: the newest one


def _rsp_only(what):
    if SOURCE == "nersc":
        raise NotAvailable(f"{what} is only served by the RSP TAP service (no copy at NERSC).")


def _save_atomic(path, write):
    """Call write(tmp_path), then rename tmp_path to path (no half-written files after an interruption)."""
    tmp = path.with_name("tmp_" + path.name)
    write(tmp)
    tmp.rename(path)
    print(f"saved {path.name} ({path.stat().st_size / 1e6:.2f} MB)")
    return path


def _cone_filter(frame, ra, dec, radius_arcsec, ra_col="ra", dec_col="dec"):
    sep = sep_deg(ra, dec, frame[ra_col].to_numpy(float), frame[dec_col].to_numpy(float)) * 3600
    return frame[sep < radius_arcsec].reset_index(drop=True)


def _parquet_box(path, ra, dec, radius_arcsec, columns=None, ra_col="ra", dec_col="dec", extra=None):
    """Rows of a Parquet file inside a box around (ra, dec) (pyarrow reads only the needed columns)."""
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    radius = radius_arcsec / 3600
    cosdec = max(np.cos(np.radians(dec)), 1e-3)
    box = ((pc.field(dec_col) > dec - radius) & (pc.field(dec_col) < dec + radius) &
           (pc.field(ra_col) > ra - radius / cosdec) & (pc.field(ra_col) < ra + radius / cosdec))
    if extra is not None:
        box = box & extra
    return ds.dataset(path, format="parquet").to_table(columns=columns, filter=box).to_pandas()


# --- HATS sky maps (where the catalogue has rows) ---------------------------

def hats_skymap(collection, order, filename):
    """Copy the HATS sky map of a collection (number of rows per HEALPix pixel, nested order `order`) to data/.

    These small FITS files (skymap.<order>.fits) come with every HATS catalogue and
    make a quick footprint map. Orders 2, 4, 6 and 8 exist for DP2.
    """
    import shutil
    path = data_path(filename)
    if path.exists():
        return path
    base = hats_base()
    if base is None or not base.exists():
        raise NotAvailable("HATS files are only readable at NERSC (lsst group) or inside the RSP Notebook Aspect.")
    properties = dict(line.split("=", 1) for line in (base / collection / "collection.properties").read_text().splitlines()
                      if "=" in line and not line.startswith("#"))
    source = base / collection / properties["hats_primary_table_url"].strip() / f"skymap.{int(order)}.fits"
    return _save_atomic(path, lambda tmp: shutil.copyfile(source, tmp))


# --- Visit, Source, visit_summary -------------------------------------------

def visit_table(filename):
    """The whole DP2 Visit table (one row per visit, ~28,700 rows); data/<filename>."""
    def _make():
        if SOURCE == "nersc":
            return pd.read_parquet(butler_file("visit_table"))
        return rsp_tap(f"SELECT * FROM {RSP_TAP_SCHEMA}.Visit")
    return cached_frame(filename, _make)


def pick_ccd(ccds, ra, dec, band="r"):
    """(visit, detector) of a good CCD image: in `band`, from the visit with the smallest seeing, CCD nearest (ra, dec)."""
    one_band = ccds[ccds["band"] == band]
    best_visit = one_band.groupby("visitId")["seeing"].median().idxmin()
    rows = one_band[one_band["visitId"] == best_visit]
    nearest = sep_deg(ra, dec, rows["ra"].to_numpy(), rows["dec"].to_numpy()).argmin()
    return int(best_visit), int(rows["detector"].iloc[nearest])


def source_ccd(visit, detector, band, filename):
    """All Source columns for one CCD image (one visit, one detector); data/<filename>.

    nersc: from the Butler file of that visit (one Parquet file per visit, ~200 MB; only one CCD is kept).
    rsp:   TAP query on Source (NOT TESTED).
    """
    def _make():
        if SOURCE == "nersc":
            import pyarrow.compute as pc
            import pyarrow.dataset as ds
            path = butler_file("source", day_obs=day_obs_of(visit), band=band, visit=int(visit))
            table = ds.dataset(path, format="parquet").to_table(filter=pc.field("detector") == int(detector))
            return table.to_pandas()
        return rsp_tap(f"SELECT * FROM {RSP_TAP_SCHEMA}.Source WHERE visit = {int(visit)} AND detector = {int(detector)}")
    return cached_frame(filename, _make)


def visit_summary_table(visit, band, filename):
    """The per-detector table of a visit_summary file (FITS, one row per CCD of the visit); data/<filename>.

    visit_summary is a Butler-only product. Its first table HDU (kept here) holds the
    summary numbers and the sky corners of every CCD; the other HDUs hold the PSF
    models, WCS and calibration objects (readable only with the LSST software) and
    are dropped to keep the file small.
    """
    from astropy.io import fits
    path = data_path(filename)
    if path.exists():
        return path
    source = butler_file("visit_summary", day_obs=day_obs_of(visit), band=band, visit=int(visit))
    with fits.open(source) as hdul:
        out = fits.HDUList([fits.PrimaryHDU(header=hdul[0].header), fits.BinTableHDU(hdul[1].data, hdul[1].header)])
        out[0].header["ORIGFILE"] = source.name[:68]
        for number, hdu in enumerate(hdul):            # remember what the original file contained
            rows = f", {hdu.header['NAXIS2']} rows" if hdu.header.get("XTENSION") == "BINTABLE" else ""
            out[0].header.add_history(f"original HDU {number}: {hdu.name or '(no name)'}{rows}")
        return _save_atomic(path, lambda tmp: out.writeto(tmp))


# --- the full deep coadd file ------------------------------------------------

def deep_coadd_file(tract, patch, band, filename, ra=None, dec=None):
    """One complete DP2 deep_coadd file (all 14 HDUs, ~35 MB); data/<filename>.

    nersc: a copy of the file from the DESC copy.
    rsp:   SIA search at (ra, dec), a position inside the patch, + DataLink download of the
           full file (API tutorial 102.2; NOT TESTED).
    """
    import shutil
    path = data_path(filename)
    if path.exists():
        return path
    if SOURCE == "nersc":
        source = coadd_file(tract, patch, band)
        return _save_atomic(path, lambda tmp: shutil.copyfile(source, tmp))
    return _save_atomic(path, lambda tmp: tmp.write_bytes(_rsp_full_image("lsst.deep_coadd", band, tract=tract,
                                                                             patch=patch, ra=ra, dec=dec)))


def _rsp_full_image(subtype, band, tract=None, patch=None, ra=None, dec=None):
    """Download a whole image file from the RSP via SIA + DataLink (NOT TESTED)."""
    import pyvo
    from pyvo.dal.adhoc import DatalinkResults
    session = rsp_session()
    if ra is None or dec is None:
        raise ValueError("on the RSP, give ra and dec of a position inside the image")

    def _run():
        sia = pyvo.dal.SIA2Service(RSP_SIA_URL, session=session, check_baseurl=False)
        found = sia.search(pos=(ra, dec, 0.001), dpsubtype=subtype).to_table()
        rows = [r for r in found if str(r["lsst_band"] if "lsst_band" in found.colnames else r["em_filter_name"]).strip() == band]
        if tract is not None and "lsst_tract" in found.colnames:
            rows = [r for r in rows if int(r["lsst_tract"]) == int(tract) and int(r["lsst_patch"]) == int(patch)] or rows
        if not rows:
            raise RuntimeError(f"no {subtype} image in band {band} at ({ra}, {dec})")
        datalink = DatalinkResults.from_result_url(rows[0]["access_url"], session=session)
        resp = session.get(datalink.getrecord(0).get("access_url"), timeout=600)
        resp.raise_for_status()
        return resp.content

    return retry(_run, what="RSP image download")


def rsp_image_cutout(subtype, ra, dec, band, size_arcsec, filename, calib_level=None):
    """A cutout of any DP2 image type from the RSP SODA service; data/<filename>. NOT TESTED.

    subtype: 'lsst.deep_coadd', 'lsst.template_coadd', 'lsst.visit_image', 'lsst.difference_image'
    (dp2.lsst.io image pages). Visit, difference and template images are part of the
    full DP2 release (planned for 15 December 2026); the NERSC copy does not have them.
    """
    path = data_path(filename)
    if path.exists():
        return path
    if SOURCE == "nersc":
        raise NotAvailable(f"{subtype} images are not in the NERSC copy (it holds the Early DP2 deep coadds only). "
                           "Use SOURCE='rsp' after the full DP2 release.")
    content = _rsp_cutout(ra, dec, band, size_arcsec, None, None, dpsubtype=subtype, calib_level=calib_level)
    return _save_atomic(path, lambda tmp: tmp.write_bytes(content))


# --- survey property maps (HealSparse) ----------------------------------------

PROPERTY_MAPS = {   # map name -> (description, unit), from dp2.lsst.io "Survey property maps"
    "deepCoadd_exposure_time_consolidated_map_sum": ("Total exposure time accumulated per sky position", "s"),
    "deepCoadd_epoch_consolidated_map_min": ("Earliest observation epoch", "MJD"),
    "deepCoadd_epoch_consolidated_map_max": ("Latest observation epoch", "MJD"),
    "deepCoadd_epoch_consolidated_map_mean": ("Mean observation epoch", "MJD"),
    "deepCoadd_psf_size_consolidated_map_weighted_mean": ("Weighted mean PSF width (determinant radius)", "pixel"),
    "deepCoadd_psf_e1_consolidated_map_weighted_mean": ("Weighted mean PSF ellipticity e1", ""),
    "deepCoadd_psf_e2_consolidated_map_weighted_mean": ("Weighted mean PSF ellipticity e2", ""),
    "deepCoadd_psf_maglim_consolidated_map_weighted_mean": ("Weighted mean 5-sigma PSF magnitude limit", "mag(AB)"),
    "deepCoadd_sky_background_consolidated_map_weighted_mean": ("Weighted mean sky background", "nJy"),
    "deepCoadd_sky_noise_consolidated_map_weighted_mean": ("Weighted mean standard deviation of the sky", "nJy"),
    "deepCoadd_dcr_dra_consolidated_map_weighted_mean": ("DCR-induced shift in RA (proportionality factor)", ""),
    "deepCoadd_dcr_ddec_consolidated_map_weighted_mean": ("DCR-induced shift in Dec (proportionality factor)", ""),
    "deepCoadd_dcr_e1_consolidated_map_weighted_mean": ("DCR-induced change in PSF e1 (proportionality factor)", ""),
    "deepCoadd_dcr_e2_consolidated_map_weighted_mean": ("DCR-induced change in PSF e2 (proportionality factor)", ""),
}


def property_map_coverage(filename, map_name="deepCoadd_psf_maglim_consolidated_map_weighted_mean"):
    """Which coarse HEALPix pixels (nside 32, nested) hold deep-coadd data, per band; data/<filename>.

    Reads only the small coverage index of each HealSparse map (needs the healsparse package).
    """
    def _make():
        import healsparse
        rows = []
        for band in BANDS:
            cov = healsparse.HealSparseCoverage.read(butler_file("property_map", map_name=map_name, band=band))
            pixels = np.flatnonzero(cov.coverage_mask)
            rows.append(pd.DataFrame({"band": band, "nside": cov.nside_coverage, "pixel": pixels}))
        return pd.concat(rows, ignore_index=True)
    return cached_frame(filename, _make)


def property_map_region(map_name, band, ra, dec, filename, nside_out=4096):
    """Values of one survey property map in the coarse pixel (nside 32, ~1.8 deg wide) that contains (ra, dec).

    The map (nside 32768, ~6" pixels) is averaged down to nside_out and saved as
    data/<filename> (Parquet: HEALPix pixel number at nside_out, nested; ra; dec; value).
    Unit and description are in PROPERTY_MAPS. Butler-only product: NERSC route only.
    """
    def _make():
        import healsparse
        import hpgeom
        source = butler_file("property_map", map_name=map_name, band=band)
        coverage_pixel = int(hpgeom.angle_to_pixel(32, ra, dec))
        full = healsparse.HealSparseMap.read(source, pixels=[coverage_pixel])
        small = full.degrade(nside_out, reduction="mean")
        pixels = small.valid_pixels
        pra, pdec = hpgeom.pixel_to_angle(nside_out, pixels)
        return pd.DataFrame({"pixel": pixels, "ra": pra, "dec": pdec, "value": small.get_values_pix(pixels)})
    return cached_frame(filename, _make)


# --- coadd provenance, deblender models, passbands ---------------------------

def deep_coadd_inputs(tract, patch, filename):
    """Rows of deep_coadd_input_summary for one patch (which visit/detector images went into it); data/<filename>."""
    def _make():
        import pyarrow.compute as pc
        import pyarrow.dataset as ds
        dataset = ds.dataset(butler_file("deep_coadd_input_summary"), format="parquet")
        return dataset.to_table(filter=(pc.field("tract") == int(tract)) & (pc.field("patch") == int(patch))).to_pandas()
    return cached_frame(filename, _make)


def tract_pixel(ra, dec, tract, patch, band="r"):
    """(x, y) position of (ra, dec) in the pixel grid of the whole tract, using the WCS of a deep_coadd file.

    Deep coadd files store their offset inside the tract as a second, linear WCS
    ('A': CRVAL1A, CRVAL2A); scarlet models and provenance polygons use tract pixels.
    """
    from astropy.io import fits
    from astropy.wcs import WCS
    header = fits.getheader(coadd_file(tract, patch, band), "IMAGE")
    x, y = WCS(header).world_to_pixel_values(ra, dec)
    return float(x) + header["CRVAL1A"] - header["CRPIX1A"] + 1, float(y) + header["CRVAL2A"] - header["CRPIX2A"] + 1


def scarlet_blend_sample(tract, patch, filename, ra=None, dec=None, min_sources=3, max_sources=8, max_size=80):
    """One deblended 'blend' from object_scarlet_models, saved as a tiny zip in the original layout; data/<filename>.

    The original file (one per patch, ~17 MB) is a zip archive with one JSON document per
    parent footprint, plus 'metadata' (band order, PSF) and 'version'. Parents that were split
    into several sources have blend_type 'hierarchical'; isolated objects store only their
    footprint ('span_array'). We keep 'version', 'metadata' and one hierarchical parent with min_sources..max_sources deblended sources and a footprint no larger
    than max_size pixels: the one nearest to (ra, dec) if given, else the first in name order.
    """
    import json
    import zipfile
    path = data_path(filename)
    if path.exists():
        return path
    source = butler_file("object_scarlet_models", tract=int(tract), patch=int(patch))
    target = tract_pixel(ra, dec, tract, patch) if ra is not None else None
    with zipfile.ZipFile(source) as archive:
        chosen, best = None, np.inf
        for name in sorted(n for n in archive.namelist() if n.isdigit()):
            blend = json.loads(archive.read(name))
            if blend.get("blend_type") != "hierarchical":     # isolated objects only store their footprint
                continue
            n_sources = sum(len(child["sources"]) for child in blend["children"].values())
            (height, width), (y0, x0) = blend["metadata"]["spans_shape"], blend["metadata"]["origin"]
            if not (min_sources <= n_sources <= max_sources and max(height, width) <= max_size):
                continue
            distance = 0.0 if target is None else np.hypot(x0 + width / 2 - target[0], y0 + height / 2 - target[1])
            if distance < best:
                chosen, best = name, distance
                if target is None:
                    break
        if chosen is None:
            raise RuntimeError("no blend matched the selection")

        def _write(tmp):
            with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as out:
                for name in ["version", "metadata", chosen]:
                    out.writestr(name, archive.read(name))
        return _save_atomic(path, _write)


def standard_passbands(filename):
    """The six DP2 standard passbands (full-system throughput vs wavelength, ugrizy) in one table; data/<filename>."""
    def _make():
        if SOURCE != "nersc":
            raise NotAvailable("standard_passband is a Butler-only product (Notebook Aspect of the RSP).")
        parts = []
        for band in BANDS:
            files = sorted((NERSC_PASSBANDS / band).glob("standard_passband_*.parq"))
            part = pd.read_parquet(files[-1])
            part.insert(0, "band", band)
            parts.append(part)
        return pd.concat(parts, ignore_index=True)
    return cached_frame(filename, _make)


# --- ShearObject, IsolatedStarStellarMotions ---------------------------------

def shear_cone(ra, dec, radius_arcsec, tract, filename):
    """ShearObject rows (all 67 columns, all five metadetection 'metaStep' copies) within a cone; data/<filename>.

    nersc: from the Butler file object_shear_all of `tract`. rsp: TAP (NOT TESTED).
    """
    def _make():
        if SOURCE == "nersc":
            frame = _parquet_box(butler_file("object_shear_all", tract=int(tract)), ra, dec, radius_arcsec)
            return _cone_filter(frame, ra, dec, radius_arcsec)
        return rsp_tap(cone_adql("ShearObject", "ra", "dec", ["*"], ra, dec, radius_arcsec))
    return cached_frame(filename, _make)


def stellar_motions_cone(ra, dec, radius_arcsec, tract, filename):
    """IsolatedStarStellarMotions rows (positions, proper motions, parallaxes) within a cone; data/<filename>.

    In the Butler file `ra` runs from -180 to +180 deg (dp2.lsst.io known issue); here it is
    converted to 0..360 deg as in TAP. rsp: TAP (NOT TESTED).
    """
    def _make():
        if SOURCE == "nersc":
            frame = pd.read_parquet(butler_file("isolated_star_stellar_motions", tract=int(tract)))
            frame["ra"] = np.mod(frame["ra"], 360.0)
            return _cone_filter(frame, ra, dec, radius_arcsec)
        return rsp_tap(cone_adql("IsolatedStarStellarMotions", "ra", "dec", ["*"], ra, dec, radius_arcsec))
    return cached_frame(filename, _make)


# --- Solar System tables -----------------------------------------------------

def ss_object_sample(filename, every=50):
    """Every `every`-th row of SSObject (all 80 columns) plus the most-observed object; data/<filename>."""
    def _make():
        if SOURCE == "nersc":
            table = pd.read_parquet(butler_file("ss_object"))
            keep = np.zeros(len(table), dtype=bool)
            keep[::every] = True
            keep[int(table["nObs"].to_numpy().argmax())] = True
            return table[keep].reset_index(drop=True)
        sample = rsp_tap(f"SELECT TOP 6000 * FROM {RSP_TAP_SCHEMA}.SSObject")
        top = rsp_tap(f"SELECT TOP 1 * FROM {RSP_TAP_SCHEMA}.SSObject ORDER BY nObs DESC")
        return pd.concat([sample, top], ignore_index=True).drop_duplicates("ssObjectId")
    return cached_frame(filename, _make)


def ss_sources_of(ss_object_id, filename):
    """All SSSource rows (one per detection) of one Solar System object; data/<filename>."""
    def _make():
        if SOURCE == "nersc":
            import pyarrow.compute as pc
            import pyarrow.dataset as ds
            dataset = ds.dataset(butler_file("ss_source"), format="parquet")
            return dataset.to_table(filter=pc.field("ssObjectId") == int(ss_object_id)).to_pandas()
        return rsp_tap(f"SELECT * FROM {RSP_TAP_SCHEMA}.SSSource WHERE ssObjectId = {int(ss_object_id)}")
    return cached_frame(filename, _make)


# --- TAP-only tables (RSP) -----------------------------------------------------

def rsp_table_sample(table, filename, where="", top=100):
    """A few rows of a table that exists only in the RSP TAP service (mpc_orbits, CoaddPatches, ...). NOT TESTED."""
    def _make():
        _rsp_only(f"The {table} table")
        return rsp_tap(f"SELECT TOP {int(top)} * FROM {RSP_TAP_SCHEMA}.{table} {where}")
    return cached_frame(filename, _make)


# --- the COSMOS examples (shared with download_data.py) ----------------------

COSMOS_CENTER = (150.119, 2.206)


def cosmos_tract_patch(objects):
    """Tract and patch of the Object nearest to the COSMOS centre (from the 2' Object sample, cosmos_objects())."""
    ra, dec = COSMOS_CENTER
    nearest = ((objects["coord_ra"] - ra) ** 2 + (objects["coord_dec"] - dec) ** 2).idxmin()
    return int(objects.loc[nearest, "tract"]), int(objects.loc[nearest, "patch"])


# ---------------------------------------------------------------------------
# Samples shared by the short exercises (01-14). Each returns a cached table, so the
# notebooks and download_data.py read the same files.
# ---------------------------------------------------------------------------

EDFS_A = (59.2, -49.2)          # centre of the deep drilling field "EDFS a" (DP2 observations page, Table 2)
EDFS_CENTER = (61.2, -48.5)     # between the "EDFS a" and "EDFS b" pointings


def cosmos_objects_12arcmin():
    """Object table within 12' of the COSMOS centre: positions, star/galaxy columns, and per band
    (ugrizy) the PSF and cModel fluxes, extendedness and three flags; data/cosmos_12arcmin_object.parquet."""
    ra, dec = COSMOS_CENTER
    columns = ["objectId", "coord_ra", "coord_dec", "refBand", "refExtendedness", "refSizeExtendedness",
               "ebv", "detect_isIsolated", "r_epoch"]
    for band in BANDS:
        columns += [f"{band}_{name}" for name in ["psfFlux", "psfFluxErr", "cModelFlux", "cModelFluxErr",
                                                  "extendedness", "psfFlux_flag", "pixelFlags_saturatedCenter",
                                                  "pixelFlags_edge"]]
    return object_cone(ra, dec, 12 * 60, columns, "cosmos_12arcmin_object.parquet")


def cosmos_photoz_18arcmin():
    """DP2 photo-z (all six methods) within 18' of the COSMOS centre, joined by objectId with a few Object
    columns. Adds i_mag, the i-band magnitude from the 1" GAaP flux (the flux the photo-z were computed from)."""
    ra, dec = COSMOS_CENTER
    photoz = photoz_cone(ra, dec, 18 * 60, "cosmos_18arcmin_photoz.parquet")
    columns = ["objectId", "coord_ra", "coord_dec", "refExtendedness", "i_gaap1p0Flux", "i_gaap1p0FluxErr",
               "i_cModelFlux", "i_psfFlux_flag", "i_pixelFlags_saturatedCenter"]
    objects = object_cone(ra, dec, 18 * 60, columns, "cosmos_18arcmin_object_pz.parquet")
    dp2 = photoz.merge(objects, on="objectId", how="inner")
    dp2["i_mag"] = njy_to_abmag(dp2["i_gaap1p0Flux"])
    return dp2


def spt_clusters():
    """The public SPT-3G cluster catalogue of the Euclid Deep Field South (Archipley et al. 2025, NASA LAMBDA).

    Columns used in the notebooks: iau_name, ra, dec, xi (SZ detection significance), redshift,
    specz (1 = spectroscopic redshift). Adds `label`, a short name used for file names.
    """
    from astropy.table import Table
    path = spt_lambda_file("spt_3g_euclid/spt3g_edfs_cluster_catalog_A25.fits")
    spt = Table.read(path).to_pandas()
    spt["iau_name"] = spt["iau_name"].str.decode("utf-8").str.strip()      # FITS text columns arrive as bytes
    spt["label"] = ["spt_" + name.split()[-1].lower().replace("-", "m") for name in spt["iau_name"]]
    return spt


def cluster_objects(cluster):
    """DP2 Objects within 6' of an SPT cluster (one row of spt_clusters()): positions, tract/patch,
    refExtendedness, i-band cModel flux and 1" GAaP fluxes in g r i z; data/<label>_6arcmin_object.parquet."""
    columns = ["objectId", "coord_ra", "coord_dec", "tract", "patch", "refExtendedness", "i_cModelFlux", "i_cModel_flag"]
    for band in ["g", "r", "i", "z"]:
        columns += [f"{band}_gaap1p0Flux", f"{band}_gaap1p0FluxErr", f"{band}_gaapFlux_flag"]
    return object_cone(cluster["ra"], cluster["dec"], 360, columns, f"{cluster['label']}_6arcmin_object.parquet")


def cluster_images(cluster, bands=("g", "r", "i"), size_arcsec=100):
    """Deep-coadd cutouts (nJy per pixel) centred on an SPT cluster, one per band, trimmed to the same shape.

    Returns a dict band -> 2-D image. The tract and patch come from the Object nearest to the cluster
    position; the files are data/<label>_deep_coadd_<band>_<size>as.fits.
    """
    objects = cluster_objects(cluster)
    nearest = int(np.argmin(sep_deg(cluster["ra"], cluster["dec"], objects["coord_ra"], objects["coord_dec"])))
    tract, patch = objects["tract"].iloc[nearest], objects["patch"].iloc[nearest]
    images = {}
    for band in bands:
        path = coadd_cutout(cluster["ra"], cluster["dec"], band, size_arcsec, tract, patch,
                            f"{cluster['label']}_deep_coadd_{band}_{size_arcsec}as.fits")
        images[band] = read_cutout(path)["image"]
    ny = min(image.shape[0] for image in images.values())
    nx = min(image.shape[1] for image in images.values())
    return {band: image[:ny, :nx] for band, image in images.items()}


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
