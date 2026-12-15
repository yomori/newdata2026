"""Helpers shared by the SPHEREx DR1 notebooks and by download_data.py.

They hide the "plumbing": retries, downloads, archive queries, byte-range reads of
remote FITS files, the list of files each notebook needs, and the longer measurement
recipes that later notebooks reuse (forced PSF photometry of every image of a source,
aperture photometry on the all-sky cube, running CIGALE). The step that a notebook is
about is always written out in that notebook.

Every download function caches its result in a file and does nothing if that file
already exists, so the notebooks and `python download_data.py` produce and reuse
exactly the same files.
"""

import io
import json
import time
import warnings
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fsspec
import numpy as np
import requests
from astropy import log as astropy_log
from astropy.io import fits
from astropy.io.fits.verify import VerifyWarning
from astropy.table import Table
from astropy.wcs import WCS, FITSFixedWarning

# The DR1 headers make astropy print long INFO messages and warnings (extra WCSs, SIP keywords,
# non-standard cards) that do not matter for these notebooks. Importing helpers silences them.
astropy_log.setLevel("WARNING")
warnings.filterwarnings("ignore", category=VerifyWarning)
warnings.filterwarnings("ignore", category=FITSFixedWarning)
# Medians of channels without any data (two cube planes are empty in DR1) are NaN, as intended.
warnings.filterwarnings("ignore", message="All-NaN slice encountered")
warnings.filterwarnings("ignore", message="Mean of empty slice")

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

# The example star (notebooks 00, 01, 03, 06-08) and galaxy (notebook 09).
STAR = {"name": "2MASS J14362575+1818114", "ra": 219.107321, "dec": 18.303177}
GALAXY = {"name": "SDSS J143700.50+175629.7", "ra": 219.25208, "dec": 17.941584,
          "specobjid": 3108777394383644672}
# One detector-3 exposure in which the star falls near the middle of the detector.
EXAMPLE_OBS_ID, EXAMPLE_DETECTOR = "2025W25_2A_0442_2", 3

# All-sky cube tile (HEALPix order 5, NESTED) used by the cube notebooks; it contains both targets.
CUBE_TILE = 2195
# Rows of that tile in the cube strip of notebooks 05 and 10-12 (the 112-row window holding the most
# photo-z galaxies of notebook 12).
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
    """SDSS redshift and properties of one spectrum (notebook 09)."""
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
    """SDSS spectroscopic galaxies (with photometry) in the bounding box of a tile (notebooks 10, 12)."""
    ra0, ra1, dec0, dec1 = tile_box(tile)
    return f"""SELECT s.specobjid, s.ra, s.dec, s.z, s.zerr, p.petroMag_r, p.petroR50_r,
 p.modelMag_u, p.modelMag_g, p.modelMag_r, p.modelMag_i, p.modelMag_z,
 p.modelMagErr_u, p.modelMagErr_g, p.modelMagErr_r, p.modelMagErr_i, p.modelMagErr_z,
 p.extinction_u, p.extinction_g, p.extinction_r, p.extinction_i, p.extinction_z
FROM SpecObj AS s JOIN PhotoObj AS p ON s.bestObjID = p.objID
WHERE s.class = 'GALAXY' AND s.zWarning = 0 AND s.z BETWEEN 0.01 AND 0.6 AND p.petroMag_r < 17.7
AND s.ra BETWEEN {ra0} AND {ra1} AND s.dec BETWEEN {dec0} AND {dec1}"""


def tile_sources_sql(tile):
    """All SDSS photometric objects brighter than r = 19.5 in the bounding box of a tile (notebook 12)."""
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
# The other DR1 products and services (download_data.py --examples: one example of every product)
# ---------------------------------------------------------------------------

# IRSA Table Access Protocol (TAP) endpoint (synchronous queries) and DataLink service.
TAP_URL = "https://irsa.ipac.caltech.edu/TAP/sync"
DATALINK_URL = "https://irsa.ipac.caltech.edu/datalink/links/spherex"

# The HiPS visualization tree of the all-sky cube (PNG tiles) in the S3 bucket. In the bucket every
# tile has its own folder ("sharded" layout, see LAYOUT.md in that folder).
HIPS_PREFIX = "dr1/spherex_allsky_cube"

# Centre of the northern deep field = north ecliptic pole (ICRS). --examples counts images there.
NEP = {"name": "north ecliptic pole", "ra": 270.0, "dec": 66.5607}

# Level-2 pixel flags: Table 16 of the Explanatory Supplement (v2.1). The FLAGS header of a file lists
# only some of them (for example SNOWBALL only appears when the image contains snowballs, and
# SATELLITE_HALO was not listed in any of the ~450 images we checked), so we keep the full table here.
L2_FLAG_TABLE = [
    (0, "TRANSIENT", "transient (e.g. cosmic ray) detected during the onboard sample-up-the-ramp fit"),
    (1, "OVERFLOW", "overflow threshold (about half of full well) reached during the exposure"),
    (2, "SUR_ERROR", "onboard processing error; with TRANSIENT or OVERFLOW it means an early event"),
    (6, "NONFUNC", "permanently unusable (dead) pixel"),
    (7, "DICHROIC", "low throughput next to the dichroic beam splitter (detectors 3 and 4 only)"),
    (9, "MISSING_DATA", "onboard data lost before reaching the ground"),
    (10, "HOT", "hot (noisy) pixel in this exposure"),
    (11, "COLD", "anomalously low signal in this exposure"),
    (12, "FULLSAMPLE", "full readout history kept for this pixel (informational only)"),
    (14, "PHANMISS", "phantom-pixel (electronics drift) correction could not be applied"),
    (15, "NONLINEAR", "no reliable nonlinearity correction"),
    (17, "PERSIST", "charge left over from earlier bright sources (persistence) above threshold"),
    (19, "OUTLIER", "statistical outlier found by the pipeline's outlier module"),
    (20, "CROSSTALK", "affected by electrical crosstalk from a bright source"),
    (21, "SOURCE", "pixel expected to contain light of a catalogued source (not a problem flag)"),
    (22, "GHOST", "optical ghost of a bright source in the same exposure"),
    (23, "GHOST_FPA", "ghost of a source on another detector (unused in DR1)"),
    (24, "GHOST_EXT", "ghost of a bright source outside the field of view"),
    (25, "STREAK", "streak, e.g. from an Earth-orbiting satellite"),
    (26, "BLOOM", "charge spilling over from a saturated bright star (blooming)"),
    (27, "SNOWBALL", "snowball: very large charge deposit from an energetic cosmic ray"),
    (28, "HALO", "halo around a transient; use with caution"),
    (29, "SATELLITE_HALO", "halo around a bright satellite streak; not recommended for science"),
]

# Flags the pipeline masks when it measures photometry (Explanatory Supplement, Section 3.3).
PHOTOMETRY_MASK_FLAGS = ["SUR_ERROR", "NONFUNC", "MISSING_DATA", "HOT", "COLD", "NONLINEAR", "PERSIST",
                         "BLOOM", "SNOWBALL", "HALO", "SATELLITE_HALO"]
# Input pixels with these flags were rejected when the all-sky cube was built (Section 2.5).
CUBE_REJECT_FLAGS = ["TRANSIENT", "SUR_ERROR", "NONFUNC", "DICHROIC", "MISSING_DATA", "HOT", "COLD", "PHANMISS",
                     "NONLINEAR", "PERSIST", "CROSSTALK", "STREAK", "BLOOM", "SNOWBALL", "HALO", "SATELLITE_HALO"]

