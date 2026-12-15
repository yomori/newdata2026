"""Helper functions shared by the Roman tutorial notebooks and by download_data.py.

Only "plumbing" lives here: downloads with caching and retries, archive queries
whose results are saved to data/, and S3 listings. The science steps stay
visible in the notebooks. Because the notebooks and download_data.py call the
same functions, they use exactly the same file names in data/.
"""
import os
import time
import urllib.error
import urllib.request

import numpy as np

# Folder next to the notebooks where all downloads go (download_data.py --outdir changes it).
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
FORCE = False  # True = download again even if the file exists (download_data.py --force)

# Public (anonymous) Amazon S3 buckets used in these notebooks.
ROMAN_BUCKET = "stpubdata"               # STScI/MAST: real Roman data, prefix roman/public/
SIM_BUCKET = "nasa-irsa-simulations"     # IRSA: OpenUniverse2024 simulations


# ---------------------------------------------------------------------------
# General plumbing
# ---------------------------------------------------------------------------
def data_path(filename):
    """Return the path of a file inside data/ (and create data/ if needed)."""
    os.makedirs(DATA_DIR, exist_ok=True)
    return os.path.join(DATA_DIR, filename)


def have(filename):
    """True if data/filename already exists (and we are not forcing a new download)."""
    path = data_path(filename)
    return os.path.exists(path) and os.path.getsize(path) > 0 and not FORCE


def human_size(n_bytes):
    """Turn a number of bytes into a short string like '207.3 MB'."""
    for unit in ["B", "kB", "MB", "GB", "TB"]:
        if abs(n_bytes) < 1000:
            return f"{n_bytes:.1f} {unit}"
        n_bytes /= 1000
    return f"{n_bytes:.1f} PB"


def https_url(bucket, key):
    """HTTPS address of an object in a public S3 bucket (works in any browser)."""
    return f"https://{bucket}.s3.amazonaws.com/{key}"


def online(timeout=5):
    """True if the public S3 service answers (i.e. we have an internet connection)."""
    if os.environ.get("ROMAN_NOTEBOOKS_OFFLINE"):  # set this to test the offline behaviour
        return False
    try:
        urllib.request.urlopen(https_url(SIM_BUCKET, "openuniverse2024/roman/preview/RomanWAS/was.yaml"),
                               timeout=timeout).close()
        return True
    except Exception:  # noqa: BLE001
        return False


class PermanentError(RuntimeError):
    """An error that waiting will not fix (e.g. HTTP 401 'not authorised' or 404 'not found')."""


def retry(func, *args, n_tries=4, wait=15, what="request", **kwargs):
    """Call func(*args, **kwargs); if it fails, wait and try again.

    Archive services sometimes time out or return errors (e.g. HTTP 502).
    Trying again after a short pause usually fixes it. Errors that will not go
    away by waiting (e.g. HTTP 404 'file not found') are reported immediately.
    """
    for attempt in range(1, n_tries + 1):
        try:
            return func(*args, **kwargs)
        except PermanentError:
            raise
        except Exception as err:  # noqa: BLE001 (we really want to catch everything here)
            code = getattr(err, "code", None) if isinstance(err, urllib.error.HTTPError) else \
                getattr(getattr(err, "response", None), "status_code", None)  # urllib or requests
            permanent = code is not None and code < 500 and code != 429
            print(f"  {what} failed (attempt {attempt}/{n_tries}): {type(err).__name__}: {err}")
            if permanent:
                raise PermanentError(f"{what} failed with HTTP {code}: {getattr(err, 'url', '')}") from err
            if attempt == n_tries:
                raise RuntimeError(
                    f"{what} still failing after {n_tries} tries. Check your internet connection, or the "
                    "archive may be down: wait a few minutes and try again.") from err
            time.sleep(wait)


def download(url, filename):
    """Download url to data/filename, unless that file already exists. Returns the local path.

    The file is first written as '.part' and renamed at the end, so an
    interrupted download never looks like a finished one.
    """
    path = data_path(filename)
    if have(filename):
        print(f"already have {filename} ({human_size(os.path.getsize(path))})")
        return path

    def _get():
        tmp = path + ".part"
        with urllib.request.urlopen(url, timeout=120) as response, open(tmp, "wb") as out:
            while True:
                chunk = response.read(1 << 20)  # 1 MB at a time
                if not chunk:
                    break
                out.write(chunk)
        os.replace(tmp, path)

    t0 = time.time()
    retry(_get, what=f"download of {filename}")
    print(f"downloaded {filename} ({human_size(os.path.getsize(path))}) in {time.time() - t0:.0f} s")
    return path


def s3_list(bucket, prefix, max_items=1000, start_after=None):
    """List what is directly inside an S3 'folder' (prefix), anonymously.

    Returns a list of (name, size_in_bytes); sub-folders have size None and end in '/'.
    Uses the plain S3 web interface (ListObjectsV2), so it needs no extra packages.
    Some Roman folders hold hundreds of thousands of files, so at most
    `max_items` entries (S3 allows up to 1000 per request) are returned.
    `start_after` skips all names that sort before it (S3 lists names alphabetically).
    """
    import urllib.parse
    import xml.etree.ElementTree as ET

    params = {"list-type": "2", "prefix": prefix, "delimiter": "/", "max-keys": str(max_items)}
    if start_after:
        params["start-after"] = prefix + start_after
    url = f"https://{bucket}.s3.amazonaws.com/?" + urllib.parse.urlencode(params)
    text = retry(lambda: urllib.request.urlopen(url, timeout=60).read(), what="S3 listing")
    root = ET.fromstring(text)
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    out = []
    for p in root.findall("s3:CommonPrefixes/s3:Prefix", ns):
        out.append((p.text[len(prefix):], None))
    for c in root.findall("s3:Contents", ns):
        name = c.find("s3:Key", ns).text[len(prefix):]
        if name:  # skip the 'folder' placeholder object itself
            out.append((name, int(c.find("s3:Size", ns).text)))
    return out


# ---------------------------------------------------------------------------
# Real Roman data (MAST): the examples of download_data.py --examples
# ---------------------------------------------------------------------------
NGC1316 = (50.6738, -37.2082)  # RA, Dec (deg) of NGC 1316 = Fornax A, from NED


