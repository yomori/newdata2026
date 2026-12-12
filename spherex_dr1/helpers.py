"""Small helpers shared by the SPHEREx DR1 notebooks and by download_data.py.

Only "plumbing" lives here: retries, downloads, archive queries, byte-range reads of
remote FITS files, and the list of files each notebook needs. All science steps
(background subtraction, PSF fitting, aperture photometry, unit conversions,
photometric redshifts) are written out in the notebooks themselves.

Every download function caches its result in a file and does nothing if that file
already exists, so the notebooks and `python download_data.py` produce and reuse
exactly the same files.
"""

import io
import json
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fsspec
import numpy as np
import requests
from astropy.io import fits
from astropy.table import Table
from astropy.wcs import WCS

# ---------------------------------------------------------------------------
# Locations and the fixed choices used by the notebooks
# ---------------------------------------------------------------------------

# Folder next to the notebooks where everything downloaded is cached.
DATA_DIR = Path("data")

# Public, anonymous HTTPS endpoint of the SPHEREx S3 bucket (no AWS account needed).
S3_HTTP = "https://nasa-irsa-spherex.s3.amazonaws.com"

# IRSA Simple Image Access (SIA v2) endpoint.
SIA_URL = "https://irsa.ipac.caltech.edu/SIA"

# Calibration files (DR1 versions) in the S3 bucket.
SPECTRAL_CHANNELS_KEY = "dr1/spectral_channels/cal-sch-v2-2026-229/spectral_channels_spx_cal-sch-v2-2026-229.fits"
SPECTRAL_WCS_KEY = "dr1/spectral_wcs/cal-swcs-v5-2026-191/{d}/spectral_wcs_D{d}_spx_cal-swcs-v5-2026-191.fits"
SOLID_ANGLE_KEY = "dr1/solid_angle_pixel_map/cal-sapm-v3-2026-191/{d}/solid_angle_pixel_map_D{d}_spx_cal-sapm-v3-2026-191.fits"
CUBE_KEY = "dr1/hips5_cube/hips_20261026/Norder5/Dir{dir}/Npix{tile}_cube.fits"

# Targets of notebooks 00 and 01.
STAR = {"name": "2MASS J14362575+1818114", "ra": 219.107321, "dec": 18.303177}
GALAXY = {"name": "SDSS J143700.50+175629.7", "ra": 219.25208, "dec": 17.941584,
          "specobjid": 3108777394383644672}
# One detector-3 exposure in which the star falls near the middle of the detector.
EXAMPLE_OBS_ID, EXAMPLE_DETECTOR = "2025W25_2A_0442_2", 3

# All-sky cube tile (HEALPix order 5, NESTED) used in notebooks 00 and 02; it contains both targets.
CUBE_TILE = 2195
# Rows of that tile read in notebook 02 (the 112-row window holding the most selected galaxies).
CUBE_SLAB_Y0, CUBE_SLAB_ROWS = 310, 112

# The four image-like extensions of a Level-2 spectral image that we copy into stamps.
STAMP_EXTENSIONS = ("IMAGE", "FLAGS", "VARIANCE", "ZODI")

# Set by download_data.py --force: re-download files even if they exist.
FORCE = False
_refreshed = set()   # files already re-downloaded in this session (with FORCE)


def _need(path):
    """True if path must be (re)created."""
    path = Path(path)
    if FORCE and path not in _refreshed:
        _refreshed.add(path)
        if path.exists():
            path.unlink()
    return not path.exists()


# ---------------------------------------------------------------------------
# Generic tools
# ---------------------------------------------------------------------------