# DR1 calibration files in the S3 bucket ({d} = detector 1-6). Versions as listed in the bucket on
# 2026-12-14. Products with only some detectors: he_template (1, 2), aurora_template (1),
# shuttle_glow_template (5), xtalk_class1 (1-3); epsf has a second version (v2) for detector 3 only.
CAL_KEYS = {
    "abs_gain_matrix": "dr1/abs_gain_matrix/cal-agm-v8-2026-191/{d}/abs_gain_matrix_D{d}_spx_cal-agm-v8-2026-191.fits",
    "dark": "dr1/dark/cal-drk-v6-2026-191/{d}/dark_D{d}_spx_cal-drk-v6-2026-191.fits",
    "dichroic": "dr1/dichroic/base-2026-191/{d}/dichroic_D{d}_spx_base-2026-191.fits",
    "nonfunc_v2": "dr1/nonfunc_v2/base-2026-191/{d}/nonfunc_v2_D{d}_spx_base-2026-191.fits",
    "nonlinear_pars": "dr1/nonlinear_pars/base-2026-191/{d}/nonlinear_pars_D{d}_spx_base-2026-191.fits",
    "readnoise_pars": "dr1/readnoise_pars/base-2026-191/{d}/readnoise_pars_D{d}_spx_base-2026-191.fits",
    "solid_angle_pixel_map": SOLID_ANGLE_KEY,
    "spectral_wcs": SPECTRAL_WCS_KEY,
    "l3_flux_corrections": "dr1/l3_flux_corrections/cal-flxc-v1-2026-191/{d}/l3_flux_corrections_D{d}_spx_cal-flxc-v1-2026-191.fits",
    "he_template": "dr1/he_template/base-2026-191/{d}/he_template_D{d}_spx_base-2026-191.fits",
    "aurora_template": "dr1/aurora_template/base-2026-191/{d}/aurora_template_D{d}_spx_base-2026-191.fits",
    "shuttle_glow_template": "dr1/shuttle_glow_template/base-2026-191/{d}/shuttle_glow_template_D{d}_spx_base-2026-191.fits",
    "sip": "dr1/sip/cal-sip-v1-2026-191/{d}/sip_D{d}_spx_cal-sip-v1-2026-191.fits",
    "epsf": "dr1/epsf/cal-epsf-v1-2026-191/{d}/epsf_D{d}_spx_cal-epsf-v1-2026-191.fits",
    "epsf_v2": "dr1/epsf/cal-epsf-v2-2026-191/{d}/epsf_D{d}_spx_cal-epsf-v2-2026-191.fits",
    "xtalk_class1": "dr1/xtalk_class1/base-2026-191/{d}/xtalk_class1_D{d}_spx_base-2026-191.ecsv",
    "xtalk_class2": "dr1/xtalk_class2/base-2026-191/{d}/xtalk_class2_D{d}_spx_base-2026-191.ecsv",
    "zodi_scaling_v2": "dr1/zodi_scaling_v2/cal-zodi-v2-2026-254/{d}/zodi_scaling_v2_D{d}_spx_cal-zodi-v2-2026-254.ecsv",
    "gain_factors": "dr1/gain_factors/base-2026-191/gain_factors_spx_base-2026-191.yaml",
}

# Calibration images sampled by --examples: (product, detector, extensions read).
CAL_SAMPLES = [
    ("abs_gain_matrix", 3, ["IMAGE"]),
    ("dark", 3, ["IMAGE"]),
    ("dichroic", 3, ["IMAGE"]),
    ("nonfunc_v2", 3, ["COMBINED"]),
    ("nonlinear_pars", 3, ["Q_nl"]),
    ("readnoise_pars", 3, ["READNOISE-1"]),
    ("solid_angle_pixel_map", 3, ["IMAGE"]),
    ("spectral_wcs", 3, ["CWAVE", "CBAND"]),
    ("l3_flux_corrections", 3, ["IMAGE"]),
    ("he_template", 1, ["IMAGE"]),
]
# Small calibration files that --examples downloads in full: (product, detectors).
CAL_SMALL_FILES = [("sip", [3]), ("aurora_template", [1]), ("shuttle_glow_template", [5]),
                   ("xtalk_class1", [3]), ("xtalk_class2", [3]), ("zodi_scaling_v2", [1, 2, 3, 4, 5, 6]),
                   ("gain_factors", [None])]

# Row step for the calibration samples: every 34th row of 2040 (or 2048) = 60 (61) rows, about 3 % of a file.
CAL_ROW_STEP = 34


def flag_table(flags_header=None):
    """All Level-2 flag bits (Explanatory Supplement Table 16), compared with a FLAGS header.

    Returns an astropy Table with columns bit, value (= 2**bit), name, in_header (True if the header
    defines this bit) and meaning. Bits 3, 4, 5, 8, 13, 16, 18, 30 and 31 are not used.
    """
    defined = flag_bits(flags_header) if flags_header is not None else {}
    rows = [(bit, 1 << bit, name, name in defined, meaning) for bit, name, meaning in L2_FLAG_TABLE]
    return Table(rows=rows, names=["bit", "value", "name", "in_header", "meaning"])


def full_bitmask(names):
    """Integer mask with the bits of the given flag names, using Table 16 (works even when a FLAGS
    header does not list a flag, e.g. SNOWBALL in an image without snowballs)."""
    bits = {name: bit for bit, name, _ in L2_FLAG_TABLE}
    mask = 0
    for name in names:
        mask |= 1 << bits[name]
    return mask


def cal_url(product, detector):
    """Public HTTPS URL of a DR1 calibration file."""
    return f"{S3_HTTP}/" + CAL_KEYS[product].format(d=detector)


def calib_dir(outdir):
    """Sub-folder of data/ for the calibration examples (--examples)."""
    return Path(outdir) / "calib"


def calib_small_file(product, detector, outdir):
    """Download a small calibration file (ECSV, YAML or a tiny FITS) in full, keeping its official name."""
    url = cal_url(product, detector)
    return download_file(url, calib_dir(outdir) / url.rsplit("/", 1)[-1])


def tap_query(adql, cache_file, timeout=900):
    """Run an ADQL query on the IRSA TAP service (synchronous) and cache the answer (ECSV).

    The answer is requested as a VOTable (XML), which keeps units and column descriptions.
    """
    adql = " ".join(adql.split())

    def _query():
        r = requests.post(TAP_URL, data={"QUERY": adql, "LANG": "ADQL", "FORMAT": "votable"}, timeout=timeout)
        r.raise_for_status()
        return Table.read(io.BytesIO(r.content), format="votable", use_names_over_ids=True)

    return cached_table(cache_file, _query, what="IRSA TAP query")


def datalink_table(did, cache_file):
    """Ask IRSA's DataLink service for all files that belong to one product, cached (ECSV).

    did is the dataset identifier, e.g. 'ivo://irsa.ipac/spherex_dr1?2025W25_2A_0442_2/D3' (the
    'obs_publisher_did' column of SIA and TAP). For a spectral image the answer lists the image itself
    (semantics '#this'), a cutout service ('#cutout') and every calibration file used ('#calibration').
    """
    def _query():
        r = requests.get(DATALINK_URL, params={"ID": did}, timeout=300)
        r.raise_for_status()
        return Table.read(io.BytesIO(r.content), format="votable", use_names_over_ids=True)

    return cached_table(cache_file, _query, what="IRSA DataLink query")


def remote_headers(url, out_path, block_size=2**15):
    """Save the headers of every HDU of a remote FITS file (no pixel data) in a small JSON file.

    Only the header blocks are transferred (byte-range requests), so this costs a few hundred kB even
    for a 321 MB cube tile. Returns load_headers(out_path).
    """
    out_path = Path(out_path)
    if _need(out_path):
        def _read():
            hdul, fileobj = open_remote_fits(url, block_size=block_size)
            with fileobj:
                hdus, i = [], 0
                while True:
                    try:
                        hdu = hdul[i]
                    except IndexError:
                        break
                    hdus.append({"index": i, "name": hdu.name, "header": hdu.header.tostring(sep="\n")})
                    i += 1
                return {"url": url, "file_bytes": fileobj.size,
                        "bytes_transferred": fileobj.cache.total_requested_bytes, "hdus": hdus}
        info = retry(_read, what=f"headers of {url.rsplit('/', 1)[-1]}")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(info))
    return load_headers(out_path)


def load_headers(path):
    """Read a file written by remote_headers(): dict with url, file_bytes, bytes_transferred and
    'hdus' = list of (extension name, astropy Header)."""
    info = json.loads(Path(path).read_text())
    info["hdus"] = [(h["name"], fits.Header.fromstring(h["header"], sep="\n")) for h in info["hdus"]]
    return info


def remote_row_sample(url, out_path, extnames, step=CAL_ROW_STEP):
    """Read every step-th row (all columns) of 2-D image extensions of a remote FITS file.

    A cheap way to look at a whole 2040 x 2040 calibration image: with step=34 only 60 of the 2040
    rows are transferred (about 3 % of the file). The saved file has the primary header and, per
    extension, an image of shape (n_rows_read, n_columns) with the original header plus FULL_NY,
    FULL_NX (original shape) and ROWSTEP. NBYTES / SRCBYTES in the primary header = bytes transferred /
    size of the remote file.
    """
    out_path = Path(out_path)
    if _need(out_path):
        def _read():
            hdul, fileobj = open_remote_fits(url, block_size=8192)
            with fileobj:
                new = [fits.PrimaryHDU(header=hdul[0].header.copy())]
                for ext in extnames:
                    hdu = hdul[ext]
                    ny, nx = hdu.header["NAXIS2"], hdu.header["NAXIS1"]
                    rows = np.arange(0, ny, step)
                    data = np.stack([np.array(hdu.section[int(r), :]) for r in rows])
                    h = hdu.header.copy()
                    h["FULL_NY"], h["FULL_NX"] = (ny, "rows of the full image"), (nx, "columns of the full image")
                    h["ROWSTEP"] = (step, "only every ROWSTEP-th row (from row 0) was read")
                    new.append(fits.ImageHDU(data=data, header=h, name=hdu.name))
                new[0].header["SRC_URL"] = url[-68:]
                new[0].header["SRCBYTES"] = fileobj.size
                new[0].header["NBYTES"] = fileobj.cache.total_requested_bytes
                return fits.HDUList(new)
        hdul = retry(_read, what=f"row sample of {url.rsplit('/', 1)[-1]}")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        hdul.writeto(out_path)
    return out_path