def mast_find_ngc1316_images(program=1060, band="F158"):
    """Level 2 detector images from `program` in `band` that contain the centre of NGC 1316.

    Runs a MAST query with astroquery (MastMissions, mission='roman') and sorts the
    result by the distance between the image centre and the galaxy. The result is
    saved in data/ so that the notebook also works offline afterwards.
    """
    from astropy.table import Table

    filename = f"mast_query_ngc1316_{program}_{band}_L2.ecsv"
    if have(filename):
        print(f"using the saved query result {filename} (delete it to query MAST again)")
        return Table.read(data_path(filename))

    import astropy.units as u
    from astropy.coordinates import SkyCoord
    from astroquery.mast import MastMissions

    roman = MastMissions(mission="roman")
    target = SkyCoord(*NGC1316, unit="deg")
    results = retry(roman.query_region, target, radius=0.5 * u.arcmin,
                    program=program, productLevel="2", optical_element=band,
                    select_cols=["fileSetName", "optical_element", "exposure_time", "detector", "ra", "dec",
                                 "visit_start_time", "program_title"],
                    what="MAST query")
    results = Table(results, masked=False)
    centres = SkyCoord(results["ra"], results["dec"], unit="deg")
    results["sep_arcmin"] = np.round(centres.separation(target).arcmin, 2)
    results.sort("sep_arcmin")
    results.write(data_path(filename), overwrite=True)
    print(f"MAST query done, result saved as {filename}")
    return results


def mast_product_list(dataset):
    """List of all files ('products') of one MAST dataset, saved in data/ for offline use."""
    from astropy.table import Table

    filename = f"mast_products_{dataset}.ecsv"
    if have(filename):
        print(f"using the saved product list {filename}")
        return Table.read(data_path(filename))

    from astroquery.mast import MastMissions

    products = retry(MastMissions(mission="roman").get_product_list, dataset, what="MAST product list")
    keep = ["filename", "file_suffix", "category", "type", "size", "access", "uri"]
    products = Table(products[keep], masked=False)
    products.write(data_path(filename), overwrite=True)
    return products


def roman_public_url(filename):
    """Address of a Roman L2/L3/L4 file in the public MAST bucket stpubdata.

    The bucket is organised as roman/public/<program>/<level>/<file>; this is also
    what astroquery's MastMissions.get_cloud_uri_map returns for these files.
    """
    program = int(filename[1:6])  # e.g. r0106001001... -> 1060 (also works for r01060_p_...)
    suffix = filename.rsplit("_", 1)[-1].split(".")[0]
    level = {"cal": "L2", "wcs": "L2", "preview": "L2", "thumb": "L2",
             "coadd": "L3", "asn": "L3", "cat": "L4", "segm": "L4"}[suffix]
    if filename[6] == "_" and suffix in ("preview", "thumb"):
        level = "L3"  # skycell names (r01049_p_...) keep their previews next to the L3 mosaic
    return https_url(ROMAN_BUCKET, f"roman/public/{program}/{level}/{filename}")


def get_roman_file(filename):
    """Download (once) one public Roman L2/L3/L4 file into data/ and return the local path."""
    return download(roman_public_url(filename), filename)


# ---------------------------------------------------------------------------
# OpenUniverse2024 (simulated Roman Wide Area Survey), notebooks 11-13 and --examples
# ---------------------------------------------------------------------------
OU_WAS = "openuniverse2024/roman/preview/RomanWAS"   # preview = central 20'x20', uncompressed FITS
OU_CATS = "openuniverse2024/roman/preview/roman_rubin_cats_v1.1.2_faint"
OU_EXPTIME = 139.8      # s, exposure time of every simulated WAS exposure (Roman_WAS_obseq_11_1_23.fits)
OU_COADD_PIX = 0.0390625  # arcsec, pixel size of the IMCOM coadds (CDELT in the header)
ROMAN_PIX = 0.11        # arcsec, native Roman WFI pixel


def ou_coadd_key(band, row, col):
    """S3 key of one OpenUniverse2024 preview coadd block, e.g. band='H158', row=17, col=17."""
    return f"{OU_WAS}/images/coadds/{band}/Row{row}/prod_{band[0]}_{col}_{row}_map.fits"


def get_ou_coadd_block(band, row, col):
    """Download (once) the science layer of one simulated coadd block and return the local path.

    Each remote file is ~490 MB because it holds 15 image layers plus extra maps.
    We read only layer 0 (the simulated science image, ~29 MB) with a byte-range
    ("section") read, and save it with its WCS and the INDATA table
    (list of input exposures) into data/.
    """
    from astropy.io import fits
    from astropy.wcs import WCS

    filename = f"ou2024_coadd_{band}_row{row}_col{col}.fits"
    path = data_path(filename)
    if have(filename):
        print(f"already have {filename}")
        return path

    url = f"s3://{SIM_BUCKET}/{ou_coadd_key(band, row, col)}"

    def _read():
        with fits.open(url, use_fsspec=True, fsspec_kwargs={"anon": True}) as hdul:
            sci = np.array(hdul[0].section[0, 0, :, :], dtype=np.float32)  # layer 0 only
            header = WCS(hdul[0].header).celestial.to_header()
            indata = fits.BinTableHDU(hdul["INDATA"].data, name="INDATA")
        return sci, header, indata

    t0 = time.time()
    sci, header, indata = retry(_read, what=f"read of coadd {band} row {row} col {col}")
    header["BUNIT"] = ("e/(0.11 arcsec)^2/exposure", "IRSA OpenUniverse2024 docs, layer 0")
    header["EXPTIME"] = (OU_EXPTIME, "s, one simulated WAS exposure")
    header["FILTER"] = band
    header["SRCFILE"] = ou_coadd_key(band, row, col)[-60:]
    fits.HDUList([fits.PrimaryHDU(sci, header=header), indata]).writeto(path, overwrite=True)
    print(f"saved {filename} ({human_size(os.path.getsize(path))}) in {time.time() - t0:.0f} s")
    return path


def get_ou_truth_file(band, obsid, sca):
    """Download (once) the truth list of objects drawn on one simulated exposure/detector."""
    name = f"Roman_WAS_index_{band}_{obsid}_{sca}.txt"
    return download(https_url(SIM_BUCKET, f"{OU_WAS}/truth/{band}/{obsid}/{name}"), name)


def ou_truth_for_block(coadd_path, n_files=2):
    """Truth table (stars + galaxies + transients) for the area of one coadd block.

    The coadd's INDATA table lists the input exposures (obsid) and detectors (sca).
    We download the truth files of the n_files detectors whose centres are closest
    to the block centre, keep objects that fall inside the block and remove duplicates.
    The x, y columns are replaced by pixel positions in the coadd block.
    """
    from astropy.io import fits
    from astropy.table import Table, unique, vstack
    from astropy.wcs import WCS

    with fits.open(coadd_path) as hdul:
        band = hdul[0].header["FILTER"]
        wcs = WCS(hdul[0].header)
        ny, nx = hdul[0].data.shape
        indata = Table(hdul["INDATA"].data)

    # Centres of all 18 detectors for every simulated pointing (row number = obsid).
    radec_path = download(https_url(SIM_BUCKET, f"{OU_WAS}/Roman_WAS_obseq_11_1_23_radec.fits"),
                          "Roman_WAS_obseq_11_1_23_radec.fits")
    sca_centres = Table.read(radec_path)
    ra0, dec0 = wcs.pixel_to_world_values(nx / 2, ny / 2)
    dist = []
    for obsid, sca in zip(indata["obsid"], indata["sca"]):
        ra = sca_centres["ra"][obsid][sca - 1]
        dec = sca_centres["dec"][obsid][sca - 1]
        dist.append(np.hypot((ra - ra0) * np.cos(np.radians(dec0)), dec - dec0))
    order = np.argsort(dist)[:n_files]

    tables = []
    for i in order:
        path = get_ou_truth_file(band, int(indata["obsid"][i]), int(indata["sca"][i]))
        t = Table.read(path, format="ascii.commented_header")
        x, y = wcs.world_to_pixel_values(t["ra"], t["dec"])
        inside = (x > -0.5) & (x < nx - 0.5) & (y > -0.5) & (y < ny - 0.5)
        tables.append(t[inside])
    truth = unique(vstack(tables), keys="object_id")
    truth["x"], truth["y"] = wcs.world_to_pixel_values(truth["ra"], truth["dec"])  # coadd pixels now
    return truth


