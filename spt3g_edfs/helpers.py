"""Public SPT-3G EDF-S downloads from NASA LAMBDA, cached next to the notebooks.

Three kinds of download share the same retry logic:

* ``fetch(key)``          a whole file from ``PRODUCTS``;
* ``fetch_headers(name)`` only the FITS headers at the start of any released file;
* ``fetch_strip(key)``    a block of image rows from ``STRIPS``, streamed from the start of a
                          large gzipped map and saved as a small FITS file with a correct WCS.

``download_data.py`` and the notebooks call the same functions, so the file names agree.
"""
from math import prod
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
import zlib

import numpy as np
import requests

DATA_DIR = Path(__file__).resolve().parent / "data"
BASE = "https://lambda.gsfc.nasa.gov/data/suborbital/SPT/spt_3g_euclid/"
MIRROR = "https://pole.uchicago.edu/public/data/edfs25/"  # SPT release page, same files

# Every file in the release: product type and size in bytes reported by the LAMBDA server
# (HTTP Content-Length, checked 2026-12-14). The SPT mirror reported the same sizes.
RELEASE = {
    "coadd_map_SFL_95GHz.fits.gz": ("Temperature map", 35495219),
    "coadd_map_SFL_150GHz.fits.gz": ("Temperature map", 35616936),
    "coadd_map_SFL_220GHz.fits.gz": ("Temperature map", 35753149),
    "coadd_map_ZEA_95GHz.fits.gz": ("Temperature map", 36790327),
    "coadd_map_ZEA_150GHz.fits.gz": ("Temperature map", 37177562),
    "coadd_map_ZEA_220GHz.fits.gz": ("Temperature map", 37376348),
    "bright_source_thumbnail_maps.fits.gz": ("Bright-source thumbnails", 6675347),
    "apod_mask_SFL_95GHz.fits.gz": ("Apodization mask", 7599504),
    "apod_mask_SFL_150GHz.fits.gz": ("Apodization mask", 7650767),
    "apod_mask_SFL_220GHz.fits.gz": ("Apodization mask", 7683535),
    "apod_mask_ZEA_95GHz.fits.gz": ("Apodization mask", 23358414),
    "apod_mask_ZEA_150GHz.fits.gz": ("Apodization mask", 23969704),
    "apod_mask_ZEA_220GHz.fits.gz": ("Apodization mask", 24099696),
    "pixel_mask_cluster_catalog_SFL.fits.gz": ("Pixel mask", 133866),
    "pixel_mask_emissive_source_catalog_ZEA.fits.gz": ("Pixel mask", 130557),
    "pixel_mask_edfs_ZEA.fits.gz": ("Pixel mask", 120854),
    "beams_B_ell_95_150_220GHz.txt": ("Beam transfer function", 2500219),
    "noise_ASD_SFL_95GHz.fits.gz": ("Noise ASD", 92109513),
    "noise_ASD_SFL_150GHz.fits.gz": ("Noise ASD", 92083278),
    "noise_ASD_SFL_220GHz.fits.gz": ("Noise ASD", 92019984),
    "transfer_function_SFL.fits.gz": ("Filter transfer function", 30283321),
    "clean_beam_map_ZEA_mJy_95GHz.fits.gz": ("CLEAN beam map", 91889896),
    "clean_beam_map_ZEA_mJy_150GHz.fits.gz": ("CLEAN beam map", 91981797),
    "clean_beam_map_ZEA_mJy_220GHz.fits.gz": ("CLEAN beam map", 91950181),
    "cluster_snmap_SFL_thetacore_0p25.fits.gz": ("Cluster S/N map", 25452718),
    "cluster_snmap_SFL_thetacore_0p5.fits.gz": ("Cluster S/N map", 25384506),
    "cluster_snmap_SFL_thetacore_0p75.fits.gz": ("Cluster S/N map", 25319178),
    "cluster_snmap_SFL_thetacore_1p0.fits.gz": ("Cluster S/N map", 25259846),
    "cluster_snmap_SFL_thetacore_1p25.fits.gz": ("Cluster S/N map", 25208506),
    "cluster_snmap_SFL_thetacore_1p5.fits.gz": ("Cluster S/N map", 25154843),
    "cluster_snmap_SFL_thetacore_1p75.fits.gz": ("Cluster S/N map", 25101586),
    "cluster_snmap_SFL_thetacore_2p0.fits.gz": ("Cluster S/N map", 25050327),
    "cluster_snmap_SFL_thetacore_2p25.fits.gz": ("Cluster S/N map", 24997115),
    "cluster_snmap_SFL_thetacore_2p5.fits.gz": ("Cluster S/N map", 24955128),
    "cluster_snmap_SFL_thetacore_2p75.fits.gz": ("Cluster S/N map", 24913989),
    "cluster_snmap_SFL_thetacore_3p0.fits.gz": ("Cluster S/N map", 24872345),
    "spt3g_edfs_emissive_source_catalog_A25.fits": ("Source catalogue", 115200),
    "spt3g_edfs_cluster_catalog_A25.fits": ("Cluster catalogue", 60480),
}

