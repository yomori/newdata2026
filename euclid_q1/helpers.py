"""Download and plumbing helpers shared by the Euclid Q1 notebooks and download_data.py.

Every function that touches the network saves its result in the data folder
and, when called again, reads the saved copy instead. The notebooks and
download_data.py call the same functions, so the file names are identical and
the notebooks can run offline once the data are downloaded.

The science steps (selections, plots, measurements) stay in the notebooks.
"""

import gzip
import json
import time
import warnings
from pathlib import Path

import healpy as hp
import numpy as np
import requests
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.table import Table
import astropy.units as u

# Downloads go into a "data" folder next to the notebooks (and this file).
# download_data.py --outdir changes this with set_data_dir().
DATA_DIR = Path(__file__).resolve().parent / "data"

# Public endpoints
IRSA_HOST = "https://irsa.ipac.caltech.edu"
IRSA_TAP_URL = IRSA_HOST + "/TAP"
MER_COLLECTION = "euclid_DpdMerBksMosaic"       # Q1 MER mosaics (SIA collection)
SPECTRUM_DATASET = "euclid_combspec"           # Q1 SIR 1D spectra (spectrumDM service)
S3_BUCKET = "nasa-irsa-euclid-q1"
Q1_MOC_URL = "https://alasky.cds.unistra.fr/Euclid/Q1/CDS_P_Euclid_Q1_VIS/Moc.fits"
VIZIER_SERVERS = ["vizier.cds.unistra.fr", "vizier.cfa.harvard.edu"]   # main CDS server, then a mirror
SPT_LAMBDA_URL = "https://lambda.gsfc.nasa.gov/data/suborbital/SPT/"            # NASA LAMBDA archive of SPT data