def ou_bright_galaxy_photon_fluxes(coadd_path, n=8):
    """True photon fluxes (photons/s/cm^2) of the n brightest galaxies of a block, from the input catalogue.

    Reads only two columns of the needed part of galaxy_flux_10307.parquet (~11 MB
    transferred instead of 250 MB) and saves the small result in data/.
    Returns a table with object_id, flux (truth list, electrons per exposure) and photon_flux.
    """
    import fsspec
    import pyarrow.parquet as pq
    from astropy.io import fits
    from astropy.table import Table

    band = fits.getheader(coadd_path)["FILTER"]
    filename = os.path.basename(coadd_path).replace("ou2024_coadd_", "ou2024_galaxy_flux_check_").replace(".fits", ".ecsv")
    if have(filename):
        print(f"using the saved catalogue rows {filename}")
        return Table.read(data_path(filename))

    truth = ou_truth_for_block(coadd_path)
    galaxies = truth[truth["obj_type"] == "galaxy"]
    galaxies = galaxies[np.argsort(galaxies["flux"])[::-1][:n]]
    ids = [int(i) for i in galaxies["object_id"]]
    url = https_url(SIM_BUCKET, f"{OU_CATS}/galaxy_flux_10307.parquet")
    column = f"roman_flux_{band}"

    def _read():
        with fsspec.open(url, "rb", block_size=2**20) as f:
            return pq.read_table(f, columns=["galaxy_id", column], filters=[("galaxy_id", "in", ids)]).to_pandas()

    rows = retry(_read, what="read of galaxy_flux_10307.parquet")
    photon_flux = dict(zip(rows["galaxy_id"], rows[column]))
    out = Table({"object_id": galaxies["object_id"], "flux": galaxies["flux"],
                 "photon_flux": [photon_flux[i] for i in ids]})
    out["photon_flux"].unit = "photon / (s cm2)"
    out.write(data_path(filename), overwrite=True)
    print(f"saved {filename}")
    return out


RUBIN_PREVIEW_COADD = ("openuniverse2024/rubin/preview/u/descdm/preview_data_step3_2877_19_w_2024_12/20240403T150003Z/"
                       "deepCoadd_calexp/2877/19/{band}/deepCoadd_calexp_2877_19_{band}_DC2_u_descdm_"
                       "preview_data_step3_2877_19_w_2024_12_20240403T150003Z.fits")


def get_ou_rubin_cutout(coadd_path, band="i"):
    """Cut the part of the simulated Rubin coadd (tract 2877, patch 19) that covers a Roman coadd block.

    Only the needed pixels (~1 MB) are read from the ~230 MB remote file. The cutout
    is saved in data/ with its WCS. Rubin band: one of u, g, r, i, z, y.
    """
    from astropy.io import fits
    from astropy.wcs import WCS

    block = os.path.basename(coadd_path).rsplit("_", 2)  # [..., 'row17', 'col17.fits']
    filename = f"ou2024_rubin_{band}_cutout_{block[-2]}_{block[-1]}"
    path = data_path(filename)
    if have(filename):
        print(f"already have {filename}")
        return path

    with fits.open(coadd_path) as hdul:
        roman_wcs = WCS(hdul[0].header)
        ny, nx = hdul[0].data.shape

    def _read():
        url = f"s3://{SIM_BUCKET}/{RUBIN_PREVIEW_COADD.format(band=band)}"
        with fits.open(url, use_fsspec=True, fsspec_kwargs={"anon": True}) as hdul:
            rubin_wcs = WCS(hdul[1].header)  # extension 1 = IMAGE
            # pixel range of the Rubin image that covers the Roman block (plus a small margin)
            corner_ra, corner_dec = roman_wcs.pixel_to_world_values([0, nx, 0, nx], [0, 0, ny, ny])
            xr, yr = rubin_wcs.world_to_pixel_values(corner_ra, corner_dec)
            xa, xb = int(xr.min()) - 5, int(xr.max()) + 6
            ya, yb = int(yr.min()) - 5, int(yr.max()) + 6
            cut = np.array(hdul[1].section[ya:yb, xa:xb], dtype=np.float32)
            cut_wcs = rubin_wcs.slice((slice(ya, yb), slice(xa, xb)))
        return cut, cut_wcs

    cut, cut_wcs = retry(_read, what="read of the Rubin coadd")
    header = cut_wcs.to_header()
    header["FILTER"] = (band, "Rubin band")
    header["SRCFILE"] = "OpenUniverse2024 Rubin preview deepCoadd_calexp, tract 2877 patch 19"
    fits.PrimaryHDU(cut, header=header).writeto(path, overwrite=True)
    print(f"saved {filename} ({human_size(os.path.getsize(path))})")
    return path


# ---------------------------------------------------------------------------
# Real Roman data in the COSMOS field (program 1049 = recommended dataset G), notebooks 00-08
# ---------------------------------------------------------------------------
COSMOS_SKYCELL = "149p03x31y41"
# L3 skycell mosaics of the second execution (2026-11-12, CAR-198.2), one visit per filter, 4 x 60 s each
COSMOS_DATASETS = {"F062": "r01049_p_v02002001001002_149p03x31y41_f062",
                   "F158": "r01049_p_v02002001002001_149p03x31y41_f158"}
COSMOS_CENTRE = (150.24022, 2.27889)   # RA, Dec (deg) of the skycell centre (meta.wcsinfo of the mosaics)
COSMOS_RADIUS = 3.3 / 60               # deg; circle that contains the whole 4.6' x 4.6' skycell
CUTOUT_SIZE = 2400                     # pixels (0.055 arcsec each -> 2.2 arcmin)