# Whole files: short names, archive filenames and approximate compressed sizes in decimal MB.
PRODUCTS = {
    "sources": ("spt3g_edfs_emissive_source_catalog_A25.fits", 0.115),
    "clusters": ("spt3g_edfs_cluster_catalog_A25.fits", 0.060),
    "mask": ("pixel_mask_edfs_ZEA.fits.gz", 0.121),
    "thumbs": ("bright_source_thumbnail_maps.fits.gz", 6.68),
    "beams": ("beams_B_ell_95_150_220GHz.txt", 2.50),
    "sn05": ("cluster_snmap_SFL_thetacore_0p5.fits.gz", 25.38),
    "sn15": ("cluster_snmap_SFL_thetacore_1p5.fits.gz", 25.15),
    "T95": ("coadd_map_ZEA_95GHz.fits.gz", 36.79),
    "T150": ("coadd_map_ZEA_150GHz.fits.gz", 37.18),
    "T220": ("coadd_map_ZEA_220GHz.fits.gz", 37.38),
    "source_mask": ("pixel_mask_emissive_source_catalog_ZEA.fits.gz", 0.131),
    "cluster_mask": ("pixel_mask_cluster_catalog_SFL.fits.gz", 0.134),
    "apod150_SFL": ("apod_mask_SFL_150GHz.fits.gz", 7.65),
    "apod95": ("apod_mask_ZEA_95GHz.fits.gz", 23.36),
    "apod150": ("apod_mask_ZEA_150GHz.fits.gz", 23.97),
    "apod220": ("apod_mask_ZEA_220GHz.fits.gz", 24.10),
    "T150_SFL": ("coadd_map_SFL_150GHz.fits.gz", 35.62),
    "tf": ("transfer_function_SFL.fits.gz", 30.28),
    # Not part of the SPT release: the Planck 2018 best-fit CMB spectra (D_ell in uK^2), public at IRSA.
    "planck": ("COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt", 0.206),
}
# Products that do not come from LAMBDA: full download address.
URLS = {
    "planck": "https://irsa.ipac.caltech.edu/data/Planck/release_3/ancillary-data/cosmoparams/"
              "COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt",
}

# Row blocks of large maps: archive filename, rows (start, stop), columns (start, stop) or
# None for all, and the approximate download in MB. A gzip file can only be read from the
# start, so the download is everything up to the last row kept; the saved strip is smaller.
STRIPS = {
    "cleanbeam150_strip": ("clean_beam_map_ZEA_mJy_150GHz.fits.gz", (720, 960), (1000, 3350), 29.0),
    "snmap025_strip": ("cluster_snmap_SFL_thetacore_0p25.fits.gz", (776, 1016), (1000, 3350), 4.3),
    "asd150_strip": ("noise_ASD_SFL_150GHz.fits.gz", (0, 60), None, 2.0),
    "tf_strip": ("transfer_function_SFL.fits.gz", (0, 60), None, 0.7),
}
HEADERS = "headers"  # pseudo-product: the headers of every FITS file in RELEASE
HEADER_BYTES = 65536  # first 64 kB of each file, enough for its primary header