def calibration_sample(product, detector, extnames, outdir):
    """Row sample (every 34th row) of one DR1 calibration image, saved as data/calib/sample_<product>_D<d>.fits."""
    return remote_row_sample(cal_url(product, detector),
                             calib_dir(outdir) / f"sample_{product}_D{detector}.fits", extnames)


def calibration_examples(outdir=DATA_DIR, workers=6):
    """All calibration examples (--examples): row samples, small files and ePSF headers.

    Returns a dict {product: path}. Row samples are read 6 files at a time.
    """
    out = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {p: pool.submit(calibration_sample, p, d, ext, outdir) for p, d, ext in CAL_SAMPLES}
        for p, job in jobs.items():
            out[p] = job.result()
    for product, detectors in CAL_SMALL_FILES:
        for d in detectors:
            out[product if len(detectors) == 1 else f"{product}_D{d}"] = calib_small_file(product, d, outdir)
    for product in ["epsf", "epsf_v2"]:
        path = calib_dir(outdir) / f"headers_{product}_D3.json"
        remote_headers(cal_url(product, 3), path)
        out[product] = path
    return out


# --- Level-2 spectral images: full headers, deep field, QR3 ---------------------------------------

def example_l2_headers(outdir=DATA_DIR):
    """Headers of all six HDUs of the full example image (2040 x 2040) on S3, without the pixels."""
    images = star_images(outdir)
    row = images[(images["obs_id"] == EXAMPLE_OBS_ID)
                 & (images["energy_bandpassname"] == f"SPHEREx-D{EXAMPLE_DETECTOR}")][0]
    return remote_headers(s3_url_from_cloud_access(row["cloud_access"]),
                          Path(outdir) / f"l2_headers_{EXAMPLE_OBS_ID}_D{EXAMPLE_DETECTOR}.json")


def example_datalink(outdir=DATA_DIR):
    """DataLink answer for the example image: the image, its cutout service and its calibration files."""
    did = f"ivo://irsa.ipac/spherex_dr1?{EXAMPLE_OBS_ID}/D{EXAMPLE_DETECTOR}"
    return datalink_table(did, Path(outdir) / f"datalink_{EXAMPLE_OBS_ID}_D{EXAMPLE_DETECTOR}.ecsv")


def qr3_star_images(outdir=DATA_DIR):
    """Quick Release 3 (Surveys 3 and 4) spectral images of the example star (IRSA SIA)."""
    return sia_query(STAR["ra"], STAR["dec"], collection="spherex_qr3", cache_file=Path(outdir) / "sia_star_qr3.ecsv")


COVERAGE_ADQL = """SELECT obs_collection, FLOOR(s_ra/2) AS ira, FLOOR((s_dec+90)/2) AS idec, COUNT(*) AS n
FROM spherex.obscore WHERE obs_collection IN ('spherex_dr1', 'spherex_dr1_deep')
GROUP BY obs_collection, FLOOR(s_ra/2), FLOOR((s_dec+90)/2)"""


def coverage_table(outdir=DATA_DIR):
    """Number of DR1 spectral images (wide and deep collections) per 2 x 2 degree cell of image centres (TAP, ~1 min)."""
    return tap_query(COVERAGE_ADQL, Path(outdir) / "tap_coverage_dr1.ecsv")


def _nep_where(collections="'spherex_dr1', 'spherex_dr1_deep'"):
    return (f"obs_collection IN ({collections}) AND "
            f"CONTAINS(POINT('ICRS', {NEP['ra']}, {NEP['dec']}), s_region) = 1")


def nep_counts(outdir=DATA_DIR):
    """Number of wide and deep DR1 images per detector that contain the north ecliptic pole (TAP)."""
    adql = (f"SELECT obs_collection, energy_bandpassname, COUNT(*) AS n FROM spherex.obscore "
            f"WHERE {_nep_where()} GROUP BY obs_collection, energy_bandpassname")
    return tap_query(adql, Path(outdir) / "tap_nep_counts.ecsv")


def nep_d2_images(outdir=DATA_DIR):
    """All detector-2 DR1 images (wide and deep) that contain the north ecliptic pole, sorted by time (TAP).

    Detector 2 because only detectors 2 and 5 have wide-survey images that contain the pole itself.
    """
    adql = (f"SELECT obs_collection, obs_id, t_min, obs_publisher_did, access_url FROM spherex.obscore "
            f"WHERE {_nep_where()} AND energy_bandpassname = 'SPHEREx-D2' ORDER BY t_min")
    return tap_query(adql, Path(outdir) / "tap_nep_d2.ecsv")


def deep_example(outdir=DATA_DIR):
    """The first deep-field detector-2 image at the north ecliptic pole: DataLink answer and all its headers."""
    images = nep_d2_images(outdir)
    row = images[images["obs_collection"] == "spherex_dr1_deep"][0]
    tag = f"{row['obs_id']}_D2"
    links = datalink_table(row["obs_publisher_did"], Path(outdir) / f"datalink_{tag}.ecsv")
    this = links[links["semantics"] == "#this"][0]
    headers = remote_headers(s3_url_from_cloud_access(this["cloud_access"]), Path(outdir) / f"l2_headers_{tag}.json")
    return row, links, headers


def tap_schema(outdir=DATA_DIR):
    """Names, units and descriptions of all columns of IRSA's SPHEREx TAP tables."""
    adql = ("SELECT table_name, column_name, datatype, unit, description FROM TAP_SCHEMA.columns "
            "WHERE table_name LIKE 'spherex.%' ORDER BY table_name")
    return tap_query(adql, Path(outdir) / "tap_schema_spherex.ecsv")


def dr1_calibration_list(outdir=DATA_DIR):
    """The DR1 calibration files as listed in TAP (collection spherex_dr1_cal)."""
    adql = ("SELECT obs_id, energy_bandpassname, algorithm_name, access_url FROM spherex.obscore "
            "WHERE obs_collection = 'spherex_dr1_cal'")
    return tap_query(adql, Path(outdir) / "tap_dr1_cal.ecsv")


# --- all-sky cube and HiPS tree --------------------------------------------------------------------

def cube_tile_headers(tile, outdir=DATA_DIR):
    """Headers of all five HDUs of a cube tile (IMAGE, NHITS, FLAGS, SPECTRAL_CHANNELS, WCS-WAVE)."""
    return remote_headers(cube_url(tile), Path(outdir) / f"cube_{tile}_headers.json", block_size=2**16)


def cube_three_planes(outdir=DATA_DIR):
    """Three planes of tile 2195 with IMAGE, NHITS and FLAGS: 15 (1.075 um, helium airglow),
    32 (1.592 um) and 50 (detector 3 channel 17, blank in DR1)."""
    return cube_cutout(CUBE_TILE, outdir, planes=[15, 32, 50], extensions=("IMAGE", "NHITS", "FLAGS"))


def star_cube_strip(outdir=DATA_DIR, nrows=7):
    """All 102 planes of 7 rows of tile 2195 centred on the example star (IMAGE, NHITS, FLAGS)."""
    with fits.open(cube_header(CUBE_TILE, outdir)) as head, warnings.catch_warnings():
        warnings.simplefilter("ignore")    # the saved IMAGE header has no pixels: astropy warns about the axes
        wcs = WCS(head["IMAGE"].header, fobj=head).celestial   # fobj: the wavelength axis is a lookup table
    _, y = wcs.world_to_pixel_values(STAR["ra"], STAR["dec"])
    y0 = int(np.round(y)) - nrows // 2
    return cube_cutout(CUBE_TILE, outdir, planes=range(102), y0=y0, nrows=nrows,
                       extensions=("IMAGE", "NHITS", "FLAGS"))


def cube_star_images(outdir=DATA_DIR):
    """The SIA answer for the cube collection (spherex_dr1_cube) at the example star: one tile."""
    return sia_query(STAR["ra"], STAR["dec"], collection="spherex_dr1_cube",
                     cache_file=Path(outdir) / "sia_star_cube.ecsv")