def mast_find_cosmos_skycell(skycell=COSMOS_SKYCELL):
    """All Level 3 (skycell) datasets of program 1049 on one skycell, saved in data/ for offline use."""
    from astropy.table import Table

    filename = f"mast_query_cosmos_1049_skycell_{skycell}.ecsv"
    if have(filename):
        print(f"using the saved query result {filename} (delete it to query MAST again)")
        return Table.read(data_path(filename))

    from astroquery.mast import MastMissions

    results = retry(MastMissions(mission="roman").query_criteria, program=1049, dataset_category="skycell",
                    skycell_name=skycell,
                    select_cols=["fileSetName", "optical_element", "max_exposure_time", "time_mean",
                                 "ra", "dec", "skycell_name"],
                    what="MAST query")
    results = Table(results, masked=False)
    results.sort("fileSetName")
    results.write(data_path(filename), overwrite=True)
    print(f"MAST query done, result saved as {filename}")
    return results


def get_roman_l3_cutout(dataset, size=CUTOUT_SIZE):
    """Central size x size pixel cutout of a Roman L3 skycell mosaic, saved as a small FITS file.

    The mosaic file is ~500 MB. We open it lazily from the public bucket and read only the
    `data` array (~110 MB are transferred), cut out the centre and save it with a FITS WCS
    built from meta.wcsinfo (the skycell projection is a plain TAN projection).
    The header keywords X0, Y0 give the position of the cutout in the full mosaic, so that
    catalogue pixel positions (x_centroid, y_centroid) can be shifted onto the cutout.
    """
    from astropy.io import fits

    filename = f"{dataset}_coadd_cutout{size}.fits"
    path = data_path(filename)
    if have(filename):
        print(f"already have {filename}")
        return path

    import fsspec
    import roman_datamodels as rdm

    url = roman_public_url(f"{dataset}_coadd.asdf")

    def _read():
        with fsspec.open(url, "rb", block_size=4 * 2**20) as f:
            model = rdm.open(f)
            ny, nx = model.data.shape
            y0, x0 = (ny - size) // 2, (nx - size) // 2
            cut = np.array(model.data[y0:y0 + size, x0:x0 + size], dtype=np.float32)
            meta = model.meta
            info = dict(wcsinfo=dict(meta.wcsinfo), filter=meta.instrument.optical_element,
                        exptime=float(meta.coadd_info.max_exposure_time),
                        date=meta.coadd_info.time_mean.isot, x0=x0, y0=y0, nx=nx, ny=ny)
            # check our FITS WCS against the official gwcs at one pixel of the cutout
            info["gwcs_check"] = meta.wcs(x0 + 100.0, y0 + 200.0)
        return cut, info

    t0 = time.time()
    cut, info = retry(_read, what=f"read of {dataset}_coadd.asdf")
    w = info["wcsinfo"]
    scale = w["pixel_scale_ref"]
    rot = np.array(w["rotation_matrix"])
    header = fits.Header()
    header["CTYPE1"], header["CTYPE2"] = "RA---TAN", "DEC--TAN"
    header["CRVAL1"], header["CRVAL2"] = w["ra_ref"], w["dec_ref"]
    header["CRPIX1"] = w["x_ref"] - info["x0"] + 1  # FITS pixels start at 1
    header["CRPIX2"] = w["y_ref"] - info["y0"] + 1
    header["CD1_1"], header["CD1_2"] = scale * rot[0, 0], scale * rot[0, 1]
    header["CD2_1"], header["CD2_2"] = scale * rot[1, 0], scale * rot[1, 1]
    header["BUNIT"] = ("MJy/sr", "L3 mosaics are surface brightness")
    header["FILTER"] = info["filter"]
    header["EXPTIME"] = (info["exptime"], "s, maximum exposure time in the mosaic")
    header["OBSDATE"] = (info["date"], "mean time of the exposures")
    header["MOSAICNX"], header["MOSAICNY"] = (info["nx"], "full mosaic size (x)"), (info["ny"], "full mosaic size (y)")
    header["X0"] = (info["x0"], "cutout x=0 in full mosaic pixels")
    header["Y0"] = (info["y0"], "cutout y=0 in full mosaic pixels")
    header["PIXAR_SR"] = ((scale * np.pi / 180) ** 2, "pixel area in steradian")
    header["SRCFILE"] = dataset

    from astropy.wcs import WCS
    ra_check, dec_check = WCS(header).pixel_to_world_values(100.0, 200.0)
    diff_mas = 3.6e6 * np.hypot((ra_check - info["gwcs_check"][0]) * np.cos(np.radians(dec_check)),
                                dec_check - info["gwcs_check"][1])
    if diff_mas > 1:
        raise RuntimeError(f"FITS WCS differs from the gwcs by {diff_mas:.2f} mas")
    fits.PrimaryHDU(cut, header=header).writeto(path, overwrite=True)
    print(f"saved {filename} ({human_size(os.path.getsize(path))}) in {time.time() - t0:.0f} s "
          f"(FITS WCS agrees with the official gwcs to {diff_mas:.3f} mas)")
    return path


def query_gaia_dr3(ra=COSMOS_CENTRE[0], dec=COSMOS_CENTRE[1], radius=COSMOS_RADIUS, name="cosmos"):
    """Gaia DR3 sources in a circle (ESA Gaia archive), saved in data/ for offline use."""
    from astropy.table import Table

    filename = f"gaia_dr3_{name}.ecsv"
    if have(filename):
        print(f"using the saved Gaia DR3 query {filename}")
        return Table.read(data_path(filename))

    from astroquery.gaia import Gaia

    query = ("SELECT source_id, ra, dec, ra_error, dec_error, pmra, pmdec, parallax, ref_epoch, "
             "phot_g_mean_mag, phot_bp_mean_mag, phot_rp_mean_mag FROM gaiadr3.gaia_source "
             f"WHERE 1 = CONTAINS(POINT(ra, dec), CIRCLE({ra}, {dec}, {radius}))")
    table = retry(lambda: Gaia.launch_job(query).get_results(), what="Gaia archive query")
    table = Table(table, masked=True)
    table.write(data_path(filename), overwrite=True)
    print(f"Gaia DR3 query done: {len(table)} sources, saved as {filename}")
    return table


def query_ps1_dr2(ra=COSMOS_CENTRE[0], dec=COSMOS_CENTRE[1], radius=COSMOS_RADIUS, name="cosmos"):
    """Pan-STARRS1 DR2 mean-photometry objects in a circle (via MAST), saved in data/ for offline use."""
    import warnings
    from astropy.table import Table

    filename = f"ps1_dr2_{name}.ecsv"
    if have(filename):
        print(f"using the saved Pan-STARRS1 query {filename}")
        return Table.read(data_path(filename))

    import astropy.units as u
    from astropy.coordinates import SkyCoord
    from astroquery.mast import Catalogs

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # many empty proper-motion values -> harmless warnings
        table = retry(Catalogs.query_region, SkyCoord(ra, dec, unit="deg"), radius=radius * u.deg,
                      catalog="Panstarrs", data_release="dr2", table="mean", what="Pan-STARRS1 query")
    keep = ["objID", "raMean", "decMean", "nDetections", "qualityFlag"]
    for band in "griz":
        keep += [f"{band}MeanPSFMag", f"{band}MeanPSFMagErr", f"{band}MeanKronMag"]
    table = Table(table[keep], masked=True)
    table.write(data_path(filename), overwrite=True)
    print(f"Pan-STARRS1 query done: {len(table)} objects, saved as {filename}")
    return table


