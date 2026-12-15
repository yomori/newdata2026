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
# SPT products (notebooks 12 and 13)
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


# Small subsets shared by the notebooks and the offline downloader.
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
    """MER + photo-z catalogue of all objects within 8' of the HUDF (EDF-Fornax), about 20,000 rows."""
    centre = SkyCoord(53.1625, -27.7914, unit="deg")
    return mer_phz_cone(centre, 8 * u.arcmin, "edff_8arcmin")


def halpha_example():
    """The galaxy with the strongest convincing H-alpha line within 8' of the HUDF, and its 1D spectrum."""
    cone = fornax_cone()
    h_mag = ujy_to_abmag(cone["flux_h_templfit"])
    spe = spe_for_objects(cone["object_id"][h_mag < 22.5], "edff_8arcmin_h22.5")
    confident = spe[spe["spe_z_prob"] > 0.99]
    lines = halpha_lines_for_objects(confident["object_id"], "edff_8arcmin")
    top = top_halpha_emitters(lines, spe, cone)
    files = spectrum_files(top["object_id"], "edff_halpha_top")
    return top[0], get_spectrum(top[0]["object_id"], files)


# ---------------------------------------------------------------------------
# One-line data access for the short notebooks (each hides the download plumbing)
# ---------------------------------------------------------------------------

HUDF = SkyCoord(53.1625, -27.7914, unit="deg")       # Hubble Ultra Deep Field, in EDF-Fornax
NGC6505 = SkyCoord(267.7809, 65.5308, unit="deg")    # the Einstein-ring galaxy, in EDF-North


def hudf_cutout(band, kind="science"):
    """Path to a 60" MER cutout around the HUDF (band 'VIS', 'Y', 'J', 'H', 'G', ...)."""
    images = find_mer_images(HUDF, "hudf")
    return mer_cutout(HUDF, band, 60 * u.arcsec, "hudf", images, kind=kind)


def hudf_catalogue():
    """MER + photo-z catalogue of the objects within 1' of the HUDF."""
    return mer_phz_cone(HUDF, 1 * u.arcmin, "hudf_1arcmin")


def ngc6505_cutout(band):
    """Path to a 120" MER cutout around NGC 6505 (band 'VIS', 'Y', 'J' or 'H')."""
    images = find_mer_images(NGC6505, "ngc6505")
    return mer_cutout(NGC6505, band, 120 * u.arcsec, "ngc6505", images)


def psf_stars():
    """Five bright, unsaturated point-like objects near NGC 6505 (18.5 < VIS < 21, > 40" from the galaxy)."""
    stars = mer_phz_cone(NGC6505, 2.5 * u.arcmin, "ngc6505_stars",
                         "AND m.point_like_prob > 0.95 AND m.vis_det = 1")
    return pick_psf_stars(stars, NGC6505)


def star_stamp(star, band):
    """6" x 6" MER cutout (60 x 60 pixels of 0.1") centred on one row of psf_stars()."""
    images = find_mer_images(NGC6505, "ngc6505")
    position = SkyCoord(star["ra"], star["dec"], unit="deg")
    path = mer_cutout(position, band, 6 * u.arcsec, f"star{star['object_id']}", images)
    return read_image(path)[0]


def ozdes_redshifts():
    """OzDES DR2 spectroscopic redshifts within 1 deg of EDF-Fornax (VizieR J/MNRAS/496/19)."""
    return vizier_cone("J/MNRAS/496/19", SkyCoord(53.0, -28.1, unit="deg"), 1 * u.deg,
                       "ozdes_dr2_edff_1deg.ecsv",
                       columns=["ID", "RAJ2000", "DEJ2000", "z", "q_z", "rmag", "Type"])


def ozdes_photoz_pairs():
    """OzDES redshifts with quality 3 or 4, each matched to the closest Euclid object within 1".

    Returns one row per matched object with z_spec (OzDES), phz_median, phz_classification,
    point_like_prob and mag_vis (Euclid).
    """
    from astropy.table import join
    ozdes = ozdes_redshifts()
    reliable = ozdes[((ozdes["q_z"] == 3) | (ozdes["q_z"] == 4)) & (ozdes["z"] > 0.01)]
    match = match_to_mer(reliable["RAJ2000"], reliable["DEJ2000"], "ozdes_q34")
    match["sep"] = SkyCoord(match["ra"], match["dec"], unit="deg").separation(
        SkyCoord(reliable["RAJ2000"][match["idx"]], reliable["DEJ2000"][match["idx"]], unit="deg")).arcsec
    match.sort(["idx", "sep"])
    match = match[np.unique(match["idx"], return_index=True)[1]]      # closest Euclid object only
    match["z_spec"] = reliable["z"][match["idx"]]
    match["mag_vis"] = ujy_to_abmag(match["flux_detection_total"])
    from astropy.utils.metadata import MergeConflictWarning
    with warnings.catch_warnings():          # the two tables describe object_id slightly differently
        warnings.simplefilter("ignore", MergeConflictWarning)
        pairs = join(match["object_id", "z_spec", "mag_vis", "point_like_prob"],
                     phz_for_objects(match["object_id"], "ozdes_q34"), keys="object_id")
    pairs["point_like_prob"] = np.ma.filled(pairs["point_like_prob"], np.nan)
    pairs["phz_median"] = np.ma.filled(pairs["phz_median"], np.nan)
    return pairs


def spt_cluster(rank=0):
    """The SPT-3G EDF-S cluster with the rank-th highest significance inside Q1 (0, 1 or 2 are cached)."""
    from astropy.table import Table
    catalog = Table.read(spt_lambda_file("spt_3g_euclid/spt3g_edfs_cluster_catalog_A25.fits"))
    row = top_spt3g_clusters_in_q1(catalog, read_moc(get_q1_moc()), n=rank + 1)[rank]
    result = {name: float(row[name]) for name in ["ra", "dec", "xi", "redshift", "m500"]}
    result["iau_name"] = str(row["iau_name"]).strip()
    return result


def spt_cutout(centre, size):
    """Square cutout of the SPT-3G EDF-S 150 GHz map (CMB temperature in micro-K, 0.25' pixels)."""
    from astropy.nddata import Cutout2D
    from astropy.wcs import WCS, FITSFixedWarning
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FITSFixedWarning)
        data, header = fits.getdata(spt_lambda_file("spt_3g_euclid/coadd_map_ZEA_150GHz.fits.gz"), header=True)
        return Cutout2D(data, centre, size, wcs=WCS(header)).data