def retry(func, *args, tries=5, wait=10, what="request", **kwargs):
    """Call func(*args, **kwargs); on any error wait and try again.

    IRSA services and S3 occasionally return 502 errors, time out or give an empty
    answer. Retrying a few times almost always fixes it.
    """
    for attempt in range(1, tries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as err:  # network errors, HTTP 5xx, empty answers, ...
            if attempt == tries:
                raise RuntimeError(
                    f"{what} failed {tries} times; the archive may be down. "
                    f"Try again later. Last error: {err}"
                ) from err
            print(f"  {what}: attempt {attempt} failed ({str(err)[:120]}); retrying in {wait} s")
            time.sleep(wait)


def download_file(url, path, timeout=300):
    """Download url to path unless the file already exists. Returns the Path."""
    path = Path(path)
    if not _need(path):
        return path
    path.parent.mkdir(parents=True, exist_ok=True)

    def _get():
        tmp = path.with_suffix(path.suffix + ".part")
        with requests.get(url, stream=True, timeout=timeout) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(chunk_size=2**20):
                    f.write(chunk)
        tmp.rename(path)  # only now does the file appear under its real name

    retry(_get, what=f"download of {path.name}")
    return path


def cached_table(path, query_function, what="query"):
    """Run query_function() (which returns an astropy Table) once and keep the result in path."""
    path = Path(path)
    if _need(path):
        table = retry(query_function, what=what)
        if table is None or len(table) == 0:
            raise RuntimeError(f"{what} returned no rows")
        path.parent.mkdir(parents=True, exist_ok=True)
        table.write(path, format="ascii.ecsv", overwrite=True)
    return Table.read(path, format="ascii.ecsv")


def sia_query(ra, dec, cache_file, collection="spherex_dr1", radius_deg=1.0 / 3600):
    """List the SPHEREx spectral images that contain (ra, dec) using IRSA SIA v2.

    Returns an astropy Table with one row per image (one detector of one exposure),
    cached in cache_file (ECSV text format).
    """
    # We ask for the default VOTable (XML) answer: the CSV answer is not safe to parse
    # because the 'cloud_access' column contains JSON with unquoted commas.
    params = {"COLLECTION": collection, "POS": f"circle {ra} {dec} {radius_deg}"}

    def _query():
        r = requests.get(SIA_URL, params=params, timeout=300)
        r.raise_for_status()
        table = Table.read(io.BytesIO(r.content), format="votable", use_names_over_ids=True)
        if len(table) == 0:
            # SIA sometimes answers with an empty table when it is overloaded.
            raise RuntimeError("SIA returned no rows")
        return table

    return cached_table(cache_file, _query, what="IRSA SIA query")


def s3_url_from_cloud_access(cloud_access):
    """Turn the 'cloud_access' JSON column of an SIA result into a public HTTPS URL."""
    info = json.loads(cloud_access)["aws"]
    return f"https://{info['bucket_name']}.s3.amazonaws.com/{info['key']}"


def s3_list(prefix, delimiter="/", cache_file=None):
    """List one 'folder' of the public SPHEREx bucket with plain HTTP (no credentials).

    Returns (files, subfolders): files is a list of (key, size_in_bytes), subfolders a
    list of prefixes one level down. With delimiter="" the listing is recursive.
    """
    if cache_file is not None and not _need(cache_file):
        cached = json.loads(Path(cache_file).read_text())
        return [tuple(f) for f in cached["files"]], cached["folders"]
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    files, folders, token = [], [], None
    while True:
        params = {"list-type": "2", "prefix": prefix, "delimiter": delimiter}
        if token:
            params["continuation-token"] = token
        r = retry(requests.get, S3_HTTP, params=params, timeout=120, what="S3 listing")
        r.raise_for_status()
        root = ET.fromstring(r.content)
        for c in root.findall("s3:Contents", ns):
            files.append((c.find("s3:Key", ns).text, int(c.find("s3:Size", ns).text)))
        for p in root.findall("s3:CommonPrefixes", ns):
            folders.append(p.find("s3:Prefix", ns).text)
        if root.find("s3:IsTruncated", ns).text != "true":
            break
        token = root.find("s3:NextContinuationToken", ns).text
    if cache_file is not None:
        Path(cache_file).parent.mkdir(parents=True, exist_ok=True)
        Path(cache_file).write_text(json.dumps({"prefix": prefix, "files": files, "folders": folders}))
    return files, folders


def open_remote_fits(url, block_size=32768):
    """Open a remote FITS file for byte-range reading.

    Nothing is downloaded up front: headers and the pieces of data you ask for
    (e.g. hdul["IMAGE"].section[100:110, 200:210]) are fetched with HTTP range
    requests in blocks of block_size bytes. Returns (hdul, fileobj); the number of
    bytes fetched so far is fileobj.cache.total_requested_bytes.
    """
    fs = fsspec.filesystem("https")
    fileobj = retry(fs.open, url, mode="rb", block_size=block_size,
                    cache_type="readahead", what="opening remote file")
    hdul = fits.open(fileobj, lazy_load_hdus=True)
    return hdul, fileobj


def remote_section(url, extnames, y0, y1, x0, x1, out_path):
    """Read rows y0:y1, columns x0:x1 of 2-D image extensions of a remote FITS file.

    Saves them (with their headers) to out_path. The primary header records where the
    piece came from (SRC_URL, Y0, X0), the size of the remote file (SRCBYTES) and the
    number of bytes transferred to read it (NBYTES).
    """
    out_path = Path(out_path)
    if _need(out_path):
        hdul, fileobj = open_remote_fits(url, block_size=8192)
        with fileobj:
            new = []
            for ext in extnames:          # names ("CWAVE") or numbers (1)
                data = np.array(hdul[ext].section[y0:y1, x0:x1])
                new.append(fits.ImageHDU(data=data, header=hdul[ext].header.copy(), name=hdul[ext].name))
            primary = fits.PrimaryHDU()
            primary.header["SRC_URL"] = url[-68:]
            primary.header["Y0"], primary.header["X0"] = y0, x0
            primary.header["SRCBYTES"] = fileobj.size
            primary.header["NBYTES"] = fileobj.cache.total_requested_bytes
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fits.HDUList([primary] + new).writeto(out_path)
    return out_path


def flag_bits(flags_header):
    """Read the flag definitions from a FLAGS header: {name: bit number}."""
    bits = {}
    for key in flags_header["MSKN*"]:
        bits[flags_header[key].strip()] = int(key[4:])
    return bits


def bitmask(flags_header, names):
    """Integer mask with the bits of the given flag names set (unknown names are skipped)."""
    bits = flag_bits(flags_header)
    mask = 0
    for name in names:
        if name in bits:
            mask |= 1 << bits[name]
    return mask


# ---------------------------------------------------------------------------
# Level-2 spectral images
# ---------------------------------------------------------------------------

def stamp_path(outdir, target, obs_id, detector):
    """File name of the stamp of one image of one target."""
    return Path(outdir) / "stamps" / target / f"{obs_id}_D{detector}.fits"


def l2_stamp_from_s3(url, ra, dec, out_path, half_size=5, min_edge=6):
    """Cut a small stamp around (ra, dec) out of a Level-2 spectral image on S3.

    Reads only the rows we need from the IMAGE, FLAGS, VARIANCE and ZODI extensions
    (byte-range requests) and writes them, with their headers, to out_path. The
    reference pixels (CRPIX) of all WCSs are shifted, so the stamp behaves like an
    IRSA cutout: the main WCS gives RA/Dec, WCS 'A' gives pixel coordinates on the
    full 2040x2040 detector and WCS 'W' gives wavelength and bandwidth. The number of
    bytes transferred is stored as NBYTES in the primary header.

    Returns out_path, or None if the source is closer than min_edge pixels to the
    detector edge. In that case an empty marker file '<name>.edge' is written instead,
    so that the next run (or an offline run) knows without asking the server again.
    """
    out_path = Path(out_path)
    edge_marker = out_path.with_suffix(".edge")
    if not _need(out_path):
        return out_path
    if not _need(edge_marker):
        return None
    hdul, fileobj = open_remote_fits(url)
    with fileobj:
        header = hdul["IMAGE"].header
        x, y = WCS(header).world_to_pixel_values(ra, dec)  # 0-based pixel position
        ix, iy = int(np.round(x)), int(np.round(y))
        nx, ny = header["NAXIS1"], header["NAXIS2"]
        if min(ix, iy, nx - 1 - ix, ny - 1 - iy) < min_edge:
            edge_marker.parent.mkdir(parents=True, exist_ok=True)
            edge_marker.touch()
            return None
        x0, y0 = ix - half_size, iy - half_size
        primary = fits.PrimaryHDU(header=hdul[0].header.copy())
        new = [primary]
        for ext in STAMP_EXTENSIONS:
            h = hdul[ext].header.copy()
            data = hdul[ext].section[y0:iy + half_size + 1, x0:ix + half_size + 1]
            for key in ("CRPIX1", "CRPIX1A", "CRPIX1W"):
                if key in h:
                    h[key] -= x0
            for key in ("CRPIX2", "CRPIX2A", "CRPIX2W"):
                if key in h:
                    h[key] -= y0
            new.append(fits.ImageHDU(data=np.array(data), header=h))
        new.append(fits.BinTableHDU(data=hdul["WCS-WAVE"].data, header=hdul["WCS-WAVE"].header))
        primary.header["NBYTES"] = (fileobj.cache.total_requested_bytes, "bytes transferred to make this stamp")
        primary.header["SRCBYTES"] = (fileobj.size, "size of the full remote file")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fits.HDUList(new).writeto(out_path)
    return out_path


def download_stamps(target, ra, dec, images, outdir, workers=8):
    """Make (or reuse) the stamps of all images in an SIA table, 8 in parallel.

    Returns a list with, for each image, the stamp path (None if too close to the edge).
    """
    def one(row):
        detector = row["energy_bandpassname"][-1]
        out = stamp_path(outdir, target, row["obs_id"], detector)
        url = s3_url_from_cloud_access(row["cloud_access"])
        return retry(l2_stamp_from_s3, url, ra, dec, out, what=f"stamp {out.name}")

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(one, images))