# ---------------------------------------------------------------------------
# download_data.py --examples: one small example of every product (added 2026-12-14)
# ---------------------------------------------------------------------------
MAST_SEARCH = "https://mast.stsci.edu/search"
NB00_EXPOSURE = "r0106001001001003001_0018"   # the NGC 1316 exposure (all 18 detectors share this prefix)
# L1 guide-window and FACE files of that exposure (MAST lists them in the WFI02 detector dataset)
NB00_GW = "r0106001001001003001_9_wfi02_f158_gw.asdf"
NB00_FACE = "r0106001001001003001_9_f158_face.asdf"
NB00_SKYCELL = COSMOS_DATASETS["F158"]        # L3/L4 skycell example (the mosaic of notebooks 00-08)
OU_TRUTH_EXPOSURE = ("H158", 13907, 2)        # simulated exposure used as the single-exposure example
OU_CATALOGS = ["galaxy", "galaxy_flux", "pointsource", "pointsource_flux", "snana"]


def mast_signed_url(filename, mission="roman"):
    """Temporary (about 5 minutes) S3 address of a Roman file, issued by MAST without login.

    MAST answers a 'retrieve_product' request with a redirect to a presigned S3 URL.
    This is the only anonymous way into the buckets that hold L1 files and the
    Coronagraph products (they cannot be listed or read directly).
    """
    import requests

    url = f"{MAST_SEARCH}/{mission}/api/v0.1/retrieve_product?product_name={filename}"

    def _get():
        response = requests.get(url, allow_redirects=False, timeout=60)
        if response.status_code not in (301, 302, 303, 307, 308):
            response.raise_for_status()
            raise RuntimeError(f"MAST did not redirect (HTTP {response.status_code})")
        return response.headers["Location"]

    return retry(_get, what=f"MAST address request for {filename}")


def read_bytes(url, start, stop):
    """Bytes start..stop-1 of a remote file (an HTTP 'range request')."""
    import requests

    def _get():
        response = requests.get(url, headers={"Range": f"bytes={start}-{stop - 1}"}, timeout=120)
        response.raise_for_status()
        return response.content

    return retry(_get, what="range request")


def download_mast(filename, mission="roman"):
    """Download (once) a whole file through MAST into data/ (works for every public Roman file)."""
    import requests

    path = data_path(filename)
    if have(filename):
        print(f"already have {filename} ({human_size(os.path.getsize(path))})")
        return path

    def _get():
        tmp = path + ".part"
        with requests.get(mast_signed_url(filename, mission), stream=True, timeout=120) as response:
            response.raise_for_status()
            with open(tmp, "wb") as out:
                for chunk in response.iter_content(1 << 20):
                    out.write(chunk)
        os.replace(tmp, path)

    t0 = time.time()
    retry(_get, what=f"download of {filename}")
    print(f"downloaded {filename} ({human_size(os.path.getsize(path))}) in {time.time() - t0:.0f} s")
    return path


def _asdf_tree_bytes(url, step=1 << 18):
    """Read the start of a remote ASDF file until the first binary block: the text tree only."""
    head = b""
    while True:
        head += read_bytes(url, len(head), len(head) + step)
        pos = head.find(b"\xd3BLK")  # 'magic' bytes that start every binary block
        if pos >= 0:
            return head, pos
        if len(head) > 50 * step:
            raise RuntimeError("no binary block found in the first 13 MB")


def get_asdf_header(filename, url=None):
    """Save only the text part (metadata tree) of a big ASDF file as data/<name>_header.asdf.

    The tree (a few kB to a few hundred kB) lists every array with its shape and type,
    so we can study a 500 MB file without downloading it. `url` defaults to the public
    bucket; L1 files need a MAST-signed address (see get_l1_uncal_sample).
    """
    out = filename.replace(".asdf", "_header.asdf")
    if have(out):
        print(f"already have {out}")
        return data_path(out)
    head, pos = _asdf_tree_bytes(url or roman_public_url(filename))
    with open(data_path(out), "wb") as f:
        f.write(head[:pos])
    print(f"saved {out} ({human_size(pos)}: the metadata tree only)")
    return data_path(out)


def get_l1_uncal_sample(dataset):
    """Metadata tree + first 512 rows of the first resultant of a Level 1 ramp file.

    The _uncal file (~550 MB) sits in a non-public bucket, so we ask MAST for a temporary
    address. Its 'data' array (resultants x 4096 x 4096 uint16) is stored in lz4-compressed
    chunks of 4 MiB; the first chunk holds rows 0-511 of resultant 0 (~4 MB transferred).
    Returns (header_path, rows_path); rows are saved as a small FITS file.
    """
    import struct

    from astropy.io import fits

    header_name = f"{dataset}_uncal_header.asdf"
    rows_name = f"{dataset}_uncal_first512rows.fits"
    if have(header_name) and have(rows_name):
        print(f"already have {header_name} and {rows_name}")
        return data_path(header_name), data_path(rows_name)

    import asdf
    import lz4.block

    url = mast_signed_url(f"{dataset}_uncal.asdf")
    head, pos = _asdf_tree_bytes(url, step=1 << 16)
    with open(data_path(header_name), "wb") as f:
        f.write(head[:pos])
    with asdf.open(data_path(header_name), lazy_load=True) as af:
        shape = af.tree["roman"]["data"].shape
        nres = int(af.tree["roman"]["meta"]["exposure"]["nresultants"])
    header_size = struct.unpack(">H", head[pos + 4:pos + 6])[0]
    compression, data_size = struct.unpack(">4sQQQ", head[pos + 10:pos + 38])[0::3]
    if compression[:3] != b"lz4" or data_size != np.prod(shape) * 2:
        raise RuntimeError("the first block is not the lz4-compressed science ramp")
    start = pos + 6 + header_size
    if start + 4 > len(head):
        head += read_bytes(url, len(head), start + 4)
    nbytes = struct.unpack(">I", head[start:start + 4])[0]
    rows = np.frombuffer(lz4.block.decompress(read_bytes(url, start + 4, start + 4 + nbytes)),
                         dtype="<u2").reshape(-1, shape[2])
    hdr = fits.Header()
    hdr["BUNIT"] = ("DN", "raw counts, first resultant")
    hdr["SRCFILE"] = f"{dataset}_uncal.asdf"
    hdr["NRESULT"] = (shape[0], "planes in the full data array")
    hdr["NRESMETA"] = (nres, "meta.exposure.nresultants")
    hdr["ROWS"] = (f"0-{rows.shape[0] - 1}", "rows of resultant 0 stored here (0-indexed)")
    fits.PrimaryHDU(rows, header=hdr).writeto(data_path(rows_name), overwrite=True)
    print(f"saved {header_name} ({human_size(pos)}) and {rows_name} "
          f"({rows.shape[0]} x {rows.shape[1]} pixels, {human_size(nbytes)} transferred)")
    return data_path(header_name), data_path(rows_name)