def spt_cluster_images(cluster):
    """3' MER cutouts of an spt_cluster() in VIS, Y and H, converted to micro-Jansky per pixel."""
    label = cluster_label(cluster["iau_name"])
    centre = SkyCoord(cluster["ra"], cluster["dec"], unit="deg")
    images = find_mer_images(centre, label)
    result = {}
    for band in ["VIS", "Y", "H"]:
        data, header = read_image(mer_cutout(centre, band, 180 * u.arcsec, label, images))
        result[band] = data * 10 ** ((23.9 - header["MAGZERO"]) / 2.5)
    return result


def spt_cluster_catalogue(cluster):
    """MER + photo-z catalogue within 8' of an spt_cluster(), VIS-detected objects with VIS < 24."""
    centre = SkyCoord(cluster["ra"], cluster["dec"], unit="deg")
    return mer_phz_cone(centre, 8 * u.arcmin, cluster_label(cluster["iau_name"]),
                        "AND m.vis_det = 1 AND m.flux_detection_total > 0.91")


# ===========================================================================
# Data-product examples (download_data.py --examples): one small example of
# every Q1 product described in DATA.md.
# ===========================================================================

S3_HTTPS_URL = f"https://{S3_BUCKET}.s3.amazonaws.com/"    # the public bucket over plain https
IBE_DATA_URL = IRSA_HOST + "/ibe/data/euclid/"              # the same files on IRSA's web server
Q1_S3_MOC_KEY = "q1/MOC/euclid_q1.moc.fits"                 # MOC file published in the bucket
HATS_PREFIX = "contributed/q1/merged_objects/hats"          # IRSA's merged MER+PHZ+SPE catalogue


def _s3():
    import s3fs
    return s3fs.S3FileSystem(anon=True)


def url_to_key(url):
    """Path inside the bucket (e.g. 'q1/MER/...') of an IRSA file URL ('.../ibe/data/euclid/q1/MER/...')."""
    return str(url).split("/ibe/data/euclid/", 1)[1]


def local_name(name):
    """File name safe on every operating system (some Euclid file names contain ':', which Windows forbids)."""
    return str(name).split("/")[-1].replace(":", "")


def _primary_header(remote):
    """Primary header of an open remote FITS file, reading only its first bytes.

    (fits.getheader would scan every HDU of a multi-extension file, i.e. tens of MB over the network.)
    """
    with fits.open(remote, lazy_load_hdus=True) as hdul:
        return hdul[0].header.copy()


def _transferred(remote):
    """Bytes requested from the server so far by an fsspec/s3fs file object (0 if unknown)."""
    cache = getattr(remote, "cache", None)
    return int(getattr(cache, "total_requested_bytes", 0) or 0)


# --- coverage, tiles and archive metadata -----------------------------------

def get_q1_moc_official():
    """The MOC published in the S3 bucket (q1/MOC/euclid_q1.moc.fits), saved as data/euclid_q1.moc.fits."""
    return download(S3_HTTPS_URL + Q1_S3_MOC_KEY, data_path("euclid_q1.moc.fits"))


def s3_tree(prefixes, filename):
    """Recursive listing (file names and sizes) of several bucket folders, saved in data/<filename>.

    prefixes: folders inside the bucket, e.g. ['q1/MER_SEG/102044185', 'q1/VMPZ/VMPZ_HEALPIX_DEPTH_MAP/102044185'].
    """
    def make():
        s3 = _s3()
        rows = []
        for prefix in prefixes:
            found = retry(s3.find, f"{S3_BUCKET}/{prefix}", detail=True, what="S3 listing")
            for key, entry in found.items():
                rows.append((prefix, key.split(f"{S3_BUCKET}/", 1)[1], int(entry.get("size", 0) or 0)))
        return Table(rows=rows, names=("prefix", "key", "size_bytes"),
                     dtype=(str, str, np.int64))
    return cached_table(filename, make)


def q1_tiles():
    """One row per Q1 MER tile (tile centre and size) from IRSA's ObsCore table, data/euclid_q1_tiles.ecsv."""
    adql = ("SELECT obs_id, s_ra, s_dec, s_fov FROM ivoa.obscore "
            f"WHERE obs_collection = '{MER_COLLECTION}' AND energy_bandpassname = 'VIS' ORDER BY obs_id")
    return cached_tap("euclid_q1_tiles.ecsv", adql)


def irsa_euclid_tables():
    """Live list of the Euclid tables in IRSA's TAP service (Q1 and DR1), data/irsa_tap_euclid_tables.ecsv."""
    adql = ("SELECT schema_name, table_name, description FROM TAP_SCHEMA.tables "
            "WHERE table_name LIKE '%euclid%' ORDER BY table_name")
    return cached_tap("irsa_tap_euclid_tables.ecsv", adql)


def irsa_q1_columns():
    """Name, type, unit and description of every column of every Q1 table at IRSA, data/euclid_q1_tap_columns.ecsv."""
    adql = ("SELECT table_name, column_name, datatype, arraysize, unit, ucd, description FROM TAP_SCHEMA.columns "
            "WHERE table_name LIKE 'euclid_q1%' OR table_name LIKE 'euclid.%q1'")
    return cached_tap("euclid_q1_tap_columns.ecsv", adql)


def irsa_euclid_collections():
    """Euclid image (SIA) and spectrum (SSA) collections at IRSA, data/irsa_euclid_collections.ecsv."""
    def make():
        from astroquery.ipac.irsa import Irsa
        rows = []
        for service in ("SIA", "SSA"):
            found = retry(Irsa.list_collections, servicetype=service, filter="euclid",
                          what=f"IRSA {service} collection list")
            rows += [(service, str(name)) for name in found["collection"]]
        return Table(rows=rows, names=("service", "collection"))
    return cached_table("irsa_euclid_collections.ecsv", make)


def esa_q1_tables():
    """Tables of the schema 'q1' in the ESA Euclid archive, data/esa_archive_q1_tables.ecsv (None if ESA does not answer)."""
    import re

    def make():
        from astroquery.esa.euclid import Euclid
        table = Euclid.launch_job("SELECT table_name, description FROM tap_schema.tables "
                                  "WHERE schema_name = 'q1' ORDER BY table_name").get_results()
        table["description"] = [re.sub(r"<[^>]+>", "", str(text)).strip() for text in table["description"]]
        return table
    try:
        return cached_table("esa_archive_q1_tables.ecsv", lambda: retry(make, tries=2, what="ESA table list"))
    except Exception as err:   # optional service
        print("the ESA archive did not answer right now:", err)
        return None