def hips_examples(outdir=DATA_DIR, tile=CUBE_TILE, frame=32):
    """From the HiPS tree: the 'properties' file, the frame table and one PNG frame of one tile."""
    outdir = Path(outdir)
    props = download_file(f"{S3_HTTP}/{HIPS_PREFIX}/properties", outdir / "hips_properties.txt")
    chans = download_file(f"{S3_HTTP}/{HIPS_PREFIX}/spectral_channels.ecsv", outdir / "hips_spectral_channels.ecsv")
    d = (tile // 10000) * 10000
    name = f"Npix{tile}.png" if frame == 0 else f"Npix{tile}_{frame}.png"
    png = download_file(f"{S3_HTTP}/{HIPS_PREFIX}/Norder5/Dir{d}/Npix{tile}/{name}", outdir / f"hips_Npix{tile}_{frame}.png")
    return props, chans, png


# --- listings of the S3 bucket -----------------------------------------------------------------------

S3_CAL_FOLDERS = ["abs_gain_matrix", "aurora_template", "dark", "dichroic", "epsf", "gain_factors", "he_template",
                  "l3_flux_corrections", "nonfunc_v2", "nonlinear_pars", "readnoise_pars", "shuttle_glow_template",
                  "sip", "solid_angle_pixel_map", "spectral_channels", "spectral_wcs", "xtalk_class1", "xtalk_class2",
                  "zodi_scaling_v2"]


def s3_inventory(outdir=DATA_DIR):
    """Cached listings of the bucket: top level, dr1/, every calibration folder, the planning periods
    in dr1/level2/, one planning period, the cube tiles and the HiPS tree. Returns a dict of results."""
    outdir = Path(outdir)
    out = {"top": s3_list("", cache_file=outdir / "s3_list_top.json"),
           "dr1": s3_list("dr1/", cache_file=outdir / "s3_list_dr1.json")}
    for folder in S3_CAL_FOLDERS:
        out[folder] = s3_list(f"dr1/{folder}/", delimiter="", cache_file=outdir / f"s3_list_dr1_{folder}.json")
    out["level2"] = s3_list("dr1/level2/", cache_file=outdir / "s3_list_dr1_level2.json")
    week = EXAMPLE_OBS_ID[:10]
    out["week"] = s3_list(f"dr1/level2/{week}/", cache_file=outdir / f"s3_list_dr1_level2_{week}.json")
    out["cube"] = s3_list("dr1/hips5_cube/", delimiter="", cache_file=outdir / "s3_list_dr1_hips5_cube.json")
    out["hips"] = s3_list(f"{HIPS_PREFIX}/", cache_file=outdir / "s3_list_dr1_spherex_allsky_cube.json")
    return out



# ---------------------------------------------------------------------------
# Small data sets read by the notebooks
# ---------------------------------------------------------------------------

def star_images(outdir=DATA_DIR):
    """SIA list of all DR1 wide-survey images that contain the example star."""
    return sia_query(STAR["ra"], STAR["dec"], cache_file=Path(outdir) / "sia_star.ecsv")


def example_cutout(outdir=DATA_DIR):
    """A small IRSA cutout (0.1 deg) of one detector-3 image around the star, and its archive row."""
    images = star_images(outdir)
    row = images[(images["obs_id"] == EXAMPLE_OBS_ID)
                 & (images["energy_bandpassname"] == f"SPHEREx-D{EXAMPLE_DETECTOR}")][0]
    url = f"{row['access_url']}?center={STAR['ra']},{STAR['dec']}&size=0.1"
    path = Path(outdir) / f"cutout_{EXAMPLE_OBS_ID}_D{EXAMPLE_DETECTOR}.fits"
    return download_file(url, path), row


def coverage_plane(outdir=DATA_DIR):
    """One plane (channel 32, 1.59 um) of cube tile 2195: IMAGE and NHITS."""
    return cube_cutout(CUBE_TILE, outdir, planes=[32], extensions=("IMAGE", "NHITS"))


def cube_strip(outdir=DATA_DIR):
    """All 102 planes of a 112-row strip of cube tile 2195 (IMAGE and FLAGS)."""
    return cube_cutout(CUBE_TILE, outdir, planes=range(102), y0=CUBE_SLAB_Y0, nrows=CUBE_SLAB_ROWS,
                       extensions=("IMAGE", "FLAGS"))


def tile_galaxies(outdir=DATA_DIR):
    """SDSS spectroscopic galaxies (redshift, size, ugriz photometry) in the box around cube tile 2195."""
    return query_sdss(tile_galaxies_sql(CUBE_TILE), Path(outdir) / f"sdss_tile{CUBE_TILE}_galaxies.ecsv")


def strip_galaxies(outdir=DATA_DIR):
    """The cube strip and the SDSS spectroscopic galaxies around its tile."""
    return cube_strip(outdir), tile_galaxies(outdir)


def spectral_channels(outdir=DATA_DIR):
    """Table of the 102 spectral channels (detector, central wavelength, R, bandwidth, ...)."""
    return Table.read(spectral_channels_file(outdir), hdu="SPECTRAL_CHANNELS")


def pixel_wavelengths(hdul):
    """Central wavelength (micron) of every pixel of an open spectral image or cutout.

    Uses the image's wavelength coordinates (WCS "W", a small lookup table in the WCS-WAVE
    extension); the sky-distortion (SIP) terms of the header do not apply to wavelength.
    """
    header = hdul["IMAGE"].header
    wave_wcs = WCS(header, fobj=hdul, key="W")
    wave_wcs.sip = None
    rows, cols = np.indices((header["NAXIS2"], header["NAXIS1"]))
    wavelength, bandwidth = wave_wcs.pixel_to_world_values(cols, rows)
    return wavelength


def cube_pixel(hdul, ra, dec):
    """Pixel position (x = column, y = row; 0-based) of (ra, dec) in an open cube file."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")    # the wavelength axis of the cube WCS is a lookup table
        wcs = WCS(hdul["IMAGE"].header, fobj=hdul).celestial
    x, y = wcs.world_to_pixel_values(ra, dec)
    return float(x), float(y)


# ---------------------------------------------------------------------------
# Forced PSF photometry on the Level-2 images (notebooks 07-09)
# ---------------------------------------------------------------------------

TARGETS = {"star": STAR, "galaxy": GALAXY}

# Flags that make a pixel unusable for photometry: the pipeline's list (Explanatory Supplement 3.3)
# plus DICHROIC. SOURCE is not in the list: it marks the target itself.
PHOT_MASK = PHOTOMETRY_MASK_FLAGS + ["DICHROIC"]
FIT_RADIUS = 4.5          # only pixels closer than this to the source (in pixels) enter the PSF fit
EPSF_OVERSAMPLING = 5     # the ePSF models are sampled 5 times finer than the detector pixels
SYSTEMATIC_ERROR = 0.03   # like the pipeline, add 3 % of the flux to every flux error


def target_images(target, outdir=DATA_DIR):
    """SIA list of all DR1 images that contain the star ("star") or the galaxy ("galaxy")."""
    t = TARGETS[target]
    return sia_query(t["ra"], t["dec"], cache_file=Path(outdir) / f"sia_{target}.ecsv")


def source_position(hdul, ra, dec):
    """Where (ra, dec) falls in an open image file (stamp or cutout).

    Returns x, y (0-based pixels of this file), x_det, y_det (pixels on the full 2040 x 2040
    detector, from WCS "A"), and the wavelength and bandwidth there in micron (from WCS "W").
    """
    header = hdul["IMAGE"].header
    x, y = WCS(header).world_to_pixel_values(ra, dec)
    x_det = x + 1 - header["CRPIX1A"]
    y_det = y + 1 - header["CRPIX2A"]
    wave_wcs = WCS(header, fobj=hdul, key="W")
    wave_wcs.sip = None                    # the sky distortion terms do not apply to wavelength
    wavelength, bandwidth = wave_wcs.pixel_to_world_values(x, y)
    return float(x), float(y), float(x_det), float(y_det), float(wavelength), float(bandwidth)


def psf_model(epsf, x, y, x_det, y_det, shape):
    """Image of a point source at (x, y), normalised to a sum of 1.

    Uses the ePSF model of the detector zone nearest to the full-detector position (x_det, y_det),
    evaluated at the centres of the pixels of an image with this shape.
    """
    from photutils.psf import ImagePSF
    zone = int(np.argmin(np.hypot(epsf["XCENTER"] - x_det, epsf["YCENTER"] - y_det)))
    psf = ImagePSF(data=np.array(epsf["EPSF"][zone]), oversampling=EPSF_OVERSAMPLING)
    yy, xx = np.indices(shape)
    model = psf.evaluate(xx, yy, flux=1.0, x_0=x, y_0=y)
    return model / model.sum()


def fit_psf(data, variance, good, psf):
    """Weighted least-squares fit of data = F * psf + B on the good pixels (weights 1/variance).

    Returns F, B, the error of F and the reduced chi^2 (all NaN if fewer than 10 good pixels).
    Notebook 07 writes out the same fit step by step.
    """
    if good.sum() < 10:
        return np.nan, np.nan, np.nan, np.nan
    w = np.where(good, 1.0 / np.where(variance > 0, variance, 1.0), 0.0)
    d = np.where(good, data, 0.0)
    A = np.array([[np.sum(w * psf * psf), np.sum(w * psf)],
                  [np.sum(w * psf), np.sum(w)]])
    b = np.array([np.sum(w * psf * d), np.sum(w * d)])
    cov = np.linalg.inv(A)
    F, B = cov @ b
    chi2 = np.sum(w * (d - F * psf - B) ** 2) / (good.sum() - 2)
    return F, B, np.sqrt(cov[0, 0]), chi2


def pixel_solid_angle(wcs, x, y):
    """Solid angle (sr) of the pixel at (x, y), from the sky positions of its neighbours."""
    import astropy.units as u
    centre, step_x, step_y = wcs.pixel_to_world([x, x + 1, x], [y, y, y + 1])
    dlon1, dlat1 = centre.spherical_offsets_to(step_x)
    dlon2, dlat2 = centre.spherical_offsets_to(step_y)
    return abs((dlon1 * dlat2 - dlat1 * dlon2).to_value(u.sr))


def measure_stamp(path, ra, dec, epsf_tables):
    """Forced PSF photometry at (ra, dec) in one stamp file. Returns one row (dict) of the result."""
    with fits.open(path) as hdul:
        header = hdul["IMAGE"].header
        data = hdul["IMAGE"].data - hdul["ZODI"].data
        variance, flags = hdul["VARIANCE"].data, hdul["FLAGS"].data
        x, y, x_det, y_det, wavelength, bandwidth = source_position(hdul, ra, dec)
        bad_bits = bitmask(hdul["FLAGS"].header, PHOT_MASK)
    yy, xx = np.indices(data.shape)
    usable = ((flags & bad_bits) == 0) & np.isfinite(data) & (variance > 0)
    good = usable & (np.hypot(xx - x, yy - y) <= FIT_RADIUS)
    core = (np.abs(xx - np.round(x)) <= 1) & (np.abs(yy - np.round(y)) <= 1)   # 3 x 3 pixels at the source
    psf = psf_model(epsf_tables[header["DETECTOR"]], x, y, x_det, y_det, data.shape)
    F, B, F_err, chi2 = fit_psf(data, variance, good, psf)
    to_mjy = 1e9 * pixel_solid_angle(WCS(header), x, y)        # (MJy/sr) x pixel -> mJy
    return {"obs_id": header["OBSID"], "detector": header["DETECTOR"], "mjd": header["MJD-AVG"],
            "wavelength": wavelength, "bandwidth": bandwidth,
            "flux": F * to_mjy, "flux_err_stat": F_err * to_mjy, "background": B, "chi2": chi2,
            "n_good": int(good.sum()), "n_bad_core": int((core & ~usable).sum())}


def target_stamps(target, outdir=DATA_DIR):
    """Download (once) an 11 x 11-pixel stamp of every DR1 image of the target and the six ePSF tables.

    Returns (list of stamp files, {detector: ePSF table}). The first run transfers about 130 MB per
    target and takes a few minutes; afterwards everything is read from data/.
    """
    t = TARGETS[target]
    images = target_images(target, outdir)
    paths = download_stamps(target, t["ra"], t["dec"], images, outdir)
    epsf_tables = {d: Table.read(epsf_file(d, images, outdir), hdu="EPSF") for d in range(1, 7)}
    return sorted(p for p in paths if p is not None), epsf_tables


def forced_photometry(target, outdir=DATA_DIR):
    """Forced PSF photometry of the star or the galaxy in all its DR1 images.

    Fits flux x PSF + background in a stamp of every image (the recipe of notebook 07) and
    applies two quality cuts. Returns a Table with one row per image: detector, wavelength
    (micron), flux and flux_err (mJy; flux_err includes a 3 % systematic term), chi2, and keep
    (False if fewer than 30 usable pixels, a bad pixel in the 3 x 3 core, or a chi^2 more than
    5 times the median of this target).
    """
    t = TARGETS[target]
    paths, epsf_tables = target_stamps(target, outdir)
    phot = Table([measure_stamp(p, t["ra"], t["dec"], epsf_tables) for p in paths])
    enough_pixels = (phot["n_good"] >= 30) & (phot["n_bad_core"] == 0)
    phot["keep"] = enough_pixels & (phot["chi2"] / np.nanmedian(phot["chi2"]) < 5)
    phot["flux_err"] = np.hypot(phot["flux_err_stat"], SYSTEMATIC_ERROR * phot["flux"])
    phot["wavelength"].unit = phot["bandwidth"].unit = "um"
    for col in ["flux", "flux_err", "flux_err_stat"]:
        phot[col].unit = "mJy"
    for col, fmt in [("wavelength", ".3f"), ("bandwidth", ".3f"), ("flux", ".3f"), ("flux_err", ".3f"),
                     ("flux_err_stat", ".3f"), ("background", ".4f"), ("chi2", ".2f"), ("mjd", ".4f")]:
        phot[col].info.format = fmt
    return phot


def nearest_channel(detectors, wavelengths, outdir=DATA_DIR):
    """Index (0-101) of the spectral channel of each measurement: the channel of the same detector
    whose central wavelength is nearest."""
    channels = spectral_channels(outdir)
    centre, chan_det = np.array(channels["WAVELENGTH"]), np.array(channels["DETECTOR"])
    index = []
    for d, w in zip(detectors, wavelengths):
        mine = np.flatnonzero(chan_det == d)
        index.append(mine[np.argmin(np.abs(centre[mine] - w))])
    return np.array(index)


def bin_to_channels(phot, outdir=DATA_DIR):
    """Inverse-variance weighted mean of the kept measurements in each spectral channel.

    Returns a Table with one row per channel that has data: wavelength (channel centre, micron),
    detector, flux, flux_err (mJy) and n (number of measurements). Notebook 08 writes this out.
    """
    channels = spectral_channels(outdir)
    good = phot[phot["keep"]]
    index = nearest_channel(good["detector"], good["wavelength"], outdir)
    rows = []
    for k in np.unique(index):
        sel = good[index == k]
        weight = 1 / np.asarray(sel["flux_err"]) ** 2
        rows.append((channels["WAVELENGTH"][k], channels["DETECTOR"][k],
                     np.sum(weight * sel["flux"]) / np.sum(weight), 1 / np.sqrt(np.sum(weight)), len(sel)))
    return Table(rows=rows, names=["wavelength", "detector", "flux", "flux_err", "n"])


def star_catalogue_fluxes(outdir=DATA_DIR):
    """2MASS J, H, Ks and AllWISE W1, W2 flux densities of the star in mJy.

    Catalogue (Vega) magnitudes are converted with each filter's zero point F0 (from the SVO
    Filter Profile Service): F = F0 x 10**(-0.4 m). Returns a Table: band, wavelength (effective,
    micron), flux, flux_err (mJy).
    """
    outdir = Path(outdir)
    tmass = query_2mass(STAR["ra"], STAR["dec"], outdir / "star_2mass.ecsv")
    wise = query_allwise(STAR["ra"], STAR["dec"], outdir / "star_allwise.ecsv")
    zero_points = {}
    for facility in ["2MASS", "WISE"]:
        for filter_id, zp, weff in svo_zero_points(facility, outdir):
            zero_points[filter_id] = (zp, weff)
    bands = [("J", "2MASS/2MASS.J", tmass, "j_m", "j_msigcom"), ("H", "2MASS/2MASS.H", tmass, "h_m", "h_msigcom"),
             ("Ks", "2MASS/2MASS.Ks", tmass, "k_m", "k_msigcom"),
             ("W1", "WISE/WISE.W1", wise, "w1mpro", "w1sigmpro"), ("W2", "WISE/WISE.W2", wise, "w2mpro", "w2sigmpro")]
    rows = []
    for band, filter_id, cat, mag, err in bands:
        zp, weff = zero_points[filter_id]
        flux = zp * 10 ** (-0.4 * cat[mag][0]) * 1e3              # Jy -> mJy
        rows.append((band, weff / 1e4, flux, flux * 0.4 * np.log(10) * cat[err][0]))
    return Table(rows=rows, names=["band", "wavelength", "flux", "flux_err"])


def galaxy_redshift(outdir=DATA_DIR):
    """SDSS spectroscopic redshift and a few properties of the example galaxy (a one-row Table)."""
    return query_sdss(galaxy_sdss_sql(GALAXY["specobjid"]), Path(outdir) / "galaxy_sdss.ecsv")


# ---------------------------------------------------------------------------
# Aperture photometry on the all-sky cube and CIGALE (notebooks 11-12)
# ---------------------------------------------------------------------------

# Every cube pixel is a HEALPix pixel of nside 32 x 512 = 16384, all with the same solid angle (sr).
CUBE_PIXEL_SR = 4 * np.pi / (12 * (32 * 512) ** 2)
UJY_PER_CUBE_PIXEL = 1e12 * CUBE_PIXEL_SR      # 1 MJy/sr in one cube pixel, in microJansky
CUBE_SOURCE_BIT = 1 << 21                       # the SOURCE flag in the cube FLAGS planes
R_AP, R_IN, R_OUT = 1.0, 3.0, 5.0               # aperture radius and background ring, in cube pixels


def cube_aperture_flux(plane, plane_flags, x, y, r_ap=R_AP):
    """Background-subtracted aperture flux (microJansky) at positions (x, y) in one cube channel.

    Sums the pixels within r_ap pixels of each position and subtracts the sigma-clipped median of
    a ring 3 to 5 pixels away (ignoring pixels flagged SOURCE). Missing pixels (NaN) are skipped
    and the sum is scaled up by the missing area; apertures with more than 30 % missing are NaN.
    """
    from astropy.stats import SigmaClip
    from photutils.aperture import ApertureStats, CircularAnnulus, CircularAperture, aperture_photometry
    bad = ~np.isfinite(plane)
    positions = np.column_stack([x, y])
    aperture = CircularAperture(positions, r=r_ap)
    annulus = CircularAnnulus(positions, r_in=R_IN, r_out=R_OUT)
    background = ApertureStats(plane, annulus, mask=bad | ((plane_flags & CUBE_SOURCE_BIT) > 0),
                               sigma_clip=SigmaClip(sigma=3.0)).median
    total = np.array(aperture_photometry(np.where(bad, 0.0, plane), aperture)["aperture_sum"])
    good_fraction = np.array(aperture_photometry((~bad).astype(float), aperture)["aperture_sum"]) / aperture.area
    flux = (total / np.maximum(good_fraction, 1e-3) - np.array(background) * aperture.area) * UJY_PER_CUBE_PIXEL
    flux[good_fraction < 0.7] = np.nan
    return flux


def blank_positions(shape, n=4000, seed=42, margin=8):
    """n random (x, y) positions in an image of this shape, at least margin pixels from the edges."""
    rng = np.random.default_rng(seed)
    x = rng.uniform(margin, shape[-1] - 1 - margin, n)
    y = rng.uniform(margin, shape[-2] - margin, n)
    return x, y


def far_from_sources(plane_flags, x, y, half_size=2):
    """True for positions with no SOURCE-flagged pixel in the 5 x 5 pixels around them."""
    keep = []
    for xi, yi in zip(x, y):
        i, j = int(round(xi)), int(round(yi))
        box = plane_flags[j - half_size:j + half_size + 1, i - half_size:i + half_size + 1]
        keep.append(not np.any(box & CUBE_SOURCE_BIT))
    return np.array(keep)


def robust_std(values):
    """Standard deviation estimated from the median absolute deviation (insensitive to outliers)."""
    values = np.asarray(values)
    return 1.4826 * np.median(np.abs(values - np.median(values)))


def blank_aperture_noise(cube, flags, r_ap=R_AP):
    """1-sigma noise (microJansky) of one aperture in every channel of a cube strip.

    The robust spread of the fluxes in 4000 apertures at random positions without catalogued
    sources (the recipe of notebook 11). Channels without data get NaN.
    """
    x, y = blank_positions(cube.shape)
    noise = np.full(len(cube), np.nan)
    for k in range(len(cube)):
        if not np.isfinite(cube[k]).any():
            continue
        flux = cube_aperture_flux(cube[k], flags[k], x, y, r_ap)
        blank = flux[far_from_sources(flags[k], x, y) & np.isfinite(flux)]
        noise[k] = robust_std(blank)
    return noise


def photoz_sample(outdir=DATA_DIR):
    """Bright, isolated SDSS galaxies inside the cube strip (the photo-z sample of notebook 12).

    Keeps SDSS spectroscopic galaxies with r < 17.5 inside tile 2195 (at least 8 pixels from its
    left and right edges and from the ends of the strip), with no other SDSS object within 25 arcsec
    that is less than 2 mag fainter and no star brighter than r = 15 within 60 arcsec. Adds columns
    x, y = position in strip pixels.
    """
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    import healpy as hp
    outdir = Path(outdir)
    galaxies = tile_galaxies(outdir)
    sources = query_sdss(tile_sources_sql(CUBE_TILE), outdir / f"sdss_tile{CUBE_TILE}_sources.ecsv")
    with fits.open(cube_header(CUBE_TILE, outdir)) as head, warnings.catch_warnings():
        warnings.simplefilter("ignore")    # the saved IMAGE header has no pixels: astropy warns about the axes
        tile_wcs = WCS(head["IMAGE"].header, fobj=head).celestial
    galaxies["x"], galaxies["y"] = tile_wcs.world_to_pixel_values(galaxies["ra"], galaxies["dec"])
    in_tile = hp.ang2pix(32, np.array(galaxies["ra"]), np.array(galaxies["dec"]), lonlat=True, nest=True) == CUBE_TILE
    in_tile &= (galaxies["x"] > 8) & (galaxies["x"] < 503)
    gal_coords = SkyCoord(galaxies["ra"], galaxies["dec"], unit="deg")
    src_coords = SkyCoord(sources["ra"], sources["dec"], unit="deg")
    i_gal, i_src, sep, _ = src_coords.search_around_sky(gal_coords, 60 * u.arcsec)
    isolated = np.ones(len(galaxies), dtype=bool)
    for i, j, s in zip(i_gal, i_src, sep.arcsec):
        if s < 1.0:
            continue                                                   # the galaxy itself
        if s < 25 and sources["petroMag_r"][j] < galaxies["petroMag_r"][i] + 2.0:
            isolated[i] = False                                        # a neighbour bright enough to matter
        if sources["type"][j] == 6 and sources["psfMag_r"][j] < 15:   # type 6 = star in SDSS
            isolated[i] = False
    y0, nrows = CUBE_SLAB_Y0, CUBE_SLAB_ROWS
    in_strip = (galaxies["y"] > y0 + 8) & (galaxies["y"] < y0 + nrows - 8)
    sample = galaxies[in_tile & isolated & (galaxies["petroMag_r"] < 17.5) & in_strip]
    sample["y"] -= y0                                                  # row inside the strip
    return sample


def clean_single_channels(flux, noise, wavelengths, n_sigma=5.0, model_error=0.1):
    """Set to NaN single channel values that differ from the median of their 6 neighbours (3 on each
    side in wavelength) by more than n_sigma x (noise and 10 % of the flux added in quadrature)."""
    flux = flux.copy()
    order = np.argsort(wavelengths)
    for i in range(len(flux)):
        f = flux[i, order]
        for j in range(len(f)):
            if not np.isfinite(f[j]):
                continue
            reference = np.nanmedian(np.r_[f[max(0, j - 3):j], f[j + 1:j + 4]])
            sigma = np.hypot(noise[order][j], model_error * abs(reference))
            if abs(f[j] - reference) > n_sigma * sigma:
                flux[i, order[j]] = np.nan
    return flux


def cube_galaxy_photometry(outdir=DATA_DIR):
    """Aperture photometry of the photo-z sample in every channel of the cube strip.

    Returns (sample, flux, noise): the galaxy table, flux in microJansky (galaxies x 102 channels;
    NaN where there are no data or a single channel was an outlier) and the blank-aperture noise
    of each channel in microJansky.
    """
    sample = photoz_sample(outdir)
    with fits.open(cube_strip(outdir)) as strip:
        cube = strip["IMAGE"].data.astype(float)
        flags = strip["FLAGS"].data
        wavelengths = np.array(strip["SPECTRAL_CHANNELS"].data["WAVELENGTH"])
    noise = blank_aperture_noise(cube, flags)
    flux = np.full((len(sample), len(cube)), np.nan)
    for k in np.flatnonzero(np.isfinite(noise)):
        flux[:, k] = cube_aperture_flux(cube[k], flags[k], sample["x"], sample["y"])
    return sample, clean_single_channels(flux, noise, wavelengths), noise


def channel_response(row, n=200):
    """Approximate transmission of one cube channel (a row of the channel table).

    The pixels that went into a channel have central wavelengths spread between WL_MIN and WL_MAX,
    each with a Gaussian response of full width BANDWIDTH: so the channel is a top hat convolved
    with a Gaussian. Returns (wavelength in micron, relative transmission).
    """
    from scipy.special import erf
    sigma = row["BANDWIDTH"] / 2.3548
    lam = np.linspace(row["WL_MIN"] - 4 * sigma, row["WL_MAX"] + 4 * sigma, n)
    trans = 0.5 * (erf((lam - row["WL_MIN"]) / (np.sqrt(2) * sigma))
                   - erf((lam - row["WL_MAX"]) / (np.sqrt(2) * sigma)))
    return lam, trans


def _pcigale_tool(name):
    """Path of a CIGALE command-line tool (installed next to the running python)."""
    import shutil
    import sys
    local = Path(sys.executable).parent / name
    return str(local) if local.exists() else shutil.which(name)


def add_spherex_filters(outdir=DATA_DIR, run_root="cigale_run"):
    """Make the 102 SPHEREx cube channels known to CIGALE as filters (only those still missing).

    Returns the list of the 102 filter names, in channel order ("spherex.dr1.D<detector>C<channel>").
    """
    import subprocess
    try:
        from pcigale.data import SimpleDatabase
    except ImportError as err:
        raise RuntimeError("CIGALE is not installed: use the newdata2026 kernel or run ../install_cigale.sh") from err
    channels = spectral_channels(outdir)
    names = [f"spherex.dr1.D{d}C{c:02d}" for d, c in zip(channels["DETECTOR"], channels["SUBCHAN"])]
    with SimpleDatabase("filters") as db:
        known = set(db.parameters["name"])
    files = []
    for row, name in zip(channels, names):
        if name in known:
            continue
        lam, trans = channel_response(row)
        path = Path(run_root) / "filters" / f"{name}.dat"
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"# {name}", "# energy", "# SPHEREx DR1 cube channel (approximate response)"]
        lines += [f"{l:.3f} {t:.6e}" for l, t in zip(lam * 1e4, trans)]     # micron -> Angstrom
        path.write_text("\n".join(lines) + "\n")
        files.append(str(path))
    if files:
        result = subprocess.run([_pcigale_tool("pcigale-filters"), "add"] + files, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(result.stderr[-2000:])
    return names


def write_cigale_input(path, flux_mjy, err_mjy, filter_names):
    """CIGALE input table: id, redshift = -1 (photo-z mode), then flux and flux_err (mJy) per filter."""
    table = Table()
    table["id"] = [f"gal{i:02d}" for i in range(len(flux_mjy))]
    table["redshift"] = -1.0
    for j, name in enumerate(filter_names):
        table[name] = flux_mjy[:, j]
        table[name + "_err"] = err_mjy[:, j]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    table.write(path, format="ascii.commented_header", overwrite=True)
    return table


def run_cigale(run_dir, z_step=0.005, z_max=0.5, additional_error=0.1, cores=4):
    """Configure and run CIGALE in photo-z mode on run_dir/input.txt; return the results Table.

    The model grid is deliberately small: delayed star-formation history (tau = 0.5, 2, 8 Gyr;
    age = 1, 3, 7 Gyr), Bruzual & Charlot (2003) stars (Chabrier IMF, solar metallicity), nebular
    emission, Calzetti-like dust attenuation (E(B-V) of the gas = 0, 0.3, 0.6), Dale et al. (2014)
    dust emission (alpha = 2) and redshifts from z_step to z_max. additional_error (10 %) is added
    to every flux error because no model matches a galaxy perfectly. Takes about 15 s on 4 cores.
    """
    import re
    import shutil
    import subprocess
    from configobj import ConfigObj
    pcigale = _pcigale_tool("pcigale")
    run_dir = Path(run_dir)
    for old in ["pcigale.ini", "pcigale.ini.spec"]:
        (run_dir / old).unlink(missing_ok=True)
    shutil.rmtree(run_dir / "out", ignore_errors=True)
    subprocess.run([pcigale, "init"], cwd=run_dir, capture_output=True, check=True)
    config = ConfigObj(str(run_dir / "pcigale.ini"), encoding="utf8")
    config["data_file"] = "input.txt"
    config["sed_modules"] = ["sfhdelayed", "bc03", "nebular", "dustatt_modified_starburst", "dale2014", "redshifting"]
    config["analysis_method"] = "pdf_analysis"
    config["cores"] = cores
    config.write()
    subprocess.run([pcigale, "genconf"], cwd=run_dir, capture_output=True, check=True)
    config = ConfigObj(str(run_dir / "pcigale.ini"), encoding="utf8")
    modules = config["sed_modules_params"]
    modules["sfhdelayed"]["tau_main"] = [500, 2000, 8000]          # Myr
    modules["sfhdelayed"]["age_main"] = [1000, 3000, 7000]         # Myr
    modules["bc03"]["imf"] = 1                                     # 1 = Chabrier
    modules["bc03"]["metallicity"] = 0.02
    modules["dustatt_modified_starburst"]["E_BV_lines"] = [0.0, 0.3, 0.6]
    modules["dale2014"]["alpha"] = 2.0
    modules["redshifting"]["redshift"] = [round(z, 4) for z in np.arange(z_step, z_max + z_step / 2, z_step)]
    config["analysis_params"]["variables"] = ["universe.redshift", "stellar.m_star"]
    config["analysis_params"]["save_best_sed"] = True
    config["additionalerror"] = additional_error
    config.write()
    result = subprocess.run([pcigale, "run"], cwd=run_dir, capture_output=True, text=True)
    if result.returncode != 0 or not (run_dir / "out" / "results.fits").exists():
        plain = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout + result.stderr)   # remove terminal colours
        raise RuntimeError("CIGALE failed:\n" + plain[-3000:])
    return Table.read(run_dir / "out" / "results.fits")


def cigale_best_model(run_dir, galaxy_id):
    """Best-fit model spectrum of one galaxy from a CIGALE run: (wavelength in micron, flux density in mJy)."""
    model = Table.read(Path(run_dir) / "out" / f"{galaxy_id}_best_model.fits")
    return np.array(model["wavelength"]) / 1e3, np.array(model["Fnu"])


def sdss_ugriz(sample):
    """SDSS ugriz fluxes of the sample for CIGALE: (filter names, flux, error), both in mJy.

    Uses the model magnitudes corrected for Galactic extinction, the small offsets of SDSS
    magnitudes from AB (-0.04 in u, +0.02 in z) and a 0.05 mag error floor.
    """
    ab_offset = {"u": -0.04, "g": 0.0, "r": 0.0, "i": 0.0, "z": 0.02}
    names, flux, err = [], [], []
    for band in "ugriz":
        mag = np.array(sample[f"modelMag_{band}"]) - np.array(sample[f"extinction_{band}"]) + ab_offset[band]
        f_mjy = 3631e3 * 10 ** (-0.4 * mag)                        # AB: 0 mag = 3631 Jy
        names.append(f"sloan.sdss.{band}")
        flux.append(f_mjy)
        err.append(f_mjy * 0.4 * np.log(10) * np.hypot(np.array(sample[f"modelMagErr_{band}"]), 0.05))
    return names, np.array(flux).T, np.array(err).T


# ---------------------------------------------------------------------------
# What each notebook downloads (used by download_data.py)
# ---------------------------------------------------------------------------

def fetch_examples(outdir):
    """One small example of every DR1 product described in DATA.md (download_data.py --examples)."""
    outdir = Path(outdir)

    def step(text):
        print(f"  {text} ...", flush=True)

    step("Level-2 spectral image: SIA lists, IRSA cutout, headers, DataLink")
    cutout, row = example_cutout(outdir)
    qr3_star_images(outdir)
    example_l2_headers(outdir)
    example_datalink(outdir)
    with fits.open(cutout) as hdul:
        hdr = hdul["IMAGE"].header
        x, y = WCS(hdr).world_to_pixel_values(STAR["ra"], STAR["dec"])
        ix = int(np.round(x + 1 - hdr["CRPIX1A"]))
        iy = int(np.round(y + 1 - hdr["CRPIX2A"]))
    remote_section(f"{S3_HTTP}/" + SPECTRAL_WCS_KEY.format(d=EXAMPLE_DETECTOR), ["CWAVE", "CBAND"],
                   iy - 5, iy + 6, ix - 5, ix + 6,
                   outdir / f"spectral_wcs_patch_D{EXAMPLE_DETECTOR}_{EXAMPLE_OBS_ID}.fits")
    l2_stamp_from_s3(s3_url_from_cloud_access(row["cloud_access"]), STAR["ra"], STAR["dec"],
                     stamp_path(outdir, "star", EXAMPLE_OBS_ID, EXAMPLE_DETECTOR))
    step("deep-field images and archive tables (TAP; the coverage query takes about a minute)")
    nep_counts(outdir)
    deep_example(outdir)
    coverage_table(outdir)
    tap_schema(outdir)
    dr1_calibration_list(outdir)
    step("listings of the S3 bucket")
    s3_inventory(outdir)
    step("all-sky cube and HiPS tree")
    spectral_channels_file(outdir)
    cube_star_images(outdir)
    cube_header(CUBE_TILE, outdir)
    coverage_plane(outdir)
    cube_tile_headers(CUBE_TILE, outdir)
    cube_three_planes(outdir)
    star_cube_strip(outdir)
    hips_examples(outdir)
    step("calibration products (row samples and small files)")
    calibration_examples(outdir)


def fetch_overview(outdir):
    """Notebook 00: the image list, one cutout, one cube plane and the cube rows through the star."""
    example_cutout(outdir)
    coverage_plane(outdir)
    star_cube_strip(outdir)


def fetch_star_spectrum(outdir):
    """Notebook 08: stamps of all images of the star, ePSF tables, channel table, 2MASS/WISE fluxes."""
    target_stamps("star", outdir)
    spectral_channels_file(outdir)
    star_catalogue_fluxes(outdir)


def fetch_galaxy_lines(outdir):
    """Notebook 09: stamps of all images of the galaxy, ePSF tables, channel table, SDSS redshift."""
    target_stamps("galaxy", outdir)
    spectral_channels_file(outdir)
    galaxy_redshift(outdir)


def fetch_photoz(outdir):
    """Notebook 12: cube strip, tile header, channel table and the SDSS tables (CIGALE itself is not data)."""
    spectral_channels_file(outdir)
    cube_strip(outdir)
    photoz_sample(outdir)


FETCHERS = {
    "00": fetch_overview,
    "01": star_images,
    "02": spectral_channels_file,
    "03": example_cutout,
    "04": coverage_plane,
    "05": cube_strip,
    "06": example_cutout,
    "07": example_cutout,
    "08": fetch_star_spectrum,
    "09": fetch_galaxy_lines,
    "10": strip_galaxies,
    "11": cube_strip,
    "12": fetch_photoz,
    "examples": fetch_examples,
}

_CUTOUT = [("sia_star.ecsv", "list of DR1 images of the example star (IRSA SIA)", 0.3),
           ("cutout_2025W25_2A_0442_2_D3.fits", "IRSA cutout (0.1 deg) of one detector-3 image", 4.1)]
_STRIP = [("cube_2195_planesall_rows310-421.fits", "all 102 planes of 112 rows of cube tile 2195: IMAGE and FLAGS (~60 MB transferred)", 47)]
_CHANNELS = [("spectral_channels.fits", "spectral-channel calibration file (table of the 102 channels)", 4.2)]
_EPSF = [("epsf_D1.fits ... epsf_D6.fits", "PSF tables of the six detectors (~30 MB transferred)", 23)]

MANIFEST = {
    "00": _CUTOUT + [
        ("cube_2195_planes32_rows0-511.fits", "one plane (1.59 um) of cube tile 2195: IMAGE and NHITS", 2.1),
        ("cube_2195_header.fits", "headers and channel table of cube tile 2195 (no pixels)", 0.1),
        ("cube_2195_planesall_rows282-288.fits", "all 102 planes of 7 rows through the star: IMAGE, NHITS, FLAGS", 4.4)],
    "01": _CUTOUT[:1],
    "02": _CHANNELS,
    "03": _CUTOUT,
    "04": [("cube_2195_planes32_rows0-511.fits", "one plane (1.59 um) of cube tile 2195: IMAGE and NHITS", 2.1)],
    "05": _STRIP,
    "06": _CUTOUT,
    "07": _CUTOUT,
    "08": _CUTOUT[:1] + _EPSF + _CHANNELS + [
        ("stamps/star/*.fits", "232 stamps of 11 x 11 pixels, one per image (~130 MB transferred)", 19),
        ("star_2mass.ecsv, star_allwise.ecsv, svo_2MASS.ecsv, svo_WISE.ecsv", "2MASS and WISE magnitudes, filter zero points", 0.1)],
    "09": _EPSF + _CHANNELS + [
        ("sia_galaxy.ecsv", "list of DR1 images of the galaxy (IRSA SIA)", 0.3),
        ("stamps/galaxy/*.fits", "221 stamps of 11 x 11 pixels, one per image (~125 MB transferred)", 18),
        ("galaxy_sdss.ecsv", "SDSS redshift of the galaxy", 0.01)],
    "10": _STRIP + [("sdss_tile2195_galaxies.ecsv", "SDSS spectroscopic galaxies around cube tile 2195", 0.2)],
    "11": _STRIP,
    "12": _STRIP + _CHANNELS + [
        ("sdss_tile2195_galaxies.ecsv", "SDSS spectroscopic galaxies around cube tile 2195", 0.2),
        ("sdss_tile2195_sources.ecsv", "SDSS objects (r < 19.5) for the isolation test", 0.9),
        ("cube_2195_header.fits", "headers and channel table of cube tile 2195 (no pixels)", 0.1)],
    "examples": [
        # Level-2 spectral images (wide survey) and the services around them
        ("sia_star.ecsv", "list of DR1 images of the example star (IRSA SIA)", 0.3),
        ("sia_star_qr3.ecsv", "list of QR3 (Surveys 3-4) images of the same star (IRSA SIA)", 0.2),
        ("cutout_2025W25_2A_0442_2_D3.fits", "one IRSA cutout (0.1 deg) of a detector-3 image", 4.1),
        ("stamps/star/2025W25_2A_0442_2_D3.fits", "11x11-pixel stamp of the full image on S3 (byte-range read)", 0.1),
        ("l2_headers_2025W25_2A_0442_2_D3.json", "headers of all HDUs of the full image (no pixels)", 0.1),
        ("datalink_2025W25_2A_0442_2_D3.ecsv", "DataLink answer: the image and its calibration files", 0.1),
        # deep-field images
        ("tap_nep_counts.ecsv, tap_nep_d2.ecsv", "wide and deep images at the north ecliptic pole (TAP)", 0.8),
        ("datalink_<deep obs_id>_D2.ecsv, l2_headers_<deep obs_id>_D2.json", "one deep-field image: links and headers", 0.1),
        # archive metadata
        ("tap_coverage_dr1.ecsv", "number of DR1 images per 2x2 deg cell (TAP; footprint)", 0.4),
        ("tap_schema_spherex.ecsv, tap_dr1_cal.ecsv", "columns of the SPHEREx TAP tables; DR1 calibration list", 0.1),
        ("s3_list_*.json", "listings of the public S3 bucket (incl. all 12,288 cube tiles)", 1.5),
        # all-sky cube and HiPS
        ("sia_star_cube.ecsv", "SIA answer of the cube collection at the star (one tile)", 0.1),
        ("cube_2195_header.fits", "headers and channel table of cube tile 2195", 0.1),
        ("cube_2195_headers.json", "headers of all five HDUs of cube tile 2195", 0.1),
        ("cube_2195_planes32_rows0-511.fits", "one plane (1.59 um) of cube tile 2195: IMAGE and NHITS", 2.1),
        ("cube_2195_planes15-32-50_rows0-511.fits", "three planes of tile 2195: IMAGE, NHITS and FLAGS", 9.5),
        ("cube_2195_planesall_rows282-288.fits", "all 102 planes of 7 rows through the star: IMAGE, NHITS, FLAGS", 4.4),
        ("hips_properties.txt, hips_spectral_channels.ecsv, hips_Npix2195_32.png", "HiPS tree: description, frame table, one PNG tile", 0.1),
        # calibration products
        ("spectral_channels.fits", "spectral-channel calibration file", 4.2),
        ("spectral_wcs_patch_D3_2025W25_2A_0442_2.fits", "11x11 pixels of the per-pixel wavelength calibration (byte-range read)", 0.1),
        ("calib/sample_<product>_D3.fits", "every 34th row of 10 calibration images (gain, dark, dichroic, ...)", 6.0),
        ("calib/headers_epsf*_D3.json", "headers of the two detector-3 ePSF files", 0.1),
        ("calib/<official names>.ecsv/.yaml/.fits", "small calibration files in full (SIP, templates, crosstalk, zodi scaling, gain factors)", 0.2),
    ],
}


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
