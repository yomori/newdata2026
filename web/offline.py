"""Make Quarto website pages usable when students open index.html directly."""
from html import escape
from pathlib import Path
import re
import shutil
import subprocess

SITE = Path("_site")
LIB = SITE / "site_libs/quarto-html"


def bundle_modules():
    # Browsers block module imports over file://. Quarto ships esbuild with its CLI.
    binary_dir = Path(subprocess.check_output(["quarto", "--paths"], text=True).splitlines()[0])
    esbuild = shutil.which("esbuild") or next(
        tool for tool in (binary_dir / "tools").rglob("esbuild*")
        if tool.name in {"esbuild", "esbuild.exe"} and tool.is_file()
    )
    subprocess.run([esbuild, LIB / "quarto.js", "--bundle", "--minify", "--format=iife",
                    f"--outfile={LIB / 'quarto-local.js'}", "--log-level=warning"], check=True)


def prepare(page):
    html = page.read_text(encoding="utf-8")
    html = re.sub(r'quarto-html/quarto\.js" type="module"', 'quarto-html/quarto-local.js" defer', html)
    html = re.sub(r'<script src="[^"]*/quarto-html/(?:tabsets|scrollable-regions)/[^"]+" type="module"></script>', '', html)
    # The saved HTML outputs are static tables. Quarto also includes optional
    # notebook widget loaders for these pages, which otherwise need the network.
    html = re.sub(r'<script src="https://cdn\.jsdelivr\.net/npm/(?:jquery|requirejs)@[^>]+></script>', '', html)
    # Slider widgets only work in a live Jupyter kernel; on the static site the figure above each slider
    # stands in for it, so drop the (unpinned) widget-manager loader instead of shipping a dead control.
    html = re.sub(r'<script src="https://cdn\.jsdelivr\.net/npm/@jupyter-widgets/html-manager@[^"]*"[^>]*></script>', '', html)
    html = re.sub(r"<script [^>]*>define\('jquery',[^<]+</script>", '', html)
    if page.name in ("README.html", "DATA.html"):
        guide = page.relative_to(SITE).with_suffix(".md")
        title = guide.read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
        if guide.parent == Path("."):
            title = "Getting started"
        html = re.sub("<title>.*?</title>", f"<title>{escape(title)} – newdata2026</title>", html)
    page.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    bundle_modules()
    for path in SITE.rglob("*.html"):
        prepare(path)