def esa_query_fits(adql, filename):
    """Run an ADQL query on the ESA Euclid archive once and keep the result as data/<filename> (FITS).

    FITS is used because some ESA columns are arrays (for example the 601-value photo-z PDF),
    which a text table cannot hold. Returns None if the ESA service does not answer.
    """
    path = data_path(filename)
    if path.exists():
        return Table.read(path)

    def make():
        from astroquery.esa.euclid import Euclid
        job = Euclid.launch_job(adql)
        if job is None:                              # astroquery prints the server's error and returns None
            raise RuntimeError("the ESA archive rejected or could not run the query")
        return job.get_results()
    try:
        table = retry(make, tries=2, what="ESA archive query")
    except Exception as err:   # optional service
        print("the ESA archive query did not work right now:", err)
        return None
    table.meta = {}
    for name in table.colnames:                      # array columns arrive as Python objects
        if table[name].dtype == object:
            values = list(table[name])
            lengths = {len(v) if hasattr(v, "__len__") and not isinstance(v, str) else -1 for v in values}
            if len(lengths) == 1 and -1 not in lengths:
                table[name] = np.array([np.asarray(v, dtype=float) for v in values])
            else:
                table[name] = [str(v) for v in values]
    for column in table.itercols():                  # ESA marks unitless columns with the unit 'NA'
        if column.unit is not None and str(column.unit) in ("NA", "na", ""):
            column.unit = None
    tmp = path.with_name("tmp_" + path.name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")              # FITS cannot store some unit strings; values are unaffected
        table.write(tmp, format="fits", overwrite=True)
    tmp.rename(path)
    print(f"saved {filename} ({len(table)} rows)")
    return Table.read(path)


def table_rows(table_name, object_ids, filename, extra_where=""):
    """All columns of an IRSA Q1 table for a list of object IDs, saved in data/<filename>."""
    return rows_for_objects(table_name, ["*"], object_ids, filename, extra_where)


def spe_line_list():
    """The reference list of spectral lines used by the SPE pipeline, data/euclid_q1_spe_line_list.ecsv."""
    # the IRSA table repeats the list once per tile, so ask for the distinct lines only
    return cached_tap("euclid_q1_spe_line_list.ecsv",
                      "SELECT DISTINCT spe_line_id, spe_line_wl, spe_line_name, spe_line_type "
                      "FROM euclid_q1_spectro_model_catalog_spe_lines_catalog ORDER BY spe_line_wl")


# --- reading the structure of big files without downloading them -------------

def remote_structure(key, filename, keep_headers=12, stop=None):
    """List every HDU of a FITS file in the bucket, reading only header bytes.

    key          : path inside the bucket, e.g. 'q1/MER/102044185/VIS/EUC_MER_...fits'
    keep_headers : keep the full header text of the first `keep_headers` HDUs (all others: name, type, shape)
    stop         : read at most this many HDUs (None = all)
    Saved as data/<filename> (JSON) with the file size, the bytes transferred and one entry per HDU.
    """
    def make():
        with _s3().open(f"{S3_BUCKET}/{key}", "rb", block_size=2**16) as remote:
            hdus = []
            with fits.open(remote, lazy_load_hdus=True) as hdul:
                for i, hdu in enumerate(hdul):
                    h = hdu.header
                    naxis = int(h.get("NAXIS", 0) or 0)
                    entry = {"index": i, "name": hdu.name, "type": type(hdu).__name__,
                             "shape": [int(h.get(f"NAXIS{k}")) for k in range(naxis, 0, -1)],
                             "bitpix": int(h.get("BITPIX", 0)), "ncards": len(h)}
                    if i < keep_headers:
                        entry["header"] = h.tostring(sep="\n", padding=False)
                    hdus.append(entry)
                    if stop is not None and len(hdus) >= stop:
                        break
                sent = _transferred(remote)              # count before the file is closed
            result = {"key": key, "file_bytes": int(remote.size), "transferred_bytes": sent,
                      "complete": stop is None or len(hdus) < stop, "hdus": hdus}
        return result
    return cached_json(filename, lambda: retry(make, what=f"reading the headers of {key.split('/')[-1]}"))


def hdu_table(info):
    """A pandas table (one row per HDU) from remote_structure() output or from a local FITS file path."""
    import pandas as pd
    if isinstance(info, (str, Path)):                  # a local file: list its HDUs the same way
        rows = []
        with fits.open(info) as hdul:
            for i, hdu in enumerate(hdul):
                is_table = isinstance(hdu, fits.BinTableHDU)
                shape = (len(hdu.data),) if is_table else (hdu.shape if hdu.header.get("NAXIS", 0) else ())
                rows.append({"index": i, "name": hdu.name, "type": type(hdu).__name__,
                             "shape": " x ".join(str(n) for n in shape) or "-",
                             "dtype": "table" if is_table else (str(hdu.data.dtype) if shape else "-"),
                             "ncards": len(hdu.header)})
        return pd.DataFrame(rows)
    bitpix_dtype = {8: "uint8", 16: "int16", 32: "int32", 64: "int64", -32: "float32", -64: "float64"}
    rows = []
    for hdu in info["hdus"]:
        is_table = hdu["type"] == "BinTableHDU"
        shape = hdu["shape"]
        if is_table and shape:
            shape_text = f"{shape[0]} rows x {shape[1]} bytes"
        else:
            shape_text = " x ".join(str(s) for s in shape) or "-"
        rows.append({"index": hdu["index"], "name": hdu["name"], "type": hdu["type"], "shape": shape_text,
                     "dtype": "table" if is_table else (bitpix_dtype.get(hdu["bitpix"], "?") if shape else "-"),
                     "ncards": hdu["ncards"]})
    return pd.DataFrame(rows)


def header_of(info, index):
    """The astropy Header of HDU number `index` from remote_structure() output."""
    return fits.Header.fromstring(info["hdus"][index]["header"], sep="\n")


def header_table(header, keys=None):
    """Keyword, value and the file's own comment for some (or all) header keywords, as a pandas table."""
    import pandas as pd
    keys = keys or [k for k in header.keys() if k not in ("COMMENT", "HISTORY", "")]
    rows = [{"keyword": k, "value": header.get(k), "comment (from the file)": header.comments[k]}
            for k in keys if k in header]
    return pd.DataFrame(rows)


# --- grouping catalogue columns by meaning ------------------------------------

_BANDS = (["nir_stack", "vis", "y", "j", "h"]
          + [f"{b}_ext_{s}" for s in ("decam", "lsst", "megacam", "jpcam", "panstarrs", "hsc") for b in "ugriz"])
_BAND_FAMILIES = ("flux_", "fluxerr_", "flag_", "avg_trans_wave_", "sersic_fract_", "sersic_sersic_")


def column_pattern(name):
    """Turn a column name into a pattern with <band>, <n> and <wl> placeholders, so families collapse to one line."""
    import re
    name = str(name)
    if re.fullmatch(r"(flux|fluxerr)_\d{4,5}_\d{4,5}", name):
        return re.sub(r"\d{4,5}_\d{4,5}", "<wl1>_<wl2>", name)
    pattern = name
    if pattern.startswith(_BAND_FAMILIES):
        bands = sorted(_BANDS, key=len, reverse=True)
        pattern = re.sub(r"(?<=_)(" + "|".join(bands) + r")(?=_|$)", "<band>", pattern)
        pattern = re.sub(r"<band>_to_<band>", "vis_to_<band>", pattern)
        pattern = re.sub(r"_[1-4]fwhm_", "_<n>fwhm_", pattern)
    pattern = re.sub(r"^(vis|nir)_det$", "<vis|nir>_det", pattern)
    return pattern


def column_groups(columns, table_name):
    """Collapse the columns of one table into families (pattern, count, unit, description, members).

    `columns` is the table from irsa_q1_columns(). Every column appears in exactly one family.
    """
    import pandas as pd
    sub = columns[columns["table_name"] == table_name]
    families = {}
    for row in sub:
        pattern = column_pattern(row["column_name"])
        fam = families.setdefault(pattern, {"pattern": pattern, "n": 0, "unit": set(), "description": "",
                                            "members": []})
        fam["n"] += 1
        unit = str(row["unit"] or "").strip()
        if unit and unit != "--":
            fam["unit"].add(unit)
        text = str(row["description"] or "").strip()
        if text and text != "--" and not fam["description"]:
            fam["description"] = text
        fam["members"].append(str(row["column_name"]))
    out = []
    for fam in families.values():
        if fam["n"] == 1:                                  # a family of one: show the real name
            fam["pattern"] = fam["members"][0]
        fam["unit"] = ", ".join(sorted(fam["unit"]))
        fam["example"] = fam["members"][0]
        out.append(fam)
    return pd.DataFrame(out)[["pattern", "n", "unit", "description", "example", "members"]]


# --- bit flags -------------------------------------------------------------------

# VIS pixel flags (VIS flag document in the Q1 DPDD, VIS_Flags.pdf, 2024-04-10).
VIS_FLAG_BITS = {
    0: ("INVALID", "do not use (any odd flag value means invalid)"), 1: ("HOT", "hot pixel"),
    2: ("COLD", "cold pixel"), 3: ("SAT", "saturated"), 4: ("COSMIC", "cosmic ray"),
    5: ("GHOST", "optical ghost"), 6: ("QUADEDGE", "near a quadrant edge"),
    7: ("BAD_COLUMN", "bad column"), 8: ("BAD_CLUSTER", "next to hot/cold pixels"),
    9: ("CR_REGION", "region with too many cosmic rays"), 12: ("OVRCOL", "next to a saturated pixel in the column"),
    15: ("CHARINJ", "charge-injection line"), 17: ("SATXTALKGHOST", "crosstalk from a saturated pixel"),
    18: ("STARSIGNAL", "light from a Gaia star"), 21: ("ADCMAX", "raw value at the ADC maximum"),
    22: ("NO_DATA", "no data"), 23: ("STITCHBLOCK", "detector stitch-block boundary"),
    24: ("OBJECTS", "an object was detected here"),
}

# NISP pixel flags (Q1 DPDD, NIR calibrated frame card, figure 'NIR Data Quality Bit value').
NIR_DQ_BITS = {
    0: ("INVALID", "do not use"), 1: ("OBMASK", "on-board flag"), 2: ("DISCONNECTED", "disconnected pixel"),
    3: ("ZEROQE", "zero quantum efficiency"), 4: ("BADBASE", "high or low baseline"), 5: ("LOWQE", "low QE"),
    6: ("SUPERQE", "QE > 110%"), 7: ("HOT", "hot pixel"), 8: ("RTN", "random telegraph noise"),
    9: ("SNOWBALL", "energetic charge deposit"), 10: ("SATUR", "saturated"),
    11: ("NLINEAR", "outside the linearity limits"), 12: ("NLMODFAIL", "non-linearity model failed"),
    13: ("PERSIST", "persistence"), 14: ("PERMODFAIL", "persistence model failed"),
    15: ("DARKNODET", "dark current not detected"), 16: ("COSMIC", "cosmic ray"),
    17: ("FLATLH", "flat too low or high"), 18: ("GHOST", "ghost"), 19: ("SCATTER", "scattered light"),
    20: ("MOVING", "moving object"), 21: ("TRANS", "transient"), 22: ("CROSSTALK", "crosstalk"),
    23: ("FLOWER", "'flower' pixel in the master flat"), 24: ("VIGNET", "vignetting"),
}

# MER catalogue: DET_QUALITY_FLAG (MER photometry cookbook). FLAG_<band> uses only bits 0-3.
DET_QUALITY_BITS = {
    0: ("NEIGHBOURS_OR_BAD_PIXELS", "contaminated by close neighbours or has bad pixels"),
    1: ("BLENDED", "blended with another source"), 2: ("SATURATED", "saturated"),
    3: ("BORDER", "close to a border"), 7: ("VIS_BRIGHT_STAR_MASK", "inside the VIS bright-star mask"),
    8: ("NIR_BRIGHT_STAR_MASK", "inside the NIR bright-star mask"),
    9: ("EXTENDED_OBJECT_AREA", "inside an extended-object area"),
    10: ("DEBLENDING_SKIPPED", "skipped by the deblending (too large)"),
}

# PHZ_CLASSIFICATION (PHZ data product card): values are sums of these.
PHZ_CLASS_BITS = {0: ("STAR", "accepted as a star"), 1: ("GALAXY", "accepted as a galaxy"),
                  2: ("QSO", "accepted as a quasar"), 3: ("GLOBULAR_CLUSTER", "accepted as a globular cluster")}

# SPE_ERROR_FLAG (SPE data product card).
SPE_ERROR_BITS = {
    0: ("CONTEXT", "error in the context stage"), 1: ("CLASSIFICATION", "error in the classification stage"),
    2: ("UNREADABLE", "could not read the SIR spectrum"), 3: ("EMPTY", "empty spectrum"),
    4: ("NAN", "NaN values in the spectrum"), 5: ("SIZE_MISMATCH", "arrays of different size after filtering"),
    6: ("SHORT", "spectrum too short"),
}


def bits_present(values, bit_table, per="pixels"):
    """Which bits occur in an array of flag values, with their names and the fraction of entries that have them."""
    import pandas as pd
    values = np.asarray(values).astype(np.int64).ravel()
    rows = []
    for bit in range(63):
        frac = float(np.mean((values >> bit) & 1)) if values.size else 0.0
        if frac == 0:
            continue
        name, meaning = bit_table.get(bit, ("(not documented)", ""))
        rows.append({"bit": bit, "value": 1 << bit, "name": name, "meaning": meaning,
                     f"fraction of {per}": round(frac, 4)})
    return pd.DataFrame(rows)


def bit_names(value, bit_table):
    """Names of the bits set in one integer flag value, e.g. 3 -> ['STAR', 'GALAXY']."""
    value = int(value)
    return [bit_table.get(b, (f"bit{b}", ""))[0] for b in range(63) if (value >> b) & 1]


def decode_line_quality(code):
    """Explain an SPE line-measurement quality code (3 digits: method, quality, grism), from the SPE product card."""
    method = {"1": "direct integration", "2": "Gaussian fit", "3": "H-alpha fit for QSOs", "-": "outside z range"}
    quality = {"0": "not measured", "1": "good", "2": "low S/N (<2)", "3": "EW > 0 (set to 0)",
               "5": "acceptable (<15% pixels missing)", "8": "unreliable or wrong", "9": "outside range"}
    grism = {"1": "blue", "2": "red", "3": "blue+red", "6": "blue (best)", "7": "red (best)", "8": "blue+red (best)"}
    text = str(int(code)) if str(code).lstrip("-").isdigit() and int(code) >= 0 else str(code)
    if len(text) != 3:
        return f"{code}: (not a 3-digit code)"
    return f"{code}: {method.get(text[0], '?')}, {quality.get(text[1], '?')}, {grism.get(text[2], '?')} grism"


# --- MER auxiliary files ------------------------------------------------------

def mer_aux_cutout(coord, band, size, label, images, product="BGMOD"):
    """Cutout of an auxiliary MER file of one band (product='BGMOD': the background model that was subtracted).

    Saved as data/<label>_<band>_<product lowercase>_<size>as.fits.gz.
    """
    path = data_path(f"{label}_{band}_{product.lower()}_{size.to_value(u.arcsec):.0f}as.fits.gz")
    if path.exists():
        return path
    rows, tile_id = closest_tile(images, coord)
    keep = np.array([(str(b) == band) and (f"_{product}-" in str(url))
                     for b, url in zip(rows["energy_bandpassname"], rows["access_url"])])
    if not keep.any():
        raise ValueError(f"no {product} file in band {band} (tile {tile_id})")
    _download_cutout(cutout_url(rows["access_url"][keep][0], coord, size), path)
    return path


def mer_psf_stamps(coord, band, label, images):
    """PSF stamps near `coord` from the MER PSF files of one band, read from the cloud.

    GRID-PSF    : PSF stamps placed on a regular grid, on the mosaic's own pixel grid (Euclid bands only).
    CATALOG-PSF : one PSF stamp per catalogue source, packed into a smaller image.
    Only the stamp tables and a few image rows are transferred (a few MB). Saved as
    data/<label>_<band>_psf_stamps.fits with HDUs <PRODUCT>_STAMP (image) and <PRODUCT>_INFO (table row).
    """
    from astropy.wcs import WCS
    path = data_path(f"{label}_{band}_psf_stamps.fits")
    if path.exists():
        return path
    rows, tile_id = closest_tile(images, coord)
    out = [fits.PrimaryHDU()]
    total = 0
    for product in ("GRID-PSF", "CATALOG-PSF"):
        keep = np.array([(str(b) == band) and (f"_{product}-" in str(url))
                         for b, url in zip(rows["energy_bandpassname"], rows["access_url"])])
        if not keep.any():
            continue
        key = url_to_key(rows["access_url"][keep][0])

        def read(key=key, product=product):
            with _s3().open(f"{S3_BUCKET}/{key}", "rb", block_size=2**18) as remote:
                with fits.open(remote) as hdul:
                    img_header = hdul[1].header
                    info = Table(hdul[2].data)
                    half = int(img_header["STMPSIZE"]) // 2
                    if product == "GRID-PSF":       # x, y: stamp centres in mosaic pixels (FITS 1-based)
                        x0, y0 = WCS(img_header).world_to_pixel(coord)
                        best = int(np.argmin(np.hypot(info["x"] - 1 - x0, info["y"] - 1 - y0)))
                        cx, cy = info["x"][best] - 1, info["y"][best] - 1
                    else:                          # RA, Dec of the source; x_center, y_center in the stamp image
                        sep = SkyCoord(info["RA"], info["Dec"], unit="deg").separation(coord)
                        best = int(np.argmin(sep))
                        cx, cy = info["x_center"][best] - 1, info["y_center"][best] - 1
                    ix, iy = int(round(float(cx))), int(round(float(cy)))
                    stamp = np.array(hdul[1].section[iy - half:iy + half + 1, ix - half:ix + half + 1], dtype=np.float32)
                    sent = _transferred(remote)
            return stamp, info[best:best + 1], img_header, sent
        stamp, row, img_header, sent = retry(read, what=f"reading {product} of band {band}")
        total += sent
        name = product.replace("-", "_")
        hdr = fits.Header()
        for k in ("STMPSIZE", "FWHM", "EXTNAME"):
            if k in img_header:
                hdr[k if k != "EXTNAME" else "SRCEXT"] = (img_header[k], img_header.comments[k])
        hdr["SRCFILE"] = key.split("/")[-1][:68]
        out.append(fits.ImageHDU(stamp, header=hdr, name=f"{name}_STAMP"))
        out.append(fits.BinTableHDU(row, name=f"{name}_INFO"))
    out[0].header["XFERMB"] = (round(total / 1e6, 2), "MB transferred to make this file")
    tmp = path.with_name("tmp_" + path.name)
    fits.HDUList(out).writeto(tmp, overwrite=True)
    tmp.rename(path)
    print(f"saved {path.name} (read {total / 1e6:.1f} MB from the cloud)")
    return path


# --- single exposures (calibrated and raw) and SIR frames -----------------------

def _wcs_free_header(header):
    """Copy of an image header without size and WCS keywords (they are rewritten for a cutout)."""
    import re
    drop = re.compile(r"^(NAXIS\d*|BITPIX|XTENSION|PCOUNT|GCOUNT|EXTEND|SIMPLE|BZERO|BSCALE|WCSAXES|"
                      r"CRPIX\d|CRVAL\d|CDELT\d|CTYPE\d|CUNIT\d|CD\d_\d|PC\d_\d|PV\d_\d+|LONPOLE|LATPOLE|"
                      r"RADESYS|EQUINOX|CHECKSUM|DATASUM)$")
    new = fits.Header()
    for card in header.cards:
        if card.keyword in ("", "COMMENT", "HISTORY") or drop.match(card.keyword):
            continue
        try:
            new.append(card)
        except Exception:
            pass
    return new


def calibrated_frame_piece(coord, size, label, frames, band, bin_factor=8):
    """A small piece of one calibrated single exposure (all its layers), read from the cloud.

    frames : table from calibrated_frames() (VIS quadrant frames or NISP frames)
    band   : 'VIS', or 'Y', 'J', 'H' for NISP
    Only the longest exposures are used. Their files are searched in parallel (each file must be read
    header by header to find the detector that holds `coord`); the first one found is kept. Saved as
    data/<label>_<band>_calframe_<size>as.fits with: PRIMARY (the exposure's primary header),
    <det>.SCI, <det>.RMS and <det>.FLG (VIS) or <det>.DQ (NISP) cutouts with WCS, and
    <det>.SCI_BIN<bin_factor> (the whole detector, binned bin_factor x bin_factor, for an overview).
    """
    import threading
    from concurrent.futures import ThreadPoolExecutor
    from astropy.nddata import Cutout2D
    from astropy.wcs import WCS
    path = data_path(f"{label}_{band}_calframe_{size.to_value(u.arcsec):.0f}as.fits")
    if path.exists():
        return path
    rows = frames[(frames["dataproduct_subtype"] == "science") & (frames["energy_bandpassname"] == band)]
    keys = sorted({url_to_key(url) for url in rows["access_url"]})
    s3 = _s3()
    exptimes = {}                                    # primary headers first: exposure times
    for key in keys:
        with s3.open(f"{S3_BUCKET}/{key}", "rb", block_size=2**16) as remote:
            exptimes[key] = float(_primary_header(remote).get("EXPTIME", 0))
    found = threading.Event()

    def scan(key):
        with s3.open(f"{S3_BUCKET}/{key}", "rb", block_size=2**16) as remote:
            with fits.open(remote, lazy_load_hdus=True) as hdul:
                primary = hdul[0].header
                for hdu in hdul:
                    if found.is_set():                   # another file already had it
                        return None
                    if not hdu.name.endswith(".SCI") or int(hdu.header.get("NAXIS", 0)) != 2:
                        continue
                    wcs = WCS(hdu.header)
                    x, y = wcs.world_to_pixel(coord)
                    ny, nx = hdu.header["NAXIS2"], hdu.header["NAXIS1"]
                    if not (40 < x < nx - 40 and 40 < y < ny - 40):
                        continue
                    found.set()
                    det = hdu.name[:-4]
                    out = [fits.PrimaryHDU(header=_wcs_free_header(primary))]
                    flag_name = f"{det}.DQ" if det.startswith("DET") else f"{det}.FLG"   # NISP: DQ, VIS: FLG
                    for name in (f"{det}.SCI", f"{det}.RMS", flag_name):
                        layer = hdul[name]
                        cut = Cutout2D(layer.section, coord, size, wcs=wcs)
                        data = cut.data.astype(np.int64 if name == flag_name else np.float32)
                        hdr = _wcs_free_header(layer.header)
                        hdr.update(cut.wcs.to_header(relax=True))
                        out.append(fits.ImageHDU(data, header=hdr, name=name))
                    full = np.asarray(hdul[f"{det}.SCI"].data, dtype=np.float32)
                    by, bx = (ny // bin_factor) * bin_factor, (nx // bin_factor) * bin_factor
                    binned = np.nanmean(full[:by, :bx].reshape(by // bin_factor, bin_factor,
                                                               bx // bin_factor, bin_factor), axis=(1, 3))
                    bhdr = fits.Header()
                    bhdr["BINFACT"] = (bin_factor, "pixels per side averaged into one")
                    bhdr["CUTX"] = (float(x), "0-based x of the target in the full detector")
                    bhdr["CUTY"] = (float(y), "0-based y of the target in the full detector")
                    out.append(fits.ImageHDU(binned.astype(np.float32), header=bhdr,
                                             name=f"{det}.SCI_BIN{bin_factor}"))
                    out[0].header["SRCFILE"] = (key.split("/")[-1][:68], "source exposure file")
                    out[0].header["DETECTOR"] = (det, "detector or quadrant that holds the target")
                    out[0].header["FILEGB"] = (round(remote.size / 1e9, 3), "size of the full file (GB)")
                    out[0].header["XFERMB"] = (round(_transferred(remote) / 1e6, 2), "MB transferred from this file")
                    return fits.HDUList(out)
        return None

    longest = [k for k in keys if exptimes[k] == max(exptimes.values())]
    with ThreadPoolExecutor(max_workers=len(longest)) as pool:
        results = list(pool.map(lambda k: retry(scan, k, what=f"reading {k.split('/')[-1]}"), longest))
    result = next((r for r in results if r is not None), None)
    if result is None:
        raise ValueError(f"no {band} exposure of the longest exposure time has this position on a detector")
    tmp = path.with_name("tmp_" + path.name)
    result.writeto(tmp, overwrite=True)
    tmp.rename(path)
    print(f"saved {path.name} (read {result[0].header['XFERMB']} MB of a {result[0].header['FILEGB']} GB file)")
    return path


def raw_frame_piece(calframe_path, label, bin_factor=8, piece=256):
    """The raw (Level-1) data of the same exposure and detector as a calibrated_frame_piece() file.

    The raw file is found by matching the observation, pointing and exposure numbers in the primary
    headers. Saved as data/<label>_<band>_raw_piece.fits with PRIMARY (the raw primary header),
    <det>_BIN<bin_factor> (whole raw detector, binned) and <det>_CORNER (a piece x piece corner at full
    resolution, the corner at array index [0, 0]).
    """
    path = data_path(f"{label}_raw_piece.fits")
    if path.exists():
        return path
    with fits.open(calframe_path) as cal:
        ph = cal[0].header
        det = ph["DETECTOR"]
    obs_id, ptgid, expnum = int(ph["OBS_ID"]), int(ph["PTGID"]), int(ph["EXPNUM"])
    instrument = "VIS" if str(ph.get("INSTRUME", "")).strip().upper().startswith("VIS") else "NISP"
    s3 = _s3()
    candidates = sorted(k.split(f"{S3_BUCKET}/", 1)[1]
                        for k in retry(s3.ls, f"{S3_BUCKET}/q1/RAW/{obs_id}", what="S3 listing")
                        if f"EUC_LE1_{instrument}-" in k)
    raw_ext = det if instrument == "VIS" else f"{det}.SCI"
    for key in candidates:
        with s3.open(f"{S3_BUCKET}/{key}", "rb", block_size=2**16) as remote:
            rh = _primary_header(remote)
            if int(rh.get("PTGID", -1)) != ptgid or int(rh.get("EXPNUM", -1)) != expnum:
                continue

        def read(key=key):
            with s3.open(f"{S3_BUCKET}/{key}", "rb", block_size=2**16) as remote:
                with fits.open(remote, lazy_load_hdus=True) as hdul:
                    primary = hdul[0].header
                    layer = hdul[raw_ext]
                    full = np.asarray(layer.data, dtype=np.float32)
                    lhdr = _wcs_free_header(layer.header)
                    sent, size = _transferred(remote), remote.size
            ny, nx = full.shape
            by, bx = (ny // bin_factor) * bin_factor, (nx // bin_factor) * bin_factor
            binned = full[:by, :bx].reshape(by // bin_factor, bin_factor, bx // bin_factor, bin_factor).mean(axis=(1, 3))
            out = [fits.PrimaryHDU(header=_wcs_free_header(primary))]
            bh = lhdr.copy()
            bh["BINFACT"] = (bin_factor, "pixels per side averaged into one")
            bh["FULLNX"], bh["FULLNY"] = (nx, "width of the full raw array"), (ny, "height of the full raw array")
            out.append(fits.ImageHDU(binned.astype(np.float32), header=bh, name=f"{raw_ext}_BIN{bin_factor}"))
            out.append(fits.ImageHDU(full[:piece, :piece].astype(np.float32), header=lhdr, name=f"{raw_ext}_CORNER"))
            out[0].header["SRCFILE"] = (key.split("/")[-1][:68], "raw file")
            out[0].header["FILEGB"] = (round(size / 1e9, 3), "size of the full file (GB)")
            out[0].header["XFERMB"] = (round(sent / 1e6, 2), "MB transferred")
            return fits.HDUList(out)
        result = retry(read, what=f"reading {key.split('/')[-1]}")
        tmp = path.with_name("tmp_" + path.name)
        result.writeto(tmp, overwrite=True)
        tmp.rename(path)
        print(f"saved {path.name} (read {result[0].header['XFERMB']} MB of a {result[0].header['FILEGB']} GB file)")
        return path
    raise ValueError(f"no raw file matches observation {obs_id}, pointing {ptgid}, exposure {expnum}")


def sir_frame_piece(coord, label, obs_id, size_pix=400):
    """A piece of one SIR science frame (a background-subtracted, dispersed NISP grism image).

    Uses the first red-grism frame in SIR/<obs_id>/ and the detector whose WCS contains `coord`.
    Saved as data/<label>_sir_frame_piece.fits with PRIMARY, <det>.SCI, <det>.VAR and <det>.DQ
    pieces of size_pix x size_pix pixels (the DQ header keeps the file's own MSK_FLAG_* bit definitions).
    """
    from astropy.wcs import WCS
    path = data_path(f"{label}_sir_frame_piece.fits")
    if path.exists():
        return path
    s3 = _s3()
    keys = sorted(k.split(f"{S3_BUCKET}/", 1)[1]
                  for k in retry(s3.ls, f"{S3_BUCKET}/q1/SIR/{obs_id}", what="S3 listing") if "_RGS" in k)
    key = keys[0]

    def read():
        with s3.open(f"{S3_BUCKET}/{key}", "rb", block_size=2**16) as remote:
            with fits.open(remote, lazy_load_hdus=True) as hdul:
                primary = hdul[0].header
                for hdu in hdul:
                    if not hdu.name.endswith(".SCI"):
                        continue
                    x, y = WCS(hdu.header).world_to_pixel(coord)
                    n = hdu.header["NAXIS1"]
                    if 0 <= x < n and 0 <= y < hdu.header["NAXIS2"]:
                        break
                else:
                    hdu = hdul["DET11.SCI"]
                    x = y = hdu.header["NAXIS1"] / 2
                det = hdu.name[:-4]
                half = size_pix // 2
                x0 = int(np.clip(round(float(x)) - half, 0, hdu.header["NAXIS1"] - size_pix))
                y0 = int(np.clip(round(float(y)) - half, 0, hdu.header["NAXIS2"] - size_pix))
                out = [fits.PrimaryHDU(header=_wcs_free_header(primary))]
                for name in (f"{det}.SCI", f"{det}.VAR", f"{det}.DQ"):
                    layer = hdul[name]
                    data = np.asarray(layer.section[y0:y0 + size_pix, x0:x0 + size_pix])
                    data = data.astype(np.int64 if name.endswith(".DQ") else np.float32)
                    hdr = _wcs_free_header(layer.header)
                    hdr["X0"], hdr["Y0"] = (x0, "0-based x of this piece in the detector"), (y0, "0-based y")
                    out.append(fits.ImageHDU(data, header=hdr, name=name))
                out[0].header["SRCFILE"] = (local_name(key)[:68], "SIR science frame")
                out[0].header["DETECTOR"] = (det, "detector of this piece")
                out[0].header["FILEGB"] = (round(remote.size / 1e9, 3), "size of the full file (GB)")
                out[0].header["XFERMB"] = (round(_transferred(remote) / 1e6, 2), "MB transferred")
                return fits.HDUList(out)
    result = retry(read, what=f"reading {key.split('/')[-1]}")
    tmp = path.with_name("tmp_" + path.name)
    result.writeto(tmp, overwrite=True)
    tmp.rename(path)
    print(f"saved {path.name} (read {result[0].header['XFERMB']} MB of a {result[0].header['FILEGB']} GB file)")
    return path


def remote_table_extension(key, ext, filename):
    """Copy one table extension (plus the primary header) of a FITS file in the bucket to data/<filename>.

    Used for the per-exposure VIS/NISP catalogues, whose files hold one table per detector.
    """
    path = data_path(filename)
    if path.exists():
        return path

    def read():
        with _s3().open(f"{S3_BUCKET}/{key}", "rb", block_size=2**18) as remote:
            with fits.open(remote, lazy_load_hdus=True) as hdul:
                primary = fits.PrimaryHDU(header=_wcs_free_header(hdul[0].header))
                table = fits.BinTableHDU(data=hdul[ext].data.copy(), header=hdul[ext].header.copy())
                primary.header["SRCFILE"] = (key.split("/")[-1][:68], "source catalogue file")
                primary.header["SRCEXT"] = (ext, "extension copied")
                primary.header["XFERMB"] = (round(_transferred(remote) / 1e6, 2), "MB transferred")
        return fits.HDUList([primary, table])
    result = retry(read, what=f"reading {key.split('/')[-1]}")
    tmp = path.with_name("tmp_" + path.name)
    result.writeto(tmp, overwrite=True)
    tmp.rename(path)
    print(f"saved {path.name}")
    return path


def bucket_file(key, max_mb=20):
    """Download (once) a whole small file from the bucket into data/ (name made OS-safe); refuses files > max_mb."""
    path = data_path(local_name(key))
    if path.exists():
        return path
    size = retry(_s3().size, f"{S3_BUCKET}/{key}", what="S3 size")
    if size > max_mb * 1e6:
        raise ValueError(f"{key} is {size / 1e6:.0f} MB; use a partial read instead")
    from urllib.parse import quote
    return download(S3_HTTPS_URL + quote(key), path)


def smallest_file(prefix, contains=""):
    """Bucket key of the smallest file in a folder whose name contains `contains`."""
    entries = retry(_s3().ls, f"{S3_BUCKET}/{prefix}", detail=True, what="S3 listing")
    entries = [e for e in entries if e.get("type") == "file" and contains in e["name"]]
    best = min(entries, key=lambda e: (e["size"], e["name"]))
    return best["name"].split(f"{S3_BUCKET}/", 1)[1]


# --- VMPZ visibility masks and the HATS catalogue --------------------------------

def vmpz_index(tile):
    """One row per VMPZ HEALPix mask file of a tile: type, filter and INFO keyword (from the headers).

    Reads only the primary headers (~64 small requests). Saved as data/vmpz_<tile>_index.ecsv.
    """
    def make():
        s3 = _s3()
        rows = []
        for folder in ("VMPZ_HEALPIX_BIT_MASK", "VMPZ_HEALPIX_COVERAGE_MASK", "VMPZ_HEALPIX_DEPTH_MAP",
                       "VMPZ_HEALPIX_FOOTPRINT_MASK", "VMPZ_HEALPIX_INFO_MAP"):
            entries = retry(s3.ls, f"{S3_BUCKET}/q1/VMPZ/{folder}/{tile}", detail=True, what="S3 listing")
            for entry in entries:
                key = entry["name"].split(f"{S3_BUCKET}/", 1)[1]
                with s3.open(f"{S3_BUCKET}/{key}", "rb", block_size=2**15) as remote:
                    h = _primary_header(remote)
                rows.append((folder.replace("VMPZ_HEALPIX_", ""), str(h.get("INSTRUME", "")).strip(),
                             str(h.get("FILTER", "")).strip(), str(h.get("INFO", "")).strip(),
                             int(entry["size"]), key))
        return Table(rows=rows, names=("product", "instrument", "filter", "info", "size_bytes", "key"))
    return cached_table(f"vmpz_{tile}_index.ecsv", make)


def read_healpix_partial(path):
    """PIXEL, WEIGHT columns and the HEALPix header (NSIDE, ORDERING, ...) of a VMPZ partial-map file."""
    with fits.open(path) as hdul:
        hdu = hdul[1]
        return np.asarray(hdu.data["PIXEL"]), np.asarray(hdu.data["WEIGHT"]), hdu.header, hdul[0].header


def hats_metadata():
    """Small metadata files of IRSA's merged-objects HATS catalogue (Q1), saved in data/.

    Returns a dict with paths to: properties (text), partition_info (csv), skymap (HEALPix counts, FITS)
    and columns (data/euclid_q1_hats_columns.ecsv, the Parquet schema: column name and type).
    """
    base = f"{HATS_PREFIX}/euclid_q1_merged_objects-hats"
    paths = {
        "properties": download(S3_HTTPS_URL + base + "/hats.properties", data_path("euclid_q1_hats.properties")),
        "partition_info": download(S3_HTTPS_URL + base + "/partition_info.csv",
                                   data_path("euclid_q1_hats_partition_info.csv")),
        "skymap": download(S3_HTTPS_URL + base + "/skymap.fits", data_path("euclid_q1_hats_skymap.fits")),
    }

    def make():
        import pyarrow.parquet as pq
        schema = retry(lambda: pq.read_schema(f"{S3_BUCKET}/{base}/dataset/_common_metadata", filesystem=_s3()),
                       what="reading the HATS schema")
        return Table({"column": [f.name for f in schema], "type": [str(f.type) for f in schema]})
    cached_table("euclid_q1_hats_columns.ecsv", make)
    paths["columns"] = data_path("euclid_q1_hats_columns.ecsv")
    return paths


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