# Files each notebook reads (download_data.py --only NN).
NOTEBOOKS = {
    "00": ("T150", "mask", "sources", "clusters"),
    "01": ("mask", "sources", "clusters"),
    "02": ("sources",),
    "03": ("sources",),
    "04": ("clusters",),
    "05": ("sources", "thumbs"),
    "06": ("beams",),
    "07": ("clusters", "sn05", "sn15"),
    "08": ("clusters", "T150"),
    "09": ("clusters", "T95", "T150", "T220"),
    "10": ("T95", "T150", "T220", "apod95", "apod150", "apod220"),
    "11": ("T150_SFL", "apod150_SFL", "tf", "beams", "planck"),
}

# One example of every product type described in DATA.md (download_data.py --examples): whole files,
# row strips of four large maps and the headers of every released FITS file.
EXAMPLES = ("sources", "clusters", "mask", "source_mask", "cluster_mask", "apod150_SFL", "beams",
            "thumbs", "T150", "cleanbeam150_strip", "snmap025_strip", "asd150_strip", "tf_strip",
            HEADERS)


class _Retry(Exception):
    """A failure worth retrying: time-out, dropped connection or server error (5xx)."""


def _request(url, **kwargs):
    """GET with a stream, raising _Retry for transient problems and HTTPError for 4xx."""
    try:
        response = requests.get(url, stream=True, timeout=(15, 120), **kwargs)
    except (requests.ConnectionError, requests.Timeout) as error:
        raise _Retry(str(error)) from error
    if response.status_code >= 500:
        response.close()
        raise _Retry(f"HTTP {response.status_code} for {url}")
    response.raise_for_status()
    if "text/html" in response.headers.get("Content-Type", ""):
        response.close()
        raise requests.HTTPError(f"Expected a data file at {url}, got a web page")
    return response


def _with_retries(task, attempts=4):
    """Run task() and retry transient failures with 1, 2, 4 s pauses."""
    for attempt in range(attempts):
        try:
            return task()
        except (_Retry, requests.ConnectionError, requests.Timeout,
                requests.exceptions.ChunkedEncodingError) as error:
            if attempt == attempts - 1:
                raise RuntimeError(f"Giving up after {attempts} attempts: {error}") from error
            print(f"  retrying after: {error}", flush=True)
            sleep(2 ** attempt)


def fetch(key, outdir=DATA_DIR, force=False):
    """Return a local path. Replace the cached copy only after a successful download."""
    name, _ = PRODUCTS[key]
    path = Path(outdir) / name
    if not force and path.is_file() and path.stat().st_size:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)

    def download():
        with NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False) as output:
            tmp = Path(output.name)
            try:
                with _request(URLS.get(key, BASE + name)) as response:
                    for chunk in response.iter_content(1024 * 256):
                        output.write(chunk)
                if not output.tell():
                    raise _Retry(f"Empty response for {name}")
                output.close()
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)
        return path

    return _with_retries(download)


def _stream_prefix(name, done, first_request=None):
    """Download the start of a file until done(decompressed_bytes) is true.

    Gzipped files are decompressed on the fly. Returns (bytes, compressed bytes received).
    """
    def download():
        inflate = zlib.decompressobj(16 + zlib.MAX_WBITS) if name.endswith(".gz") else None
        data, received = bytearray(), 0
        extra = {"headers": {"Range": f"bytes=0-{first_request - 1}"}} if first_request else {}
        with _request(BASE + name, **extra) as response:
            for chunk in response.iter_content(1024 * 64):
                received += len(chunk)
                data += inflate.decompress(chunk) if inflate else chunk
                if done(data):
                    return bytes(data), received
        return bytes(data), received

    return _with_retries(download)