# ---------------------------------------------------------------------------
# Basic plumbing
# ---------------------------------------------------------------------------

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

    Archive services sometimes time out or return 502 errors for a minute or
    two, so a few retries usually fix things.
    """
    for attempt in range(1, tries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as err:  # we really do want to catch everything here
            if attempt == tries:
                raise RuntimeError(
                    f"{what} failed {tries} times. The archive may be down or slow, or you may be offline; "
                    f"try again later. Last error: {err}"
                ) from err
            print(f"{what} failed (attempt {attempt}/{tries}): {err}\n  retrying in {wait} s ...")
            time.sleep(wait)


def download(url, path, timeout=600):
    """Download url to path, unless path already exists (a simple cache)."""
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
        tmp.rename(path)  # only rename once the download is complete

    retry(_get, what=f"download of {path.name}")
    print(f"downloaded {path.name} ({path.stat().st_size / 1e6:.1f} MB)")
    return path


def cached_table(filename, make_table):
    """Read data/<filename> if it exists; otherwise call make_table(), save the result and return it."""
    path = data_path(filename)
    if path.exists():
        return Table.read(path)
    table = make_table()
    table.meta = {}                                   # drop service metadata we do not need
    for name in table.colnames:                       # text columns from web services are 'object' type
        if table[name].dtype == object:
            table[name] = [str(value) for value in table[name]]
    tmp = path.with_name("tmp_" + path.name)          # write to a temporary name first, so an interrupted
    table.write(tmp, overwrite=True)                  # run never leaves a half-written file behind
    tmp.rename(path)
    print(f"saved {filename} ({len(table)} rows)")
    return table


def cached_json(filename, make_dict):
    """Like cached_table, for a small dictionary of numbers saved as JSON."""
    path = data_path(filename)
    if path.exists():
        return json.loads(path.read_text())
    result = make_dict()
    tmp = path.with_name("tmp_" + path.name)
    tmp.write_text(json.dumps(result, indent=1))
    tmp.rename(path)
    print(f"saved {filename}")
    return result


# ---------------------------------------------------------------------------
# Catalogue services (TAP, VizieR)
# ---------------------------------------------------------------------------

def irsa_tap(adql):
    """Run an ADQL query on the IRSA TAP service and return an astropy Table (not cached)."""
    from astroquery.ipac.irsa import Irsa
    return retry(lambda: Irsa.query_tap(adql).to_table(), what="IRSA TAP query")


def irsa_tap_upload(adql, name, table):
    """Run an ADQL query that uses an uploaded table, TAP_UPLOAD.<name> (not cached).

    Note: the IRSA server accepts numeric upload columns, not text columns.
    """
    import pyvo
    service = pyvo.dal.TAPService(IRSA_TAP_URL)
    return retry(lambda: service.run_sync(adql, uploads={name: table}).to_table(),
                 what="IRSA TAP query with upload")


def cached_tap(filename, adql):
    """Run an ADQL query once and keep the result in data/<filename>."""
    return cached_table(filename, lambda: irsa_tap(adql))


# Columns we take from the MER catalogue (m) and the photo-z catalogue (p).
MER_PHZ_COLUMNS = [
    "m.object_id", "m.ra", "m.dec", "m.tileid", "m.segmentation_map_id", "m.vis_det",
    "m.flux_detection_total", "m.fluxerr_detection_total", "m.flux_vis_psf",
    "m.flux_g_ext_decam_templfit", "m.flux_r_ext_decam_templfit",
    "m.flux_i_ext_decam_templfit", "m.flux_z_ext_decam_templfit",
    "m.flux_y_templfit", "m.flux_j_templfit", "m.flux_h_templfit",
    "m.point_like_prob", "m.spurious_prob", "m.det_quality_flag",
    "p.phz_median", "p.phz_70_int1", "p.phz_70_int2", "p.phz_90_int1", "p.phz_90_int2",
    "p.phz_classification", "p.phz_flags",
]


def mer_phz_cone_adql(coord, radius, extra_where=""):
    """ADQL text: MER objects within `radius` of `coord`, joined with their photo-z."""
    return (
        f"SELECT {', '.join(MER_PHZ_COLUMNS)}\n"
        "FROM euclid_q1_mer_catalogue AS m\n"
        "JOIN euclid_q1_phz_photo_z AS p ON m.object_id = p.object_id\n"
        f"WHERE CONTAINS(POINT('ICRS', m.ra, m.dec), "
        f"CIRCLE('ICRS', {coord.ra.deg:.6f}, {coord.dec.deg:.6f}, {radius.to_value(u.deg):.6f})) = 1"
        + (f"\n  {extra_where}" if extra_where else "")
    )


def mer_phz_cone(coord, radius, label, extra_where=""):
    """MER + PHZ catalogue in a circle, saved as data/<label>_mer_phz.ecsv."""
    return cached_tap(f"{label}_mer_phz.ecsv", mer_phz_cone_adql(coord, radius, extra_where))


def _id_table(object_ids):
    return Table({"object_id": np.asarray(object_ids, dtype=np.int64)})


def rows_for_objects(table_name, columns, object_ids, filename, extra_where=""):
    """Rows of an IRSA table for a list of object IDs (uploaded to the server), saved in data/<filename>."""
    adql = (f"SELECT {', '.join('t.' + c for c in columns)} "
            f"FROM {table_name} AS t, TAP_UPLOAD.ids AS i "
            f"WHERE t.object_id = i.object_id {extra_where}")
    return cached_table(filename, lambda: irsa_tap_upload(adql, "ids", _id_table(object_ids)))


def spe_for_objects(object_ids, label):
    """Best (rank 0) Euclid spectroscopic redshift of each object, saved as data/<label>_spe.ecsv."""
    columns = ["object_id", "spe_z", "spe_z_err", "spe_z_prob", "spe_z_rel"]
    return rows_for_objects("euclid_q1_spectro_zcatalog_spe_galaxy_candidates", columns, object_ids,
                            f"{label}_spe.ecsv", "AND t.spe_rank = 0")


def phz_for_objects(object_ids, label):
    """Photo-z of each object, saved as data/<label>_phz.ecsv."""
    columns = ["object_id", "phz_median", "phz_70_int1", "phz_70_int2", "phz_classification", "phz_flags"]
    return rows_for_objects("euclid_q1_phz_photo_z", columns, object_ids, f"{label}_phz.ecsv")


def halpha_lines_for_objects(object_ids, label):
    """H-alpha line measurements (rank-0 redshift solution), saved as data/<label>_halpha.ecsv."""
    columns = ["object_id", "spe_line_snr_gf", "spe_line_flux_gf", "spe_line_flux_err_gf",
               "spe_line_central_wl_gf", "spe_line_ew_gf"]
    return rows_for_objects("euclid_q1_spe_lines_line_features", columns, object_ids, f"{label}_halpha.ecsv",
                            "AND t.spe_rank = 0 AND t.spe_line_name = 'Halpha'")


def match_to_mer(ra, dec, label, radius=1 * u.arcsec):
    """Cross-match a list of positions with the MER catalogue on the server.

    Returns (and saves as data/<label>_mer_match.ecsv) one row per match, with
    `idx` = position in the input list.
    """
    upload = Table({"idx": np.arange(len(ra)), "ra": np.asarray(ra, float), "dec": np.asarray(dec, float)})
    adql = ("SELECT u.idx, m.object_id, m.ra, m.dec, m.vis_det, m.flux_detection_total, m.point_like_prob "
            "FROM TAP_UPLOAD.pos AS u, euclid_q1_mer_catalogue AS m "
            "WHERE CONTAINS(POINT('ICRS', m.ra, m.dec), "
            f"CIRCLE('ICRS', u.ra, u.dec, {radius.to_value(u.deg):.7f})) = 1")
    return cached_table(f"{label}_mer_match.ecsv", lambda: irsa_tap_upload(adql, "pos", upload))


def count_mer_near(ra, dec, label, radius=1 * u.arcmin):
    """Number of MER catalogue objects within `radius` of each position (0 = outside Q1).

    Saved as data/<label>_mer_counts.ecsv with columns idx, n_objects.
    """
    upload = Table({"idx": np.arange(len(ra)), "ra": np.asarray(ra, float), "dec": np.asarray(dec, float)})
    adql = ("SELECT u.idx, COUNT(*) AS n_objects FROM TAP_UPLOAD.pos AS u, euclid_q1_mer_catalogue AS m "
            "WHERE CONTAINS(POINT('ICRS', m.ra, m.dec), "
            f"CIRCLE('ICRS', u.ra, u.dec, {radius.to_value(u.deg):.6f})) = 1 GROUP BY u.idx")
    found = cached_table(f"{label}_mer_counts.ecsv", lambda: irsa_tap_upload(adql, "pos", upload))
    counts = np.zeros(len(ra), dtype=int)
    counts[np.asarray(found["idx"], int)] = found["n_objects"]
    return counts


def mer_columns():
    """Names and descriptions of the MER catalogue columns, saved as data/euclid_q1_mer_catalogue_columns.ecsv."""
    def make():
        from astroquery.ipac.irsa import Irsa
        columns = retry(Irsa.list_columns, catalog="euclid_q1_mer_catalogue", what="column list")
        return Table({"name": list(columns.keys()), "description": list(columns.values())})
    return cached_table("euclid_q1_mer_catalogue_columns.ecsv", make)


def vizier_catalog(catalog, table_name, filename, **kwargs):
    """Download one table of a VizieR catalogue (CDS server, then a mirror), saved in data/<filename>."""
    def make():
        from astroquery.vizier import Vizier
        last_error = None
        for server in VIZIER_SERVERS:
            try:
                tables = Vizier(row_limit=-1, vizier_server=server, **kwargs).get_catalogs(catalog)
                if table_name in tables.keys():
                    print(f"got {table_name} from {server}")
                    return tables[table_name]
            except Exception as err:
                print(f"VizieR server {server} did not work: {err}")
                last_error = err
        raise RuntimeError(f"could not get {table_name} from any VizieR server: {last_error}")
    return cached_table(filename, make)


def vizier_cone(catalog, coord, radius, filename, **kwargs):
    """Cone search in a VizieR catalogue (CDS server, then a mirror), saved in data/<filename>."""
    def make():
        from astroquery.vizier import Vizier
        last_error = None
        for server in VIZIER_SERVERS:
            try:
                tables = Vizier(row_limit=-1, vizier_server=server, **kwargs).query_region(
                    coord, radius=radius, catalog=catalog)
                if len(tables) > 0:
                    print(f"got {catalog} from {server}")
                    return tables[0]
            except Exception as err:
                print(f"VizieR server {server} did not work: {err}")
                last_error = err
        raise RuntimeError(f"could not query {catalog} on any VizieR server: {last_error}")
    return cached_table(filename, make)


def esa_archive_demo(coord, label):
    """A tiny query of the ESA Euclid archive (q1.mer_catalogue); None if the service does not answer."""
    def make():
        from astroquery.esa.euclid import Euclid
        adql = ("SELECT TOP 5 object_id, right_ascension, declination, flux_detection_total "
                "FROM q1.mer_catalogue WHERE 1 = CONTAINS(POINT('ICRS', right_ascension, declination), "
                f"CIRCLE('ICRS', {coord.ra.deg:.6f}, {coord.dec.deg:.6f}, 0.003)) "
                "ORDER BY flux_detection_total DESC")
        return Euclid.launch_job(adql).get_results()
    try:
        return cached_table(f"{label}_esa_archive_q1_mer.ecsv", make)
    except Exception as err:   # optional service
        print("the ESA archive query did not work right now:", err)
        return None


# ---------------------------------------------------------------------------
# Images
# ---------------------------------------------------------------------------

SIA_COLUMNS = ["obs_id", "s_ra", "s_dec", "facility_name", "instrument_name", "energy_bandpassname",
               "dataproduct_subtype", "access_url", "access_estsize", "cloud_access"]


def sia_search(coord, collection, filename, radius=2 * u.arcsec):
    """List the files of an IRSA image collection that cover a position, saved in data/<filename>."""
    from astroquery.ipac.irsa import Irsa

    def make():
        found = retry(Irsa.query_sia, pos=(coord, radius), collection=collection, what="IRSA SIA image search")
        return found[SIA_COLUMNS]
    return cached_table(filename, make)


def find_mer_images(coord, label):
    """Q1 MER mosaic files covering a position (SIA), saved as data/<label>_mer_images.ecsv."""
    return sia_search(coord, MER_COLLECTION, f"{label}_mer_images.ecsv")


def calibrated_frames(coord, collection, label):
    """Single calibrated exposures covering a position, saved as data/<label>_<collection>.ecsv."""
    return sia_search(coord, collection, f"{label}_{collection}.ecsv")


def closest_tile(images, coord):
    """Tiles overlap a little; keep only the rows of the tile whose centre is closest."""
    centres = SkyCoord(images["s_ra"], images["s_dec"], unit="deg")
    best = np.argmin(centres.separation(coord))
    tile_id = str(images["obs_id"][best]).split("_")[0]
    keep = [str(obs_id).startswith(tile_id) for obs_id in images["obs_id"]]
    return images[keep], tile_id


def cutout_url(access_url, coord, size):
    """URL of a server-side cutout of an IRSA image (IRSA 'IBE' cutout service).

    The server cuts the image and sends back only the cutout, not the 1.5 GB file.
    """
    file_path = str(access_url).split("/ibe/", 1)[1]
    return (f"{IRSA_HOST}/ibe/{file_path}"
            f"?center={coord.ra.deg:.6f},{coord.dec.deg:.6f}&size={size.to_value(u.arcsec):.1f}arcsec")


def _download_cutout(url, path):
    def _get():
        resp = requests.get(url, timeout=600)
        resp.raise_for_status()
        return resp.content
    raw = retry(_get, what=f"cutout {path.name}")
    if raw[:2] != b"\x1f\x8b":          # the service normally sends gzip; compress if it did not
        raw = gzip.compress(raw)
    tmp = path.with_name("tmp_" + path.name)
    tmp.write_bytes(raw)
    tmp.rename(path)
    print(f"downloaded {path.name} ({len(raw) / 1e6:.2f} MB)")


def mer_cutout(coord, band, size, label, images, kind="science"):
    """Download (once) a cutout of a Q1 MER mosaic; returns the local file path.

    band   : 'VIS', 'Y', 'J', 'H' (Euclid) or a ground-based band such as 'G', 'R', 'I', 'Z'
    kind   : 'science' (the image), 'noise' (RMS map) or 'flag' (flag map)
    label  : short name used in the file name, e.g. 'ngc6505'
    images : the table from find_mer_images()
    The file is data/<label>_<band>_<kind>_<size>as.fits.gz
    """
    path = data_path(f"{label}_{band}_{kind}_{size.to_value(u.arcsec):.0f}as.fits.gz")
    if path.exists():
        return path
    rows, tile_id = closest_tile(images, coord)
    is_band = np.array(rows["energy_bandpassname"] == band)
    if kind == "flag":
        is_kind = np.array(["-FLAG_" in str(url) for url in rows["access_url"]])
    else:
        is_kind = np.array(rows["dataproduct_subtype"] == kind)
    rows = rows[is_band & is_kind]
    if len(rows) == 0:
        raise ValueError(f"no {kind} image in band {band} at this position (tile {tile_id})")
    _download_cutout(cutout_url(rows["access_url"][0], coord, size), path)
    return path


def segmap_cutout(coord, size, label, images):
    """Download (once) a cutout of the MER segmentation map; data/<label>_segmap_<size>as.fits.gz."""
    path = data_path(f"{label}_segmap_{size.to_value(u.arcsec):.0f}as.fits.gz")
    if path.exists():
        return path
    import s3fs
    _, tile_id = closest_tile(images, coord)
    s3 = s3fs.S3FileSystem(anon=True)
    key = retry(s3.ls, f"{S3_BUCKET}/q1/MER_SEG/{tile_id}", what="S3 listing")[0]   # one file per tile
    url = f"{IRSA_HOST}/ibe/data/euclid/" + key.split(S3_BUCKET + "/")[1]
    _download_cutout(cutout_url(url, coord, size), path)
    return path


def read_image(path):
    """Read the image and header of a (cutout) FITS file."""
    with fits.open(path) as hdul:
        return hdul[0].data.astype(float), hdul[0].header


def native_exposure_cutout(coord, band, size, label, frames):
    """Cut a small piece out of one NISP calibrated exposure, at its native 0.3" pixels.

    The exposure files (~0.8 GB, 16 detectors as separate HDUs) cannot be cut by the
    cutout service, so we open them over the network with fsspec and read only the
    headers and the rows we need. Saved as data/<label>_<band>_native_exposure_<size>as.fits;
    the header records how many bytes were transferred (XFERMB) and from which file.
    """
    import fsspec
    from astropy.nddata import Cutout2D
    from astropy.wcs import WCS

    path = data_path(f"{label}_{band}_native_exposure_{size.to_value(u.arcsec):.0f}as.fits")
    if path.exists():
        return path
    rows = frames[(frames["dataproduct_subtype"] == "science") & (frames["energy_bandpassname"] == band)]
    for row in rows:
        remote = retry(lambda: fsspec.open(str(row["access_url"]), "rb", block_size=2**16).open(),
                       what="opening the exposure file")
        with fits.open(remote) as hdul:
            for hdu in hdul:
                if hdu.header.get("NAXIS", 0) != 2 or not str(hdu.header.get("EXTNAME", "")).endswith(".SCI"):
                    continue
                x, y = WCS(hdu.header).world_to_pixel(coord)
                if 30 < x < hdu.header["NAXIS1"] - 30 and 30 < y < hdu.header["NAXIS2"] - 30:
                    cut = Cutout2D(hdu.section, coord, size, wcs=WCS(hdu.header))
                    header = cut.wcs.to_header()
                    header["BUNIT"] = str(hdu.header.get("BUNIT", ""))
                    header["DETECTOR"] = hdu.name
                    header["SRCFILE"] = str(row["access_url"]).split("/")[-1][:60]
                    header["FILEGB"] = round(remote.size / 1e9, 3)
                    header["XFERMB"] = round(remote.cache.total_requested_bytes / 1e6, 2)
                    tmp = path.with_name("tmp_" + path.name)
                    fits.writeto(tmp, cut.data.astype(np.float32), header, overwrite=True)
                    tmp.rename(path)
                    remote.close()
                    print(f"saved {path.name} (read {header['XFERMB']} MB of a {header['FILEGB']} GB file)")
                    return path
        remote.close()
    raise ValueError(f"no {band} exposure has the position on a detector")


def cloud_cutout(url, coord, size, block_size=2**20):
    """Partial read: open a remote FITS image with fsspec and cut out a region.

    Only the byte ranges that Cutout2D asks for are transferred. Returns the
    cutout and the number of MB that were requested from the server.
    """
    import fsspec
    from astropy.nddata import Cutout2D
    from astropy.wcs import WCS

    remote = fsspec.open(url, "rb", block_size=block_size).open()
    with fits.open(remote) as hdul:
        full_shape = (hdul[0].header["NAXIS2"], hdul[0].header["NAXIS1"])
        cut = Cutout2D(hdul[0].section, position=coord, size=size, wcs=WCS(hdul[0].header))
        requested_mb = remote.cache.total_requested_bytes / 1e6
    file_mb = remote.size / 1e6
    remote.close()
    return cut, {"full_shape": list(full_shape), "file_mb": file_mb,
                 "requested_mb": requested_mb, "cutout_shape": list(cut.data.shape)}


def partial_read_stats(url, coord, size, label):
    """Run cloud_cutout once and keep the numbers in data/<label>_partial_read_stats.json."""
    return cached_json(f"{label}_partial_read_stats.json",
                       lambda: retry(lambda: cloud_cutout(url, coord, size)[1], what="partial read"))


# ---------------------------------------------------------------------------
# S3 bucket listings
# ---------------------------------------------------------------------------

def s3_listing(prefix, filename, recursive=False):
    """List a folder of the public Q1 S3 bucket (names and sizes), saved in data/<filename>."""
    def make():
        import s3fs
        s3 = s3fs.S3FileSystem(anon=True)
        folder = f"{S3_BUCKET}/{prefix}"
        if recursive:
            entries = list(retry(s3.find, folder, detail=True, what="S3 listing").values())
        else:
            entries = retry(s3.ls, folder, detail=True, what="S3 listing")
        names = [entry["name"].split(folder + "/")[-1] for entry in entries]
        sizes = [int(entry.get("size", 0) or 0) for entry in entries]
        types = [entry.get("type", "") for entry in entries]
        return Table({"name": names, "size_bytes": sizes, "type": types})
    return cached_table(filename, make)


# ---------------------------------------------------------------------------
# Sky coverage (MOC = Multi-Order Coverage map)
# ---------------------------------------------------------------------------

def get_q1_moc():
    """The MOC of the Q1 VIS mosaics (published by CDS with its HiPS sky maps), data/euclid_q1_vis_moc.fits."""
    return download(Q1_MOC_URL, data_path("euclid_q1_vis_moc.fits"))


def read_moc(path):
    """Read a MOC FITS file into {order: array of HEALPix NESTED cell numbers}.

    Each MOC cell is stored as one integer, 'NUNIQ' = 4 * 4**order + cell.
    Coarse cells (low order) cover the inside of a field, fine cells its edges.
    """
    with fits.open(path) as hdul:
        nuniq = np.asarray(hdul[1].data.field(0)).astype(np.int64)
    order = (np.log2(nuniq // 4) // 2).astype(int)
    cell = nuniq - 4 * 4 ** order.astype(np.int64)
    return {int(o): cell[order == o] for o in np.unique(order)}


def in_moc(moc, ra, dec):
    """True for each (ra, dec) in degrees that falls inside the MOC."""
    ra = np.atleast_1d(np.asarray(ra, dtype=float))
    dec = np.atleast_1d(np.asarray(dec, dtype=float))
    inside = np.zeros(ra.size, dtype=bool)
    for order, cells in moc.items():
        pix = hp.ang2pix(2 ** order, ra, dec, lonlat=True, nest=True)
        inside |= np.isin(pix, cells)
    return inside


def moc_area(moc):
    """Total area of a MOC in square degrees."""
    return sum(len(cells) * hp.nside2pixarea(2 ** order, degrees=True) for order, cells in moc.items())


def moc_cell_centres(moc, max_order=10):
    """RA, Dec (deg) of points filling the MOC, for plotting the footprint."""
    ras, decs = [], []
    for order, cells in moc.items():
        if order >= max_order:
            ra, dec = hp.pix2ang(2 ** order, cells, nest=True, lonlat=True)
        else:
            # split coarse cells into their children at max_order so the plot looks uniform
            factor = 4 ** (max_order - order)
            children = (cells[:, None] * factor + np.arange(factor)[None, :]).ravel()
            ra, dec = hp.pix2ang(2 ** max_order, children, nest=True, lonlat=True)
        ras.append(ra)
        decs.append(dec)
    return np.concatenate(ras), np.concatenate(decs)


# ---------------------------------------------------------------------------
# Photometry and spectra
# ---------------------------------------------------------------------------

def ujy_to_abmag(flux_ujy):
    """AB magnitude from a flux in micro-Jansky: m = -2.5 log10(F_uJy) + 23.9 (NaN for F <= 0)."""
    flux_ujy = np.ma.filled(np.ma.asarray(flux_ujy, dtype=float), np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(flux_ujy > 0, -2.5 * np.log10(flux_ujy) + 23.9, np.nan)


def spectrum_files(object_ids, label):
    """Which file and HDU hold the 1D spectrum of each object, saved as data/<label>_spectra_files.ecsv."""
    adql = ("SELECT a.objectid, a.tileid, a.path, a.hdu "
            "FROM euclid.objectid_spectrafile_association_q1 AS a, TAP_UPLOAD.ids AS i "
            "WHERE a.objectid = i.object_id")
    return cached_table(f"{label}_spectra_files.ecsv",
                        lambda: irsa_tap_upload(adql, "ids", _id_table(object_ids)))


def first_with_spectrum(candidates, files):
    """First row of `candidates` (a table with object_id) that has a spectrum listed in `files`."""
    has_spectrum = np.isin(np.asarray(candidates["object_id"], np.int64), np.asarray(files["objectid"], np.int64))
    if not has_spectrum.any():
        raise ValueError("none of these objects has a Q1 spectrum")
    return candidates[np.argmax(has_spectrum)]


def pick_psf_stars(stars, target, n=5):
    """Stars for measuring the PSF: 18.5 < VIS < 21, more than 40" from `target`; the n brightest."""
    mag = ujy_to_abmag(stars["flux_detection_total"])
    far = SkyCoord(stars["ra"], stars["dec"], unit="deg").separation(target) > 40 * u.arcsec
    chosen = stars[far & (mag > 18.5) & (mag < 21)]
    chosen["mag_vis"] = ujy_to_abmag(chosen["flux_detection_total"])
    chosen.sort(["mag_vis", "object_id"])
    return chosen[:n]