def get_asdf_array(filename, array, out_name):
    """Read ONE array of a remote Roman ASDF file and save it lz4-compressed in data/out_name.

    Each array is a separate compressed block, so arrays that compress well (segmentation
    labels, context bit masks: ~1 MB) are cheap to read even from 100 MB files.
    """
    if have(out_name):
        print(f"already have {out_name}")
        return data_path(out_name)

    import asdf
    import fsspec
    import roman_datamodels as rdm

    def _read():
        with fsspec.open(roman_public_url(filename), "rb", block_size=2**20) as f:
            model = rdm.open(f)  # keep a reference: the arrays are read only while the model is open
            values = np.array(getattr(model, array))
            model.close()
            return values

    t0 = time.time()
    values = retry(_read, what=f"read of {filename}:{array}")
    asdf.AsdfFile({"source_file": filename, "array": array, "data": values}).write_to(
        data_path(out_name), all_array_compression="lz4")
    print(f"saved {out_name} ({human_size(os.path.getsize(data_path(out_name)))}) in {time.time() - t0:.0f} s")
    return data_path(out_name)


def _mast_cached(filename, query, what):
    """Run a MAST query once and keep the result as data/filename (ECSV)."""
    from astropy.table import Table

    if have(filename):
        print(f"using the saved query result {filename}")
        return Table.read(data_path(filename))
    table = Table(retry(query, what=what), masked=False)
    table.write(data_path(filename), overwrite=True)
    print(f"MAST query done, result saved as {filename}")
    return table


def mast_exposure_footprints(exposure=NB00_EXPOSURE):
    """Outlines (s_region) of the 18 detector images of one exposure (MAST, Detector datasets)."""
    from astroquery.mast import MastMissions

    return _mast_cached(
        f"mast_footprints_{exposure}.ecsv",
        lambda: MastMissions(mission="roman").query_criteria(
            fileSetName=f"{exposure}_wfi*", limit=50,
            select_cols=["fileSetName", "detector", "optical_element", "ra", "dec", "s_region"]),
        "MAST footprint query")


def mast_skycells_near_ngc1316(program=1060, band="F158", radius_arcmin=20):
    """Skycell (L3) datasets of `program` in `band` within radius_arcmin of NGC 1316, with outlines."""
    import astropy.units as u
    from astropy.coordinates import SkyCoord
    from astroquery.mast import MastMissions

    return _mast_cached(
        f"mast_query_ngc1316_{program}_skycells_{band}.ecsv",
        lambda: MastMissions(mission="roman").query_criteria(
            coordinates=SkyCoord(*NGC1316, unit="deg"), radius=radius_arcmin * u.arcmin,
            program=program, fileSetName=f"r0{program}_p_*{band.lower()}", limit=1000,
            select_cols=["fileSetName", "skycell_name", "optical_element", "ra", "dec", "s_region"]),
        "MAST skycell query")


def mast_find_spectral_examples(programs=(1061, 1088), detector="WFI02"):
    """Level 2 grism and prism (slitless spectroscopy) detector images from recommended programs."""
    from astroquery.mast import MastMissions

    table = _mast_cached(
        "mast_query_spectral_L2_examples.ecsv",
        lambda: MastMissions(mission="roman").query_criteria(
            program=list(programs), exposure_type="WFI_SPECTRAL", detector=detector, productLevel="2", limit=500,
            select_cols=["fileSetName", "program", "program_title", "optical_element", "exposure_time",
                         "visit_start_time", "ra", "dec"]),
        "MAST spectroscopy query")
    table.sort("fileSetName")
    return table


def mast_find_cgi_example(target="bet Car"):
    """Coronagraph (CGI) datasets of `target` that already contain Level 3 files."""
    from astroquery.mast import MastMissions

    table = _mast_cached(
        "mast_query_cgi_L3_examples.ecsv",
        lambda: MastMissions(mission="roman_cgi").query_criteria(
            target_name=target, productLevel="3", limit=500,
            select_cols=["fileSetName", "productLevel", "program", "target_name", "optical_element",
                         "exposure_time", "ftimeutc", "arrtype", "emgain_a"]),
        "MAST coronagraph query")
    table.sort("fileSetName")
    return table


def mast_cgi_product_list(dataset):
    """Files of one Coronagraph dataset (saved in data/)."""
    from astroquery.mast import MastMissions

    def _query():
        p = MastMissions(mission="roman_cgi").get_product_list(dataset)
        return p[["filename", "file_suffix", "size", "access"]]

    return _mast_cached(f"mast_products_{dataset}.ecsv", _query, "MAST product list")


def get_ou_exposure_image(band, obsid, sca, kind="simple_model", survey="WAS"):
    """Download (once) one simulated single-detector exposure (.fits.gz, ~25-40 MB; gzip cannot be cut)."""
    name = f"Roman_{survey}_{kind}_{band}_{obsid}_{sca}.fits.gz"
    folder = OU_WAS if survey == "WAS" else OU_WAS.replace("RomanWAS", "RomanTDS")
    return download(https_url(SIM_BUCKET, f"{folder}/images/{kind}/{band}/{obsid}/{name}"), name)


def get_ou_obseq():
    """Download (once) the table of all simulated WAS pointings (time, exposure time, centre, angle, filter)."""
    return download(https_url(SIM_BUCKET, f"{OU_WAS}/Roman_WAS_obseq_11_1_23.fits"), "Roman_WAS_obseq_11_1_23.fits")


def get_ou_input_catalog(name="pointsource"):
    """Download (once) one of the small input truth catalogues (pointsource: 2 MB)."""
    filename = f"{name}_10307.parquet"
    return download(https_url(SIM_BUCKET, f"{OU_CATS}/{filename}"), filename)


def ou_catalog_schemas():
    """Rows and columns of the five input-catalogue Parquet files, read from their footers only (~kB each).

    Saved as data/ou2024_catalog_schemas.json for offline use.
    """
    import json

    filename = "ou2024_catalog_schemas.json"
    if have(filename):
        print(f"using the saved schema list {filename}")
        with open(data_path(filename)) as f:
            return json.load(f)

    import fsspec
    import pyarrow.parquet as pq

    def _read(name):
        with fsspec.open(https_url(SIM_BUCKET, f"{OU_CATS}/{name}_10307.parquet"), "rb", block_size=2**16) as f:
            pf = pq.ParquetFile(f)
            return {"rows": pf.metadata.num_rows,
                    "columns": {field.name: str(field.type) for field in pf.schema_arrow}}

    out = {name: retry(_read, name, what=f"footer read of {name}_10307.parquet") for name in OU_CATALOGS}
    with open(data_path(filename), "w") as f:
        json.dump(out, f, indent=1)
    print(f"saved {filename}")
    return out