def epsf_file(detector, images, outdir):
    """Copy the EPSF table (PSF models) of one detector from the first image of that detector."""
    path = Path(outdir) / f"epsf_D{detector}.fits"
    if _need(path):
        row = images[[b.endswith(str(detector)) for b in images["energy_bandpassname"]]][0]
        remote, fileobj = open_remote_fits(s3_url_from_cloud_access(row["cloud_access"]), block_size=2**18)
        with fileobj:
            table = fits.BinTableHDU(data=remote["EPSF"].data, header=remote["EPSF"].header)
            primary = fits.PrimaryHDU()
            primary.header["NBYTES"] = fileobj.cache.total_requested_bytes
        path.parent.mkdir(parents=True, exist_ok=True)
        fits.HDUList([primary, table]).writeto(path)
    return path


def spectral_channels_file(outdir):
    """The spectral-channel calibration file (4 MB): channel map + table of the 102 channels."""
    return download_file(f"{S3_HTTP}/{SPECTRAL_CHANNELS_KEY}", Path(outdir) / "spectral_channels.fits")


# ---------------------------------------------------------------------------
# All-sky cube
# ---------------------------------------------------------------------------

def cube_url(tile):
    """URL of an all-sky cube tile (HEALPix order 5, NESTED index tile)."""
    return f"{S3_HTTP}/" + CUBE_KEY.format(dir=(tile // 10000) * 10000, tile=tile)


def cube_header(tile, outdir):
    """Headers and small tables of a cube tile (no pixels): a few kB on disk."""
    path = Path(outdir) / f"cube_{tile}_header.fits"
    if _need(path):
        cube, fileobj = open_remote_fits(cube_url(tile), block_size=2**16)
        with fileobj:
            primary = fits.PrimaryHDU(header=cube[0].header.copy())
            image = fits.ImageHDU(header=cube["IMAGE"].header.copy(), name="IMAGE")
            channels = fits.BinTableHDU(data=cube["SPECTRAL_CHANNELS"].data, header=cube["SPECTRAL_CHANNELS"].header)
            wave = fits.BinTableHDU(data=cube["WCS-WAVE"].data, header=cube["WCS-WAVE"].header)
            primary.header["SRCBYTES"] = fileobj.size
            primary.header["NBYTES"] = fileobj.cache.total_requested_bytes
        path.parent.mkdir(parents=True, exist_ok=True)
        fits.HDUList([primary, image, channels, wave]).writeto(path)
    return path


def cube_cutout(tile, outdir, planes, y0=0, nrows=512, extensions=("IMAGE", "NHITS", "FLAGS")):
    """Read rows y0 .. y0+nrows-1 (all 512 columns) of some planes of a cube tile.

    One byte-range request per plane and extension. The saved file has one 3-D
    extension per requested cube extension (shape: n_planes x nrows x 512); CRPIX2 is
    shifted so the sky WCS is right for the cut-out rows. A table PLANES lists which
    cube planes were read. NBYTES in the primary header = bytes transferred.
    """
    planes = [int(k) for k in planes]
    label = "all" if planes == list(range(102)) else "-".join(str(k) for k in planes)
    path = Path(outdir) / f"cube_{tile}_planes{label}_rows{y0}-{y0 + nrows - 1}.fits"
    if _need(path):
        cube, fileobj = open_remote_fits(cube_url(tile), block_size=2**16)
        with fileobj:
            new = [fits.PrimaryHDU(header=cube[0].header.copy())]
            for ext in extensions:
                data = np.stack([cube[ext].section[k, y0:y0 + nrows, :] for k in planes])
                h = cube[ext].header.copy()
                h["CRPIX2"] = h["CRPIX2"] - y0
                h["CUT_Y0"] = (y0, "first row of the tile in this cut-out")
                new.append(fits.ImageHDU(data=data, header=h, name=ext))
            new.append(fits.BinTableHDU(data=cube["SPECTRAL_CHANNELS"].data, header=cube["SPECTRAL_CHANNELS"].header))
            new.append(fits.BinTableHDU(data=cube["WCS-WAVE"].data, header=cube["WCS-WAVE"].header))
            new.append(fits.BinTableHDU(Table({"PLANE": planes}), name="PLANES"))
            new[0].header["SRCBYTES"] = fileobj.size
            new[0].header["NBYTES"] = fileobj.cache.total_requested_bytes
        path.parent.mkdir(parents=True, exist_ok=True)
        fits.HDUList(new).writeto(path)
    return path


# ---------------------------------------------------------------------------
# Other archives (catalogues, filter curves)
# ---------------------------------------------------------------------------

def query_2mass(ra, dec, path):
    """2MASS Point Source Catalog entry within 2 arcsec (IRSA)."""
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    from astroquery.ipac.irsa import Irsa
    return cached_table(path, lambda: Irsa.query_region(
        SkyCoord(ra, dec, unit="deg"), catalog="fp_psc", spatial="Cone", radius=2 * u.arcsec,
        columns="ra,dec,designation,j_m,j_msigcom,h_m,h_msigcom,k_m,k_msigcom"), what="2MASS query")


def query_allwise(ra, dec, path):
    """AllWISE source catalogue entry within 3 arcsec (IRSA)."""
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    from astroquery.ipac.irsa import Irsa
    return cached_table(path, lambda: Irsa.query_region(
        SkyCoord(ra, dec, unit="deg"), catalog="allwise_p3as_psd", spatial="Cone", radius=3 * u.arcsec,
        columns="ra,dec,designation,w1mpro,w1sigmpro,w2mpro,w2sigmpro"), what="AllWISE query")


SDSS_SQL_URL = "https://skyserver.sdss.org/dr17/SkyServerWS/SearchTools/SqlSearch"


def query_sdss(sql, path):
    """Any SQL query to the SDSS DR17 archive (SkyServer web service, no login), cached.

    We call the SkyServer SQL web service directly with HTTP; it answers in CSV.
    """
    sql = " ".join(sql.split())            # one line

    def _query():
        r = requests.get(SDSS_SQL_URL, params={"cmd": sql, "format": "csv"}, timeout=300)
        r.raise_for_status()
        lines = [line for line in r.text.splitlines() if line and not line.startswith("#")]
        if len(lines) < 2 or "error" in lines[0].lower():
            raise RuntimeError(f"SDSS answered: {r.text[:300]}")
        return Table.read("\n".join(lines), format="ascii.csv")

    return cached_table(path, _query, what="SDSS query")


def galaxy_sdss_sql(specobjid):
    """SDSS redshift and properties of one spectrum (notebook 01)."""
    return f"""SELECT s.ra, s.dec, s.z, s.zerr, s.class, s.subclass, p.petroMag_r, p.petroR50_r, g.h_alpha_eqw
FROM SpecObj AS s JOIN PhotoObj AS p ON s.bestObjID = p.objID
JOIN galSpecLine AS g ON s.specobjid = g.specobjid
WHERE s.specobjid = {specobjid}"""


def tile_box(tile):
    """RA/Dec bounding box (degrees) of a HEALPix order-5 tile."""
    import healpy as hp
    corners = hp.boundaries(32, tile, step=8, nest=True)
    ra, dec = hp.vec2ang(corners.T, lonlat=True)
    return ra.min(), ra.max(), dec.min(), dec.max()


def tile_galaxies_sql(tile):
    """SDSS spectroscopic galaxies (with photometry) in the bounding box of a tile (notebook 02)."""
    ra0, ra1, dec0, dec1 = tile_box(tile)
    return f"""SELECT s.specobjid, s.ra, s.dec, s.z, s.zerr, p.petroMag_r, p.petroR50_r,
 p.modelMag_u, p.modelMag_g, p.modelMag_r, p.modelMag_i, p.modelMag_z,
 p.modelMagErr_u, p.modelMagErr_g, p.modelMagErr_r, p.modelMagErr_i, p.modelMagErr_z,
 p.extinction_u, p.extinction_g, p.extinction_r, p.extinction_i, p.extinction_z
FROM SpecObj AS s JOIN PhotoObj AS p ON s.bestObjID = p.objID
WHERE s.class = 'GALAXY' AND s.zWarning = 0 AND s.z BETWEEN 0.01 AND 0.6 AND p.petroMag_r < 17.7
AND s.ra BETWEEN {ra0} AND {ra1} AND s.dec BETWEEN {dec0} AND {dec1}"""


def tile_sources_sql(tile):
    """All SDSS photometric objects brighter than r = 19.5 in the bounding box of a tile (notebook 02)."""
    ra0, ra1, dec0, dec1 = tile_box(tile)
    return f"""SELECT ra, dec, psfMag_r, petroMag_r, type FROM PhotoObj
WHERE petroMag_r < 19.5 AND mode = 1
AND ra BETWEEN {ra0} AND {ra1} AND dec BETWEEN {dec0} AND {dec1}"""


def svo_filter_curve(filter_id, outdir):
    """Transmission curve of a filter from the SVO Filter Profile Service (wavelength in Angstrom)."""
    from astroquery.svo_fps import SvoFps
    path = Path(outdir) / f"svo_{filter_id.replace('/', '_')}.ecsv"
    return cached_table(path, lambda: SvoFps.get_transmission_data(filter_id), what=f"SVO curve {filter_id}")


def svo_zero_points(facility, outdir):
    """Filter IDs, zero points (Jy) and effective wavelengths (Angstrom) of one facility from SVO."""
    from astroquery.svo_fps import SvoFps
    path = Path(outdir) / f"svo_{facility}.ecsv"
    return cached_table(path, lambda: SvoFps.get_filter_list(facility=facility)["filterID", "ZeroPoint", "WavelengthEff"],
                        what=f"SVO filter list {facility}")


# ---------------------------------------------------------------------------
# What each notebook downloads (used by download_data.py)
# ---------------------------------------------------------------------------

MANIFEST = {
    "00": [
        ("sia_star.ecsv", "list of DR1 images of the example star (IRSA SIA)", 0.3),
        ("cutout_<obs_id>_D3.fits", "one IRSA cutout (0.1 deg) of a detector-3 image", 4.1),
        ("spectral_channels.fits", "spectral-channel calibration file", 4.2),
        ("spectral_wcs_patch_*.fits", "11x11 pixels of the per-pixel wavelength calibration (byte-range read)", 0.1),
        ("s3_list_*.json", "listings of the public S3 bucket", 0.1),
        ("stamps/star/<obs_id>_D3.fits", "11x11-pixel stamp of the full image on S3 (byte-range read)", 0.1),
        ("cube_2195_header.fits", "headers and channel table of cube tile 2195", 0.1),
        ("cube_2195_planes32_rows0-511.fits", "one plane (1.59 um) of cube tile 2195: IMAGE and NHITS", 2.1),
    ],
    "01": [
        ("sia_star.ecsv, sia_galaxy.ecsv", "lists of DR1 images of the star and the galaxy", 0.6),
        ("star_2mass.ecsv, *_allwise.ecsv, galaxy_sdss.ecsv", "catalogue values (2MASS, AllWISE, SDSS)", 0.1),
        ("svo_*.ecsv", "2MASS and WISE filter curves and zero points (SVO)", 0.1),
        ("stamps/star/*.fits, stamps/galaxy/*.fits", "~450 11x11-pixel stamps (~250 MB transferred)", 38),
        ("epsf_D1..6.fits", "PSF tables of the six detectors (~25 MB transferred)", 22),
        ("solid_angle_patch_*.fits", "11x11 pixels of the pixel solid-angle calibration", 0.1),
        ("spectral_channels.fits", "spectral-channel calibration file", 4.2),
    ],
    "02": [
        ("spectral_channels.fits", "spectral-channel calibration file", 4.2),
        ("sdss_tile2195_galaxies.ecsv", "SDSS spectroscopic galaxies in cube tile 2195", 0.4),
        ("sdss_tile2195_sources.ecsv", "SDSS objects (r < 19.5) for the isolation test", 2.5),
        ("cube_2195_header.fits", "headers and channel table of cube tile 2195", 0.1),
        ("cube_2195_planesall_rows310-421.fits", "112 rows x 512 columns x 102 planes of tile 2195: IMAGE and FLAGS (~60 MB transferred)", 45),
    ],
}


def star_images(outdir=DATA_DIR):
    return sia_query(STAR["ra"], STAR["dec"], cache_file=Path(outdir) / "sia_star.ecsv")


def example_cutout(outdir=DATA_DIR):
    """The small detector-3 image of notebook 00 and its archive metadata row."""
    images = star_images(outdir)
    row = images[(images["obs_id"] == EXAMPLE_OBS_ID)
                 & (images["energy_bandpassname"] == f"SPHEREx-D{EXAMPLE_DETECTOR}")][0]
    url = f"{row['access_url']}?center={STAR['ra']},{STAR['dec']}&size=0.1"
    path = Path(outdir) / f"cutout_{EXAMPLE_OBS_ID}_D{EXAMPLE_DETECTOR}.fits"
    return download_file(url, path), row


def coverage_plane(outdir=DATA_DIR):
    """The single channel nearest 1.6 µm from notebook 00."""
    return cube_cutout(CUBE_TILE, outdir, planes=[32], extensions=("IMAGE", "NHITS"))


def cube_strip(outdir=DATA_DIR):
    """The 112-row strip of tile 2195 from notebook 02."""
    return cube_cutout(CUBE_TILE, outdir, planes=range(102), y0=CUBE_SLAB_Y0, nrows=CUBE_SLAB_ROWS,
                       extensions=("IMAGE", "FLAGS"))


def strip_galaxies(outdir=DATA_DIR):
    """Return the cube strip and SDSS spectroscopic targets for the surrounding tile."""
    galaxies = query_sdss(tile_galaxies_sql(CUBE_TILE), Path(outdir) / f"sdss_tile{CUBE_TILE}_galaxies.ecsv")
    return cube_strip(outdir), galaxies


def fetch_notebook_00(outdir):
    """Everything notebook 00 reads."""
    outdir = Path(outdir)
    cutout, row = example_cutout(outdir)
    with fits.open(cutout) as hdul:
        hdr = hdul["IMAGE"].header
        x, y = WCS(hdr).world_to_pixel_values(STAR["ra"], STAR["dec"])
        ix = int(np.round(x + 1 - hdr["CRPIX1A"]))
        iy = int(np.round(y + 1 - hdr["CRPIX2A"]))
    remote_section(f"{S3_HTTP}/" + SPECTRAL_WCS_KEY.format(d=EXAMPLE_DETECTOR), ["CWAVE", "CBAND"],
                   iy - 5, iy + 6, ix - 5, ix + 6,
                   outdir / f"spectral_wcs_patch_D{EXAMPLE_DETECTOR}_{EXAMPLE_OBS_ID}.fits")
    s3_list("", cache_file=outdir / "s3_list_top.json")
    s3_list("dr1/", cache_file=outdir / "s3_list_dr1.json")
    for folder in ["epsf", "spectral_wcs", "solid_angle_pixel_map", "spectral_channels"]:
        s3_list(f"dr1/{folder}/", delimiter="", cache_file=outdir / f"s3_list_dr1_{folder}.json")
    l2_stamp_from_s3(s3_url_from_cloud_access(row["cloud_access"]), STAR["ra"], STAR["dec"],
                     stamp_path(outdir, "star", EXAMPLE_OBS_ID, EXAMPLE_DETECTOR))
    spectral_channels_file(outdir)
    channels = Table.read(cube_header(CUBE_TILE, outdir), hdu="SPECTRAL_CHANNELS")
    k = int(np.argmin(np.abs(channels["WAVELENGTH"] - 1.6)))
    cube_cutout(CUBE_TILE, outdir, planes=[k], extensions=("IMAGE", "NHITS"))


def fetch_notebook_01(outdir):
    """Everything notebook 01 reads."""
    outdir = Path(outdir)
    lists = {}
    for name, target in [("star", STAR), ("galaxy", GALAXY)]:
        lists[name] = sia_query(target["ra"], target["dec"], cache_file=outdir / f"sia_{name}.ecsv")
        query_allwise(target["ra"], target["dec"], outdir / f"{name}_allwise.ecsv")
    query_2mass(STAR["ra"], STAR["dec"], outdir / "star_2mass.ecsv")
    query_sdss(galaxy_sdss_sql(GALAXY["specobjid"]), outdir / "galaxy_sdss.ecsv")
    for facility in ["2MASS", "WISE"]:
        svo_zero_points(facility, outdir)
    for filter_id in ["2MASS/2MASS.J", "2MASS/2MASS.H", "2MASS/2MASS.Ks", "WISE/WISE.W1", "WISE/WISE.W2"]:
        svo_filter_curve(filter_id, outdir)
    for name, target in [("star", STAR), ("galaxy", GALAXY)]:
        print(f"  stamps of the {name} ({len(lists[name])} images) ...", flush=True)
        download_stamps(name, target["ra"], target["dec"], lists[name], outdir)
    for detector in range(1, 7):
        epsf_file(detector, lists["star"], outdir)
    spectral_channels_file(outdir)
    example = stamp_path(outdir, "star", EXAMPLE_OBS_ID, EXAMPLE_DETECTOR)
    with fits.open(example) as hdul:
        hdr = hdul["IMAGE"].header
        x, y = WCS(hdr).world_to_pixel_values(STAR["ra"], STAR["dec"])
        ix = int(np.round(x + 1 - hdr["CRPIX1A"]))
        iy = int(np.round(y + 1 - hdr["CRPIX2A"]))
    remote_section(f"{S3_HTTP}/" + SOLID_ANGLE_KEY.format(d=EXAMPLE_DETECTOR), [1],
                   iy - 5, iy + 6, ix - 5, ix + 6,
                   outdir / f"solid_angle_patch_D{EXAMPLE_DETECTOR}_{EXAMPLE_OBS_ID}.fits")


def fetch_notebook_02(outdir):
    """Everything notebook 02 reads (CIGALE's model database is not included: see ../install_cigale.sh)."""
    outdir = Path(outdir)
    spectral_channels_file(outdir)
    query_sdss(tile_galaxies_sql(CUBE_TILE), outdir / f"sdss_tile{CUBE_TILE}_galaxies.ecsv")
    query_sdss(tile_sources_sql(CUBE_TILE), outdir / f"sdss_tile{CUBE_TILE}_sources.ecsv")
    cube_header(CUBE_TILE, outdir)
    cube_strip(outdir)


MANIFEST.update({
    "03": [("sia_star.ecsv", "image list for the star", 0.3)],
    "04": [("spectral_channels.fits", "DR1 channel calibration", 4.2)],
    "05": [("sia_star.ecsv", "archive search", 0.3),
           ("cutout_2025W25_2A_0442_2_D3.fits", "example detector-3 cutout", 4.1)],
    "07": [("cube_2195_planes32_rows0-511.fits", "IMAGE and NHITS", 2.1)],
    "08": [("cube_2195_planesall_rows310-421.fits", "IMAGE and FLAGS (~60 MB transferred)", 46.8)],
})
MANIFEST["06"] = MANIFEST["05"]
MANIFEST["09"] = MANIFEST["08"] + [("sdss_tile2195_galaxies.ecsv", "SDSS galaxy sample", 0.2)]

FETCHERS = {"00": fetch_notebook_00, "01": fetch_notebook_01, "02": fetch_notebook_02,
            "03": star_images, "04": spectral_channels_file, "05": example_cutout,
            "06": example_cutout, "07": coverage_plane, "08": cube_strip, "09": strip_galaxies}