def top_halpha_emitters(lines, spe, cat, n=2):
    """The n most convincing H-alpha emitters, for plotting spectra.

    Keeps objects with 0.9 < spe_z < 1.8, an emission line (negative equivalent width in this
    catalogue), H < 21.5, and a photo-z that agrees with spe_z (|dz| < 0.05 (1+z)); then
    sorts by the H-alpha signal-to-noise.
    """
    from astropy.table import join
    both = join(lines, spe, keys="object_id")
    both = join(both, cat["object_id", "phz_median", "flux_h_templfit"], keys="object_id")
    h_mag = ujy_to_abmag(both["flux_h_templfit"])
    dz = (np.ma.filled(both["phz_median"], np.nan) - both["spe_z"]) / (1 + both["spe_z"])
    keep = ((both["spe_z"] > 0.9) & (both["spe_z"] < 1.8) & (both["spe_line_ew_gf"] < 0)
            & (h_mag < 21.5) & (np.abs(dz) < 0.05))
    both = both[keep]
    both.sort(["spe_line_snr_gf", "object_id"], reverse=True)
    return both[:n]


def spectrum_url(path, hdu):
    """URL of IRSA's service that returns one Euclid 1D spectrum as a small VOTable."""
    return f"{IRSA_HOST}/api/spectrumdm/convert/{path}?dataset_id={SPECTRUM_DATASET}&hdu={hdu}"