# ---- small tools that turn official metadata into readable tables ----------
def parse_roman_filename(name):
    """Split a Roman file name into its parts (see DATA.md, 'File names')."""
    import re

    detector = re.match(r"r(\d{5})(\d{2})(\d{3})(\d{3})(\d{3})(\d{3})_(\d{4})_wfi(\d{2})_([a-z0-9]+)_(\w+?)\.(\w+)$", name)
    guide = re.match(r"r(\d{5})(\d{2})(\d{3})(\d{3})(\d{3})(\d{3})_(\d)_(?:wfi(\d{2})_)?([a-z0-9]+)_(gw|face)\.asdf$", name)
    skycell = re.match(r"r(\d{5})_([a-z0-9-]+)_(\w+?)_((\d{1,3})([pm])(\d{1,2})x(\d+)y(\d+))_([a-z0-9]+)_(\w+?)\.(\w+)$", name)
    cgi = re.match(r"cgi_(\d{5})(\d{2})(\d{3})(\d{3})(\d{3})(\d{3})_(\d{8}t\d{7})_(\w+?)_?\.fits$", name)
    if detector:
        g = detector.groups()
        return dict(kind="detector (L1/L2/L4)", program=g[0], execution_plan=g[1], pass_=g[2], segment=g[3],
                    observation=g[4], visit=g[5], exposure=g[6], detector=f"WFI{g[7]}", optical_element=g[8],
                    suffix=g[9], extension=g[10])
    if guide:
        g = guide.groups()
        return dict(kind="guide window / FACE (L1)", program=g[0], execution_plan=g[1], pass_=g[2], segment=g[3],
                    observation=g[4], visit=g[5], acquisition=g[6], detector=f"WFI{g[7]}" if g[7] else "all",
                    optical_element=g[8], suffix=g[9], extension="asdf")
    if skycell:
        g = skycell.groups()
        sign = "+" if g[5] == "p" else "-"
        return dict(kind="skycell (L3/L4)", program=g[0], prompt_or_release=g[1], subset=g[2], skycell=g[3],
                    projection_centre=f"RA {g[4]} deg, Dec {sign}{g[6]} deg", skycell_xy=(int(g[7]), int(g[8])),
                    optical_element=g[9], suffix=g[10], extension=g[11])
    if cgi:
        g = cgi.groups()
        return dict(kind="coronagraph (CGI)", program=g[0], execution_plan=g[1], pass_=g[2], segment=g[3],
                    observation=g[4], visit=g[5], readout_time_utc=g[6], level=g[7].upper(), extension="fits")
    raise ValueError(f"not a Roman file name pattern known here: {name}")


def dq_flags():
    """Table of the pixel data-quality bits, with the one-line meanings written in roman_datamodels.dqflags."""
    import ast
    import inspect

    import pandas as pd
    import roman_datamodels.dqflags as dqflags

    tree = ast.parse(inspect.getsource(dqflags))
    meaning = {}
    for cls in (n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "pixel"):
        body = cls.body
        for i, node in enumerate(body[:-1]):
            nxt = body[i + 1]
            if isinstance(node, ast.Assign) and isinstance(nxt, ast.Expr) and isinstance(nxt.value, ast.Constant):
                meaning[node.targets[0].id] = nxt.value.value.strip()
    rows = [(f.name, int(f.value), f.bit_number, meaning.get(f.name, "")) for f in dqflags.pixel if f.value]
    return pd.DataFrame(rows, columns=["name", "value", "bit", "meaning"]).set_index("name")


def array_table(node):
    """Arrays inside a Roman datamodel (or ASDF tree): shape, type and the title/unit from the official schema.

    Only the metadata are used, so nothing is downloaded.
    """
    import asdf.schema
    import pandas as pd

    tag = getattr(node, "tag", None) or getattr(getattr(node, "_instance", None), "_tag", None) or ""
    props = {}
    if tag:
        try:
            props = asdf.schema.load_schema(tag.replace("/tags/", "/schemas/"))["properties"]
        except Exception:  # noqa: BLE001 - schema not available: show shapes only
            props = {}
    rows = []
    for key in node.keys():
        value = node[key]
        if hasattr(value, "shape") and hasattr(value, "dtype"):
            info = props.get(key, {})
            unit = info.get("unit", "")
            rows.append((key, str(tuple(value.shape)), str(value.dtype),
                         ", ".join(unit) if isinstance(unit, list) else unit, info.get("title", "")))
    return pd.DataFrame(rows, columns=["array", "shape", "dtype", "unit (schema)", "title (schema)"]).set_index("array")


def catalog_columns(path, columns=None):
    """Unit and description of catalogue columns, read from the Parquet file's own metadata."""
    import pandas as pd
    from astropy.table import Table

    t = Table.read(path, format="parquet")
    names = columns or t.colnames
    return pd.DataFrame({"unit": [str(t[c].unit or "") for c in names],
                         "description": [t[c].description or "" for c in names]}, index=names)


# ---------------------------------------------------------------------------
# Short-cuts used by the notebooks (they hide file names and units plumbing)
# ---------------------------------------------------------------------------
OU_BLOCK = ("H158", 17, 17)            # band, row, col of the simulated coadd block of notebooks 11-13
NB00_COADD = OU_BLOCK                  # (old name, kept for DATA.md examples)
OU_PIXEL_FACTOR = (OU_COADD_PIX / ROMAN_PIX) ** 2   # coadd pixel sum -> electrons per exposure


def cosmos_catalog_path(band="F158"):
    """Local path of the real L4 skycell catalogue of COSMOS in `band` (F062 or F158); downloaded once."""
    return get_roman_file(f"{COSMOS_DATASETS[band]}_cat.parquet")


def load_cosmos_catalog(band="F158"):
    """Real Roman L4 source catalogue of the COSMOS skycell, as a pandas table (one row per source)."""
    import pandas as pd

    return pd.read_parquet(cosmos_catalog_path(band))


def load_cosmos_image(band="F158"):
    """Central 2.2' x 2.2' cutout of the real L3 mosaic of COSMOS in `band`.

    Returns (image, header): the image in MJy/sr (surface brightness) and a FITS header with the
    WCS, the cutout origin in the full mosaic (X0, Y0), the pixel solid angle (PIXAR_SR, steradian)
    and the observing date (OBSDATE).
    """
    from astropy.io import fits

    image, header = fits.getdata(get_roman_l3_cutout(COSMOS_DATASETS[band]), header=True)
    return image.astype(np.float64), header


