#!/usr/bin/env python
"""Cerca foto su Wikimedia Commons (solo licenze libere) per le slide dei caroselli.

    python photos.py search            # scarica fino a 4 candidati per ogni query in content/photo-queries.json
    python photos.py pick 02/04 2      # sceglie il candidato n.2 per carosello 02, slide 04 -> photos/02/04.jpg
    python photos.py sheet 02          # contact sheet dei candidati del carosello 02

content/photo-queries.json:  {"02/04": "George W. Bush Al Gore 2000", ...}
Crediti obbligatori (CC BY / CC BY-SA) in photos/credits.json: vanno nella didascalia del post.
"""
import io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("VT_WORKDIR") or os.getcwd())
QUERIES = ROOT / "content" / "photo-queries.json"
CAND = ROOT / "photos" / "_candidates"
CREDITS = ROOT / "photos" / "credits.json"
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "social-carousel-pipeline/1.0 (campaign graphics tool)"}
OK_LICENSE = re.compile(r"^(cc0|pd|public domain|cc[- ]by(-sa)?[- ]\d)", re.I)
BAD_TITLE = re.compile(r"\.(svg|pdf|tif|tiff|ogg|webm|gif)$|logo|flag|map of", re.I)


def get(url, tries=6):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                data = r.read()
            time.sleep(1.5)  # gentilezza verso Wikimedia: evita i 429
            return data
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == tries - 1:
                raise
            time.sleep(8 * (k + 1))


def search(query, n=4):
    p = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrsearch": query,
         "gsrlimit": 25, "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1200}
    data = json.loads(get(API + "?" + urllib.parse.urlencode(p)))
    out = []
    for pg in sorted(data.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 0)):
        ii = (pg.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "")
        if not ii or BAD_TITLE.search(pg["title"]) or not OK_LICENSE.match(lic.strip()):
            continue
        if ii.get("width", 0) < 900 or not ii.get("thumburl"):
            continue
        out.append({"title": pg["title"], "url": ii["thumburl"], "page": ii["descriptionurl"], "license": lic,
                    "author": re.sub("<[^>]+>", "", md.get("Artist", {}).get("value", "")).strip()})
        if len(out) == n:
            break
    return out


def cmd_search():
    queries = json.loads(QUERIES.read_text("utf-8"))
    mf = CAND / "meta.json"
    meta = json.loads(mf.read_text("utf-8")) if mf.exists() else {}
    for key, q in queries.items():
        if key.startswith("_") or (key in meta and len(list((CAND / key.split("/")[0]).glob(key.split("/")[1] + "_*.jpg"))) == len(meta[key])):
            continue  # già fatto
        n, s = key.split("/")
        d = CAND / n
        d.mkdir(parents=True, exist_ok=True)
        try:
            res = search(q)
        except Exception as e:
            print(f"{key} ERRORE {e}")
            continue
        for i, r in enumerate(res, 1):
            try:
                (d / f"{s}_{i}.jpg").write_bytes(get(r["url"]))
            except Exception as e:
                print(f"  {key}_{i} download fallito: {e}")
        meta[key] = res
        mf.write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
        print(f"{key}: {len(res)} candidati  ({q})")


def cmd_pick(key, i):
    n, s = key.split("/")
    src = CAND / n / f"{s}_{i}.jpg"
    dst = ROOT / "photos" / n / f"{s}.jpg"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(src.read_bytes())
    info = json.loads((CAND / "meta.json").read_text("utf-8"))[key][int(i) - 1]
    credits = json.loads(CREDITS.read_text("utf-8")) if CREDITS.exists() else {}
    credits[key] = {k: info[k] for k in ("title", "page", "license", "author")}
    CREDITS.write_text(json.dumps(credits, ensure_ascii=False, indent=1), "utf-8")
    print("scelta", key, "->", dst.name, info["license"])


def cmd_sheet(n):
    from PIL import Image, ImageDraw
    files = sorted((CAND / n).glob("*.jpg"))
    if not files:
        return print("nessun candidato")
    cw, ch, cols = 300, 230, 4
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, ch * rows), "#333")
    for k, f in enumerate(files):
        im = Image.open(f).convert("RGB"); im.thumbnail((cw - 6, ch - 26))
        x, y = (k % cols) * cw, (k // cols) * ch
        sheet.paste(im, (x + 3, y + 22))
        ImageDraw.Draw(sheet).text((x + 6, y + 5), f.stem, fill="#FFD95A")
    out = CAND / f"sheet_{n}.png"
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    {"search": lambda: cmd_search(), "pick": lambda: cmd_pick(a[1], a[2]), "sheet": lambda: cmd_sheet(a[1])}[a[0]]()