def get_spectrum(object_id, files):
    """Download (once) and read the Q1 combined 1D spectrum of an object; data/spectrum_<object_id>.xml.

    `files` is the table from spectrum_files().
    """
    from astropy.table import QTable
    path = data_path(f"spectrum_{object_id}.xml")
    if not path.exists():
        rows = files[files["objectid"] == object_id]
        if len(rows) == 0:
            raise ValueError(f"object {object_id} has no Q1 spectrum")
        download(spectrum_url(rows["path"][0], rows["hdu"][0]), path)
    with warnings.catch_warnings():          # the file uses units that the VO standard calls "deprecated"
        warnings.simplefilter("ignore", u.UnitsWarning)
        return QTable.read(path, format="votable")


# ---------------------------------------------------------------------------
# SPT products (notebook 03)
# ---------------------------------------------------------------------------

def spt_sz_catalog():
    """SPT-SZ 2500d clusters (Bocquet et al. 2019, VizieR J/ApJ/878/55), data/spt_sz_2500d_bocquet2019.ecsv."""
    return vizier_catalog("J/ApJ/878/55", "J/ApJ/878/55/table5", "spt_sz_2500d_bocquet2019.ecsv",
                          columns=["SPT-CL", "RAJ2000", "DEJ2000", "xi", "l_z", "z", "M500"])