def load_ou_block(band="H158", row=17, col=17):
    """Simulated OpenUniverse2024 coadd block and the truth table of the objects inside it.

    image: electrons per (0.11 arcsec)^2 per 139.8 s exposure, on 0.039 arcsec pixels
    (float64, as sep needs). truth: one row per simulated object; x, y = pixel position
    in the block, flux = expected electrons in one exposure, obj_type = galaxy/star/transient.
    """
    from astropy.io import fits

    path = get_ou_coadd_block(band, row, col)
    image = fits.getdata(path).astype(np.float64)
    truth = ou_truth_for_block(path)
    return image, truth


def ou_abmag(electrons, band="H158"):
    """AB magnitude of a simulated source that gives `electrons` in one 139.8 s exposure.

    GalSim's zero point is the AB magnitude of 1 photon/s/cm^2; one exposure collects
    exposure time x collecting area (cm^2) times that.
    """
    import galsim.roman

    zp = galsim.roman.getBandpasses(AB_zeropoint=True)[band].zeropoint
    zp_electrons = zp + 2.5 * np.log10(OU_EXPTIME * galsim.roman.collecting_area)
    with np.errstate(divide="ignore", invalid="ignore"):
        return zp_electrons - 2.5 * np.log10(np.asarray(electrons, dtype=float))


def ou_coadd_abmag(pixel_sum, band="H158"):
    """AB magnitude from a sum of coadd pixel values (their unit refers to 0.11 arcsec pixels)."""
    return ou_abmag(np.asarray(pixel_sum, dtype=float) * OU_PIXEL_FACTOR, band)


def smoothing_kernel(fwhm_arcsec=0.23, pixel=OU_COADD_PIX):
    """15 x 15 pixel Gaussian, used by sep.extract to smooth the image before detection."""
    sigma = fwhm_arcsec / 2.355 / pixel
    y, x = np.mgrid[-7:8, -7:8]
    return np.exp(-0.5 * (x**2 + y**2) / sigma**2)


def ou_detect(image, thresh=2.0):
    """The source detection of notebook 12 in one call: returns (sep objects, background-subtracted image)."""
    import sep

    background = sep.Background(image, bw=512, bh=512)
    image_sub = image - background.back()
    objects = sep.extract(image_sub, thresh=thresh, err=background.globalrms, minarea=25,
                          filter_kernel=smoothing_kernel(), deblend_cont=0.002)
    return objects, image_sub


def nearest_truth(objects, truth):
    """For each detection: index of the nearest true object and its distance in arcsec."""
    from scipy.spatial import cKDTree

    tree = cKDTree(np.column_stack([truth["x"], truth["y"]]))
    distance, index = tree.query(np.column_stack([objects["x"], objects["y"]]))
    return index, distance * OU_COADD_PIX


# ---------------------------------------------------------------------------
# What download_data.py fetches
# ---------------------------------------------------------------------------
def fetch_cosmos(bands=("F158", "F062")):
    """Real COSMOS catalogues and mosaic cutouts (notebooks 00-08)."""
    paths = []
    for band in bands:
        paths.append(cosmos_catalog_path(band))
        paths.append(get_roman_l3_cutout(COSMOS_DATASETS[band]))
    return paths


def fetch_ou_block():
    """Simulated coadd block and the truth lists that cover it (notebooks 11-13)."""
    path = get_ou_coadd_block(*OU_BLOCK)
    ou_truth_for_block(path)
    return [path]


def fetch_examples(full_l2_file=True):
    """One small example of every product described in DATA.md (download_data.py --examples).

    With full_l2_file=False the 215 MB L2 image is skipped.
    """
    paths = []
    # real Roman data: queries
    results = mast_find_ngc1316_images()
    paths.append(data_path("mast_query_ngc1316_1060_F158_L2.ecsv"))
    dataset = results["fileSetName"][0]
    mast_product_list(dataset)
    paths.append(data_path(f"mast_products_{dataset}.ecsv"))
    mast_exposure_footprints()
    mast_skycells_near_ngc1316()
    # L1: ramp (tree + first rows), guide window, FACE
    paths.extend(get_l1_uncal_sample(dataset))
    paths.append(download_mast(NB00_GW))
    paths.append(download_mast(NB00_FACE))
    # L2: calibrated image (optional full file), its WCS file and thumbnail
    if full_l2_file:
        paths.append(get_roman_file(f"{dataset}_cal.asdf"))
    paths.append(get_roman_file(f"{dataset}_wcs.asdf"))
    paths.append(get_roman_file(f"{dataset}_thumb.png"))
    # L4 detector products: catalogue and segmentation labels
    paths.append(get_roman_file(f"{dataset}_cat.parquet"))
    paths.append(get_asdf_array(f"{dataset}_segm.asdf", "data", f"{dataset}_segm_labels.asdf"))
    # L3 skycell products and their L4 catalogue (the COSMOS mosaic of notebooks 00-08)
    paths.append(get_roman_l3_cutout(NB00_SKYCELL))
    paths.append(get_asdf_header(f"{NB00_SKYCELL}_coadd.asdf"))
    paths.append(get_asdf_array(f"{NB00_SKYCELL}_coadd.asdf", "context", f"{NB00_SKYCELL}_coadd_context.asdf"))
    paths.append(get_roman_file(f"{NB00_SKYCELL}_asn.json"))
    paths.append(get_roman_file(f"{NB00_SKYCELL}_cat.parquet"))
    # spectroscopy (grism, prism) and the Coronagraph
    spectra = mast_find_spectral_examples()
    for element in ("GRISM", "PRISM"):
        name = spectra["fileSetName"][spectra["optical_element"] == element][0]
        paths.append(get_roman_file(f"{name}_thumb.png"))
    grism = spectra["fileSetName"][spectra["optical_element"] == "GRISM"][0]
    paths.append(get_asdf_header(f"{grism}_cal.asdf"))
    cgi = mast_find_cgi_example()["fileSetName"][0]
    files = mast_cgi_product_list(cgi)
    # (the L3 files are listed as PUBLIC but MAST answers HTTP 401 without login, so we take L2b)
    paths.append(download_mast(files["filename"][files["file_suffix"] == "_l2b"][0], mission="roman_cgi"))
    # OpenUniverse2024 simulation
    coadd = get_ou_coadd_block(*NB00_COADD)
    paths.append(coadd)
    ou_truth_for_block(coadd)
    paths.append(get_ou_exposure_image(*OU_TRUTH_EXPOSURE))
    paths.append(get_ou_truth_file(*OU_TRUTH_EXPOSURE))
    paths.append(get_ou_obseq())
    paths.append(get_ou_input_catalog("pointsource"))
    ou_catalog_schemas()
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