def _split_headers(data, limit=2):
    """Parse up to `limit` consecutive FITS headers from the start of a byte string.

    Returns (headers, done). done is True when `limit` headers were found, when no further
    HDU can follow, or when the next header would start beyond the bytes received so far
    (for example after a 100 MB image): reading further is then not worthwhile.
    """
    from astropy.io import fits

    headers, start = [], 0
    while len(headers) < limit:
        if start + 2880 > len(data):
            return headers, bool(headers)  # next header lies beyond the data received
        for end in range(start, len(data) - 2879, 2880):
            block = data[end:end + 2880]
            if any(block[i:i + 80].rstrip() == b"END" for i in range(0, 2880, 80)):
                break
        else:
            return headers, False  # this header is not complete yet
        header = fits.Header.fromstring(data[start:end + 2880].decode("ascii"))
        headers.append(header)
        size = 0
        if header.get("NAXIS", 0):
            size = abs(header["BITPIX"]) // 8 * header.get("GCOUNT", 1) * (
                header.get("PCOUNT", 0) + prod(header[f"NAXIS{k}"] for k in range(1, header["NAXIS"] + 1)))
        if not header.get("EXTEND", False) and not header.get("XTENSION"):
            return headers, True  # no extensions follow
        start = end + 2880 + -(-size // 2880) * 2880
    return headers, True


def header_path(name, outdir=DATA_DIR):
    """Local text file holding the cached headers of a released FITS file."""
    return Path(outdir) / "headers" / (name.removesuffix(".gz") + ".hdr")


def fetch_headers(name, outdir=DATA_DIR, force=False):
    """Return the first two FITS headers of a released file (primary and first extension).

    Asks the server for the first 64 kB only (an HTTP Range request) and caches the headers
    as plain text in data/headers/. Files with one HDU give one header.
    """
    from astropy.io import fits

    path = header_path(name, outdir)
    if force or not path.is_file():
        def complete(data):
            return _split_headers(data)[1]

        data, received = _stream_prefix(name, complete, first_request=HEADER_BYTES)
        headers, _ = _split_headers(data)
        if not headers:
            raise RuntimeError(f"No FITS header found at the start of {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "\n".join(h.tostring(sep="\n", endcard=True, padding=False) for h in headers)
        tmp = path.with_suffix(".part")
        tmp.write_text(text + "\n", encoding="ascii")
        tmp.replace(path)
    lines, headers = path.read_text(encoding="ascii").splitlines(), []
    card_lines = []
    for line in lines:
        card_lines.append(line)
        if line.rstrip() == "END":
            headers.append(fits.Header.fromstring("\n".join(card_lines), sep="\n"))
            card_lines = []
    return headers


def _first_header(data):
    """The first FITS header in a byte string and the offset where its data start.

    Returns (None, None) while the header is still incomplete.
    """
    from astropy.io import fits

    for end in range(0, len(data) - 2879, 2880):
        block = data[end:end + 2880]
        if any(block[i:i + 80].rstrip() == b"END" for i in range(0, 2880, 80)):
            return fits.Header.fromstring(data[:end + 2880].decode("ascii")), end + 2880
    return None, None


def strip_path(key, outdir=DATA_DIR):
    """Local FITS file that holds the row block of STRIPS[key]."""
    name, (r0, r1), cols, _ = STRIPS[key]
    tag = f"_rows{r0}-{r1}" + (f"_cols{cols[0]}-{cols[1]}" if cols else "")
    return Path(outdir) / "strips" / (name.removesuffix(".fits.gz") + tag + ".fits")


def fetch_strip(key, outdir=DATA_DIR, force=False):
    """Return a small FITS file with rows r0:r1 (and columns c0:c1) of a large released image.

    The gzipped file is streamed from the start and the transfer stops once row r1 has
    arrived. Header keywords are copied; NAXIS and the WCS reference pixel are adjusted
    so that sky coordinates of the strip pixels stay correct.
    """
    from astropy.io import fits

    name, (r0, r1), cols, _ = STRIPS[key]
    path = strip_path(key, outdir)
    if not force and path.is_file() and path.stat().st_size:
        return path

    def enough(data):
        header, start = _first_header(data)
        return header is not None and len(data) >= start + r1 * header["NAXIS1"] * abs(header["BITPIX"]) // 8

    data, received = _stream_prefix(name, enough)
    header, start = _first_header(data)
    nx, nbytes = header["NAXIS1"], abs(header["BITPIX"]) // 8
    dtype = np.dtype({-64: ">f8", -32: ">f4", 16: ">i2", 32: ">i4", 64: ">i8"}[header["BITPIX"]])
    block = np.frombuffer(data, dtype=dtype, count=(r1 - r0) * nx, offset=start + r0 * nx * nbytes)
    block = block.reshape(r1 - r0, nx)
    c0, c1 = cols if cols else (0, nx)
    block = block[:, c0:c1]
    out = header.copy()
    out["NAXIS1"], out["NAXIS2"] = block.shape[1], block.shape[0]
    if "CRPIX1" in out:
        out["CRPIX1"] -= c0
        out["CRPIX2"] -= r0
    for k in ("X0", "Y0"):  # SPT-specific copies of the reference pixel; no longer valid
        out.remove(k, ignore_missing=True)
    out["HISTORY"] = f"Strip of {name}"
    out["HISTORY"] = f"rows {r0}:{r1}, columns {c0}:{c1} (0-based, end excluded)"
    out["HISTORY"] = f"streamed from NASA LAMBDA, {received / 1e6:.1f} MB transferred"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    fits.PrimaryHDU(np.ascontiguousarray(block), header=out).writeto(tmp, overwrite=True, output_verify="silentfix")
    tmp.replace(path)
    return path


def release_fits():
    """Names of all released FITS files (everything except the beam text file)."""
    return [name for name in RELEASE if ".fits" in name]


def local_paths(key, outdir=DATA_DIR):
    """Files that fetch_any(key) creates in outdir."""
    if key == HEADERS:
        return [header_path(name, outdir) for name in release_fits()]
    if key in STRIPS:
        return [strip_path(key, outdir)]
    return [Path(outdir) / PRODUCTS[key][0]]


def download_mb(key):
    """Approximate download volume of a key in decimal MB."""
    if key == HEADERS:
        return len(release_fits()) * HEADER_BYTES / 1e6
    return STRIPS[key][3] if key in STRIPS else PRODUCTS[key][1]


def describe(key):
    """One-line description of what a key downloads."""
    if key == HEADERS:
        return f"headers of all {len(release_fits())} released FITS files (first 64 kB of each)"
    if key in STRIPS:
        name, (r0, r1), cols, _ = STRIPS[key]
        return f"{name} rows {r0}-{r1}" + (f", columns {cols[0]}-{cols[1]}" if cols else "") + " (streamed)"
    return PRODUCTS[key][0]


def fetch_any(key, outdir=DATA_DIR, force=False):
    """Download a whole file, a strip or the header collection; return the local paths."""
    if key == HEADERS:
        for name in release_fits():
            fetch_headers(name, outdir, force)
    elif key in STRIPS:
        fetch_strip(key, outdir, force)
    else:
        fetch(key, outdir, force)
    return local_paths(key, outdir)


def flat_power(image, pixel_arcmin=0.25):
    """2-D power spectrum of a flat-sky image: the multipole of every Fourier mode and its power.

    The image is Fourier transformed with NumPy; the power |FT|^2 / area has units of
    (image unit)^2 x steradian, so that its average over a ring of multipoles is C_ell.
    """
    pixel = np.radians(pixel_arcmin / 60)                  # pixel size in radians
    ny, nx = image.shape
    ft = np.fft.fft2(image) * pixel**2
    power = np.abs(ft) ** 2 / (nx * ny * pixel**2)
    lx = 2 * np.pi * np.fft.fftfreq(nx, pixel)             # multipole along each axis
    ly = 2 * np.pi * np.fft.fftfreq(ny, pixel)
    ell = np.hypot(lx[np.newaxis, :], ly[:, np.newaxis])
    return ell, power


def ring_average(ell, power, edges, keep=None):
    """Average the 2-D power in rings of multipole between consecutive edges.

    keep (optional) is a boolean array of the modes to use. Returns the mean multipole and the
    mean power in each ring; rings without modes give NaN.
    """
    if keep is None:
        keep = np.ones(ell.shape, bool)
    ring = np.digitize(ell[keep], edges) - 1
    inside = (ring >= 0) & (ring < len(edges) - 1)
    ring = ring[inside]
    count = np.bincount(ring, minlength=len(edges) - 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean_ell = np.bincount(ring, ell[keep][inside], len(edges) - 1) / count
        mean_power = np.bincount(ring, power[keep][inside], len(edges) - 1) / count
    return mean_ell, mean_power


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
