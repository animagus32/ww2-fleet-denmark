"""Build the two standalone Denmark Strait exhibition pages from their live sources."""
from pathlib import Path

try:
    from export_core import ROOT, embed, write_exhibit
except ImportError:  # imported as tools.export_denmark
    from tools.export_core import ROOT, embed, write_exhibit


ART = ROOT / "runtime/denmark"
SHIPS = ("hood", "wales", "eugen", "bismarck")
AIRCRAFT = ("walrus", "arado")
MODELS = SHIPS + AIRCRAFT


def export(name, output):
    page = (ROOT / (name + ".html")).read_text()
    gallery = name == "denmark-fleet"
    assets = {key + ".glb": embed(ART / (key + ".glb")) for key in MODELS}
    if gallery:
        for key in MODELS:
            for suffix in ("-archive.webp", "-view.webp"):
                assets[key + suffix] = embed(ART / (key + suffix))
    write_exhibit(page, output, "denmark-assets", assets)


if __name__ == "__main__":
    for page_name in ("denmark-fleet", "denmark-strait"):
        export(page_name, ROOT / "dist" / (page_name + ".html"))
