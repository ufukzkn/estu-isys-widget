"""Refresh public demo pages, or populate their local asset cache."""
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib, json, re
import requests
from bs4 import BeautifulSoup

manifest = Path("assets.json")
files = {}
sites = {
    "www": "Eskişehir Teknik Üniversitesi",
    "ceng": "Bilgisayar Mühendisliği",
    "mf": "Mühendislik Fakültesi",
    "uib": "Uluslararası İlişkiler Birimi",
    "oidb": "Öğrenci İşleri Daire Başkanlığı",
    "ydyo": "Yabancı Diller Yüksekokulu",
}
# Per-site widget settings: the İŞYS unit preselected on that site and its own KVKK page.
widget_attrs = {
    # The main site loads UserWay, whose button sits bottom right; the widget goes above it.
    "www": {"data-bottom": "88"},
    "ceng": {"data-birim": "5"},
    "mf": {"data-birim": "5"},
    "uib": {"data-birim": "18"},
    "oidb": {"data-birim": "17", "data-kvkk": "https://oidb.eskisehir.edu.tr/tr/Icerik/Detay/kvkk-2"},
    "ydyo": {"data-birim": "18", "data-kvkk": "https://ydyo.eskisehir.edu.tr/tr/Icerik/Detay/kvkk-aydinlatma-metni"},
}
parser = argparse.ArgumentParser()
parser.add_argument("--refresh", nargs="*", choices=sites, metavar="BIRIM")
args = parser.parse_args()
refresh_sites = set(sites if args.refresh == [] else args.refresh or ())

def get(url):
    r = requests.get(url, timeout=25)
    r.raise_for_status()
    return r.content

def asset(base, src):
    if not src or src.startswith(("#","data:")): return src
    url = urljoin(base,src)
    u = urlsplit(url)
    if "demo.goodlayers.com/" in url: return "data:,"
    if u.hostname not in {s+".eskisehir.edu.tr" for s in sites}: return url
    ext = Path(u.path).suffix.lower()
    if ext not in ".css .js .svg .png .gif .webp .jpg .jpeg .woff .woff2 .ttf .eot .ico .otf".split(): return url
    name = hashlib.sha256(url.encode()).hexdigest()[:16]+ext
    files[name] = url
    return "/assets/"+name

def css(base, data):
    return re.sub(r"""url\(\s*['"]?([^'")]+)['"]?\s*\)""",lambda m:'url("'+asset(base,m[1].strip())+'")',data)

def snapshot(site):
    base = f"https://{site}.eskisehir.edu.tr/"
    home = BeautifulSoup(get(base).decode("utf-8-sig"),"html.parser")
    paths = {"/":"index","/tr":"index","/tr/":"index"}
    for a in home.select('a[href*="/Duyuru/Detay/"]'):
        path = urlsplit(a["href"]).path
        if path not in paths: paths[path] = "duyuru-"+str(len(paths)-2)
        if len(paths)==6: break
    folder = Path("demo",site)
    folder.mkdir(exist_ok=True,parents=True)
    for path,name in paths.items():
        if path in ("/tr","/tr/"): continue
        print(site,name,flush=True)
        url = urljoin(base,path)
        doc = home if path=="/" else BeautifulSoup(get(url).decode("utf-8-sig"),"html.parser")
        for tag in doc.select('script, input[type=hidden], iframe'):
            if tag.name!="script" or any(marker in tag.get("src","") + tag.text for marker in ("googletag", "gtag(") + (() if site=="www" else ("cdn.userway.org/",))): tag.decompose()
        for tag in doc.select("a[href],form[action]"):
            key = "href" if tag.name=="a" else "action"
            if tag[key].startswith(("#","javascript:")): continue
            dest = urljoin(url,tag[key])
            u = urlsplit(dest)
            tag[key] = paths[u.path]+".html" if dest.startswith(base) and u.path in paths else dest
        for tag in doc.select("img,link,script[src],source"):
            for key in ("src","href","data-lazyload","data-yedek-src"):
                if tag.has_attr(key): tag[key]=asset(url,tag[key])
        for tag in doc.select("[style]"): tag["style"]=css(url,tag["style"])
        for tag in doc.select("style"): tag.string=css(url,tag.text)
        # The canonical link lets the widget report the original page address, not the local copy.
        doc.head.append(doc.new_tag("link",rel="canonical",href=url))
        widget=doc.new_tag("script",src="/widget.js",attrs={**widget_attrs[site],"data-endpoint":"/api/talep","data-site":sites[site]})
        doc.body.append(widget)
        html = "\n".join(line.rstrip() for line in str(doc).splitlines())
        (folder/(name+".html")).write_text(html + "\n", encoding="utf8", newline="\n")

if manifest.exists():
    files = json.loads(manifest.read_text(encoding="utf8"))
if refresh_sites:
    files = {key: url for key, url in files.items()
             if urlsplit(url).hostname.split(".")[0] not in refresh_sites}
    for site in sites:
        if site in refresh_sites:
            snapshot(site)

Path("assets").mkdir(exist_ok=True)
def download(item):
    name,url=item
    path=Path("assets",name)
    if path.exists() and urlsplit(url).hostname.split(".")[0] not in refresh_sites and path.suffix!=".css": return
    try:
        content=get(url)
        if path.suffix==".css": content=css(url,content.decode("utf-8-sig",errors="replace")).encode()
        path.write_bytes(content)
    except requests.RequestException as e: print(name,e,flush=True)

done=set()
with ThreadPoolExecutor(5) as pool:
    while set(files)-done:
        batch=[(k,v) for k,v in files.items() if k not in done]
        done.update(k for k,v in batch)
        list(pool.map(download,batch))
if refresh_sites:
    manifest.write_text(json.dumps(files,ensure_ascii=False,indent=2) + "\n",encoding="utf8")
print(len(files),"resources")