def spt_ecs_catalog():
    """SPTpol Extended Cluster Survey candidates (Bleem et al. 2020, VizieR J/ApJS/247/25), data/spt_ecs_bleem2020.ecsv."""
    return vizier_catalog("J/ApJS/247/25", "J/ApJS/247/25/cand", "spt_ecs_bleem2020.ecsv",
                          columns=["SPT-CL", "RAJ2000", "DEJ2000", "Xi", "z", "M500c"])


def spt_lambda_file(path):
    """Download (once) an SPT file from NASA LAMBDA, e.g. 'spt_3g_euclid/coadd_map_ZEA_150GHz.fits.gz'.

    Saved as data/<file name>.
    """
    return download(SPT_LAMBDA_URL + path, data_path(path.split("/")[-1]))


def top_spt3g_clusters_in_q1(catalog, moc, n=3):
    """The n SPT-3G EDF-S clusters with the highest detection significance (xi) inside the Q1 footprint."""
    inside = in_moc(moc, catalog["ra"], catalog["dec"])
    chosen = catalog[inside & (catalog["redshift"] > 0)]
    chosen.sort("xi", reverse=True)
    return chosen[:n]


def cluster_label(iau_name):
    """Short label for file names, e.g. 'SPT-CL J0411-4819' -> 'spt_j0411'."""
    return "spt_" + iau_name.strip().split()[-1][:5].lower()


