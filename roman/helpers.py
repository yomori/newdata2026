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


def retry(func, *args, n_tries=4, wait=15, what="request", **kwargs):
    """Call func(*args, **kwargs); if it fails, wait and try again.

    Archive services sometimes time out or return errors (e.g. HTTP 502).
    Trying again after a short pause usually fixes it. Errors that will not go
    away by waiting (e.g. HTTP 404 'file not found') are reported immediately.
    """
    for attempt in range(1, n_tries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as err:  # noqa: BLE001 (we really want to catch everything here)
            permanent = isinstance(err, urllib.error.HTTPError) and err.code < 500 and err.code != 429
            print(f"  {what} failed (attempt {attempt}/{n_tries}): {type(err).__name__}: {err}")
            if permanent:
                raise RuntimeError(f"{what} failed with HTTP {err.code}: {getattr(err, 'url', '')}") from err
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
# Real Roman data (MAST), notebook 00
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
             "coadd": "L3", "cat": "L4", "segm": "L4"}[suffix]
    return https_url(ROMAN_BUCKET, f"roman/public/{program}/{level}/{filename}")


def get_roman_file(filename):
    """Download (once) one public Roman L2/L3/L4 file into data/ and return the local path."""
    return download(roman_public_url(filename), filename)


# ---------------------------------------------------------------------------
# OpenUniverse2024 (simulated Roman Wide Area Survey), notebooks 00 and 01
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
# Real Roman data in the COSMOS field (program 1049 = recommended dataset G), notebook 01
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
# What each notebook needs (used by download_data.py)
# ---------------------------------------------------------------------------
NB00_COADD = ("H158", 17, 17)          # band, row, col of the simulated block shown in notebook 00
NB02_BANDS = ["Y106", "J129", "H158"]  # notebook 02
NB02_BLOCK = (17, 17)                  # row, col


def fetch_notebook00(full_l2_file=True):
    """All files notebook 00 reads. With full_l2_file=False the 215 MB L2 image is not downloaded
    (the notebook then streams the parts it needs from the cloud)."""
    paths = []
    results = mast_find_ngc1316_images()
    paths.append(data_path("mast_query_ngc1316_1060_F158_L2.ecsv"))
    dataset = results["fileSetName"][0]
    mast_product_list(dataset)
    paths.append(data_path(f"mast_products_{dataset}.ecsv"))
    paths.append(get_roman_file(f"{dataset}_cat.parquet"))
    if full_l2_file:
        paths.append(get_roman_file(f"{dataset}_cal.asdf"))
    coadd = get_ou_coadd_block(*NB00_COADD)
    paths.append(coadd)
    ou_truth_for_block(coadd)
    return paths


def fetch_notebook02():
    """All files notebook 02 (OpenUniverse2024 simulation vs truth) reads."""
    paths = []
    for band in NB02_BANDS:
        coadd = get_ou_coadd_block(band, *NB02_BLOCK)
        paths.append(coadd)
        ou_truth_for_block(coadd)
    h158 = data_path(f"ou2024_coadd_H158_row{NB02_BLOCK[0]}_col{NB02_BLOCK[1]}.fits")
    ou_bright_galaxy_photon_fluxes(h158)
    paths.append(get_ou_rubin_cutout(h158, band="i"))
    return paths


def fetch_notebook01():
    """All files notebook 01 (real COSMOS commissioning data) reads."""
    paths = []
    mast_find_cosmos_skycell()
    paths.append(data_path(f"mast_query_cosmos_1049_skycell_{COSMOS_SKYCELL}.ecsv"))
    for band, dataset in COSMOS_DATASETS.items():
        paths.append(get_roman_file(f"{dataset}_cat.parquet"))
        paths.append(get_roman_l3_cutout(dataset))
    query_gaia_dr3()
    query_ps1_dr2()
    return paths
