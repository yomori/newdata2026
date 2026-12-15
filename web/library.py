"""Build the static notebook list from the survey guides before Quarto renders."""
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SURVEYS = {
    "euclid_q1": "Euclid Q1",
    "spherex_dr1": "SPHEREx DR1",
    "roman": "Roman",
    "rubin_dp2": "Rubin DP2",
    "spt3g_edfs": "SPT-3G EDF-S",
    "kedfs_dr1": "KEDFS DR1",
}

# The longer tutorials have detailed inventories in their READMEs. Give these
# compact summaries on the landing page. Short exercises use their README text.
WALKTHROUGHS = {
    "euclid_q1": [
        ("Explore the Euclid data release", "Find the three deep fields, inspect images and catalogues, and download a small patch of sky for analysis."),
        ("Cutouts, resolution and colour images", "Build a four-band view of the Einstein ring around NGC 6505. Compare how sharply the optical and infrared cameras record stars."),
        ("Photometric redshifts and spectra", "Compare redshifts estimated from galaxy colours with measurements from spectra. Locate Hα emission in individual Euclid spectra."),
        ("Galaxy clusters seen by Euclid and SPT", "Find clusters in both surveys. Compare their millimetre signals with galaxy colours and redshift distributions in the same regions."),
    ],
    "spherex_dr1": [
        ("Explore the SPHEREx data release", "Find an infrared observation in the archive. Read the wavelength, noise and quality information and explore the all-sky spectral cube."),
        ("Build spectra for a star and a galaxy", "Measure light at fixed positions across many observations. Compare the two spectra with independent infrared measurements and predicted emission lines."),
        ("Estimate galaxy redshifts with CIGALE", "Fit model spectra to a sample of galaxies. Check the redshifts against spectroscopy and test how adding optical data changes the fits."),
    ],
    "roman": [
        ("Explore Roman observations and simulations", "Follow an observation of NGC 1316 from the archive into Python. Inspect its catalogue and compare the available products with simulated survey data."),
        ("A first look at the COSMOS field", "Explore Roman commissioning images and source catalogues in two filters. Check positions against Gaia and brightness measurements against Pan-STARRS."),
        ("Test photometry with simulated galaxies", "Detect galaxies in OpenUniverse2024 and match them to the simulation inputs. Measure brightness errors and the fraction of galaxies recovered."),
        ("Simulate a Roman observation with GalSim", "Model how Roman spreads light from a point source. Add sky noise to a simulated galaxy and explore how blurring affects its apparent shape."),
    ],
    "rubin_dp2": [
        ("Explore Rubin Data Preview 2", "Check access requirements and learn what each catalogue row represents. Read small samples of objects, combined exposures and light curves."),
        ("Objects, colours and stars", "Apply quality cuts and dust corrections to a COSMOS sample. Separate likely stars from galaxies and check positions against Gaia."),
        ("Check redshifts against DESI spectra", "Compare six colour-based redshift estimates with spectroscopic measurements. Explore bias, scatter and outliers as a function of galaxy brightness."),
        ("Light curves of changing sources", "Find transient candidates in Euclid Deep Field South. Use a pulsating star to explore how a repeating signal appears in observations taken at irregular times."),
        ("Find the red sequence in galaxy clusters", "Compare galaxy colours near SPT clusters with the surrounding field. Test whether the red galaxies have redshifts consistent with each cluster."),
    ],
}


def read_survey(folder):
    directory = ROOT / folder
    guide = (directory / "README.md").read_text(encoding="utf-8")
    summaries = dict(re.findall(r"\]\(([^)]+\.ipynb)\)\s*\|\s*([^|]+?)\s*\|", guide))
    long = WALKTHROUGHS.get(folder, [])
    rows = []
    for path in sorted(directory.glob("??_*.ipynb")):
        number = path.name[:2]
        cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
        if folder == "rubin_dp2" and any(c.get("outputs") or c.get("attachments") for c in cells):
            raise ValueError(f"Keep Rubin outputs in rubin_dp2/executed/ before rendering {path.name}")
        if int(number) < len(long):
            title, description = long[int(number)]
            kind = "Walkthrough"
        else:
            title = "".join(cells[0]["source"]).splitlines()[0].split(" · ", 1)[-1]
            description = summaries[path.name]
            kind = "Short exercise"
        rows.append(f'''<li class="entry" data-kind="{kind}">
<a href="{folder}/{path.stem}.html">
<span class="number">{number}</span>
<span class="topic"><strong>{escape(title)}</strong><span>{escape(description)}</span></span>
<span class="kind">{kind}</span><span class="go" aria-hidden="true">→</span>
</a></li>''')
    if not rows:
        raise ValueError(f"No notebooks found for {folder}")
    return rows


def main():
    surveys = {key: read_survey(key) for key in SURVEYS}
    total = sum(len(items) for items in surveys.values())
    options = [f'<a href="#all" data-filter="all" aria-current="true">All surveys<span>{total}</span></a>']
    sections = []
    for key, entries in surveys.items():
        name = SURVEYS[key]
        options.append(f'<a href="#{key}" data-filter="{key}">{name}<span>{len(entries)}</span></a>')
        note = '<p class="access">Rubin data rights required to run these notebooks. The public pages show code only.</p>' if key == "rubin_dp2" else ""
        links = f'<a href="{key}/README.html">Survey guide <span aria-hidden="true">→</span></a>'
        if (ROOT / key / "DATA.md").is_file():
            links += f'<a href="{key}/DATA.html">Data products <span aria-hidden="true">→</span></a>'
        sections.append(f'''<section class="survey" id="{key}" aria-label="{name}">
<div class="survey-heading"><h2>{name}</h2><span class="guide-links">{links}</span></div>
{note}
<ol>{"".join(entries)}</ol></section>''')

    content = f'''<div class="mast"><div class="wrap">
<div class="intro">
<div class="eyebrow">{total} notebooks <b>·</b> {len(surveys)} surveys</div>
<h1>Astronomy notebooks</h1>
<p>Use Python to measure an Einstein ring, follow a star’s changing brightness or count faint galaxies in a deep field.</p>
</div></div></div>
<div class="wrap collection" id="all">
<nav class="survey-nav" aria-label="Filter by survey">
<h2>Surveys</h2>
{"".join(options)}
</nav>
<div class="results">
<div class="tools" hidden>
<label class="search"><span class="visually-hidden">Search notebooks</span>
<input type="search" placeholder="Search by topic or survey" autocomplete="off" id="query"></label>
<label><span class="visually-hidden">Notebook length</span>
<select id="kind"><option value="">All notebooks</option><option value="Short exercise">Short exercises</option><option value="Walkthrough">Walkthroughs</option></select></label>
</div>
<div class="status" hidden><span role="status" id="count"></span><button type="button" id="clear">Clear filters</button></div>
{"".join(sections)}
</div></div>'''
    # Raw HTML leaves every local link usable with JavaScript disabled.
    (ROOT / "web/_library.html").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