# Small subsets shared by the short notebooks and the offline downloader.
def hudf_vis(with_noise=False):
    """Paths to a matched VIS image and segmentation map, optionally RMS and flags."""
    centre = SkyCoord(53.1625, -27.7914, unit="deg")
    size = 60 * u.arcsec
    images = find_mer_images(centre, "hudf")
    paths = {"science": mer_cutout(centre, "VIS", size, "hudf", images),
             "labels": segmap_cutout(centre, size, "hudf", images)}
    if with_noise:
        for kind in ("noise", "flag"):
            paths[kind] = mer_cutout(centre, "VIS", size, "hudf", images, kind=kind)
    return paths


def ngc6505_vis():
    centre = SkyCoord(267.7809, 65.5308, unit="deg")
    images = find_mer_images(centre, "ngc6505")
    return mer_cutout(centre, "VIS", 120 * u.arcsec, "ngc6505", images)


def fornax_cone():
    """The MER + PHZ sample of notebook 02."""
    centre = SkyCoord(53.1625, -27.7914, unit="deg")
    return mer_phz_cone(centre, 8 * u.arcmin, "edff_8arcmin")


def halpha_example():
    """The strongest of notebook 02's two H-alpha examples and its spectrum."""
    cone = fornax_cone()
    h_mag = ujy_to_abmag(cone["flux_h_templfit"])
    spe = spe_for_objects(cone["object_id"][h_mag < 22.5], "edff_8arcmin_h22.5")
    confident = spe[spe["spe_z_prob"] > 0.99]
    lines = halpha_lines_for_objects(confident["object_id"], "edff_8arcmin")
    top = top_halpha_emitters(lines, spe, cone)
    files = spectrum_files(top["object_id"], "edff_halpha_top")
    return top[0], get_spectrum(top[0]["object_id"], files)
