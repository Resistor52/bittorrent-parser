#!/usr/bin/env python3
"""collect.py - download .torrent metainfo files from legitimate public sources.

Version: 0.1.0

Only metainfo files are fetched. Nothing here contacts a tracker, joins a
swarm, or downloads torrent payload.
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

VERSION = "0.1.0"
UA = "piece-size-survey/" + VERSION + " (+https://github.com/Resistor52/bittorrent-parser)"
MAX_TORRENT_BYTES = 64 * 1024 * 1024  # shortcut: hard cap per metainfo file; raise if a source needs bigger
MAX_ZIP_BYTES = 512 * 1024 * 1024

_last_hit = {}


def fetch(url, delay, max_bytes=MAX_TORRENT_BYTES, timeout=60):
    """GET url politely (one request per `delay` seconds per host). Returns (status, bytes)."""
    host = urllib.parse.urlsplit(url).netloc
    wait = _last_hit.get(host, 0) + delay - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(max_bytes + 1)
            status = r.status
    except urllib.error.HTTPError as e:
        status, body = e.code, b""
    except Exception as e:  # network errors are recorded, not fatal
        status, body = "error:" + type(e).__name__, b""
    _last_hit[host] = time.monotonic()
    if len(body) > max_bytes:
        return "too-large", b""
    return status, body


def links(html, base, pattern):
    out = []
    for href in re.findall(r'href="([^"]+)"', html):
        u = urllib.parse.urljoin(base, href.replace("&amp;", "&"))
        if re.search(pattern, u) and u not in out:
            out.append(u)
    return out


class Store:
    def __init__(self, root, source):
        self.dir = Path(root) / "torrents" / source
        self.dir.mkdir(parents=True, exist_ok=True)
        self.manifest = Path(root) / "manifest.jsonl"
        self.source = source
        self.seen = set()
        if self.manifest.exists():
            for line in self.manifest.read_text().splitlines():
                rec = json.loads(line)
                if rec["source"] == source:
                    self.seen.add(rec["url"])

    def record(self, url, status, body, member=None, extra=None):
        rec = {"source": self.source, "url": url, "member": member, "status": status,
               "fetched": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        if body:
            if not body.startswith(b"d"):
                rec["status"] = "not-bencoded"
            else:
                h = hashlib.sha256(body).hexdigest()
                (self.dir / (h + ".torrent")).write_bytes(body)
                rec["sha256"] = h
        if extra:
            rec.update(extra)
        with self.manifest.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        self.seen.add(url)
        return rec

    def get(self, url, delay, extra=None):
        if url in self.seen:
            return None
        status, body = fetch(url, delay)
        return self.record(url, status, body if status == 200 else b"", extra=extra)


def src_academic(a):
    """Academic Torrents: every item in the public database.xml (a census, or --limit sample)."""
    st = Store(a.out, "academictorrents")
    status, xml = fetch("https://academictorrents.com/database.xml", a.delay, max_bytes=200 * 1024 * 1024)
    if status != 200:
        sys.exit("academictorrents database.xml: HTTP %s" % status)
    if b"<!ENTITY" in xml or b"<!DOCTYPE" in xml:
        sys.exit("academictorrents database.xml carries a DTD or entity; refusing to parse")
    items = ET.fromstring(xml).iter("item")
    hashes = [(i.findtext("infohash") or "").strip().lower() for i in items]
    hashes = [h for h in hashes if re.fullmatch(r"[0-9a-f]{40}", h)]
    if a.limit:
        hashes = random.Random(a.seed).sample(hashes, min(a.limit, len(hashes)))
    log("academictorrents: %d items" % len(hashes))
    for n, h in enumerate(hashes, 1):
        st.get("https://academictorrents.com/download/%s.torrent" % h, a.delay)
        if n % 100 == 0:
            log("  %d/%d" % (n, len(hashes)))


def src_foss(a):
    """FOSS Torrents: every batch archive listed on /batches/; .torrent members only."""
    st = Store(a.out, "fosstorrents")
    status, html = fetch("https://fosstorrents.com/batches/", a.delay, max_bytes=10 * 1024 * 1024)
    if status != 200:
        sys.exit("fosstorrents /batches/: HTTP %s" % status)
    zips = links(html.decode("utf-8", "replace"), "https://fosstorrents.com/batches/", r"/batch_files/.*\.zip$")
    log("fosstorrents: %d batch zips" % len(zips))
    for z in zips:
        if z in st.seen:
            continue
        status, body = fetch(z, a.delay, max_bytes=MAX_ZIP_BYTES)
        if status != 200:
            st.record(z, status, b"")
            continue
        with zipfile.ZipFile(io.BytesIO(body)) as zf:  # members are read in memory, never extracted to disk paths
            for m in zf.infolist():
                if m.filename.lower().endswith(".torrent") and m.file_size <= MAX_TORRENT_BYTES:
                    st.record(z, 200, zf.read(m), member=m.filename)
        st.seen.add(z)


def src_archive(a):
    """Internet Archive: items published in random days of the window, one item per draw."""
    st = Store(a.out, "internetarchive")
    rng = random.Random(a.seed)
    start = dt.date.fromisoformat(a.since)
    end = dt.date.fromisoformat(a.until)
    span = (end - start).days
    target = a.limit or 1000
    got = 0
    tries = 0
    while got < target and tries < target * 3:
        tries += 1
        day = start + dt.timedelta(days=rng.randrange(span))
        hour = rng.randrange(24)
        t0 = "%sT%02d:00:00Z" % (day.isoformat(), hour)
        t1 = "%sT%02d:59:59Z" % (day.isoformat(), hour)
        q = "publicdate:[%s TO %s] AND mediatype:(texts OR movies OR audio OR image OR software OR data)" % (t0, t1)
        url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
            {"q": q, "fl[]": ["identifier", "mediatype"], "rows": 200, "output": "json"}, doseq=True)
        status, body = fetch(url, a.delay, max_bytes=5 * 1024 * 1024)
        if status != 200:
            continue
        docs = json.loads(body).get("response", {}).get("docs", [])
        # shortcut: up to PER_DRAW items from one hour window (search is ~6 s a query); items in one hour can
        # share an uploader, so the report states the draw count beside the item count.
        for d in rng.sample(docs, min(a.per_draw, len(docs))):
            ident = d["identifier"]
            tu = "https://archive.org/download/%s/%s_archive.torrent" % (ident, ident)
            rec = st.get(tu, a.delay, extra={"mediatype": d.get("mediatype"), "draw_hour": t0})
            if rec and rec.get("sha256"):
                got += 1
                if got % 50 == 0:
                    log("  %d/%d" % (got, target))
    log("internetarchive: %d torrents in %d draws" % (got, tries))


OFFICIAL = [
    # (label, seed page, regex for .torrent links, regex for sub-pages to follow one level)
    ("ubuntu", "https://releases.ubuntu.com/", r"\.torrent$", r"releases\.ubuntu\.com/\d[\d.]*/$"),
    ("debian", "https://cdimage.debian.org/debian-cd/current/", r"\.torrent$",
     r"/current/[a-z0-9]+/(bt-cd|bt-dvd|bt-bd)/$"),
    ("debian-live", "https://cdimage.debian.org/debian-cd/current-live/amd64/bt-hybrid/", r"\.torrent$", None),
    ("fedora", "https://torrent.fedoraproject.org/torrents/", r"\.torrent$", None),
    ("archlinux", "https://archlinux.org/releng/releases/", r"/torrent/$", r"/releng/releases/\d{4}\.\d\d\.\d\d/$"),
    ("openstreetmap", "https://planet.openstreetmap.org/pbf/", r"\.torrent$", None),
]


def src_official(a):
    """Official project mirrors: .torrent links on each project's own download pages."""
    for label, seed, tor_re, follow_re in OFFICIAL:
        st = Store(a.out, "official-" + label)
        pages = [seed]
        status, body = fetch(seed, a.delay, max_bytes=20 * 1024 * 1024)
        if status != 200:
            log("%s: seed HTTP %s" % (label, status))
            continue
        html = body.decode("utf-8", "replace")
        if follow_re:
            # Debian's arch dirs sit one level above bt-*; walk two hops for it only.
            subs = links(html, seed, r"/current/[a-z0-9]+/$") if label == "debian" else []
            for s in subs:
                s_status, s_body = fetch(s, a.delay, max_bytes=5 * 1024 * 1024)
                if s_status == 200:
                    pages += links(s_body.decode("utf-8", "replace"), s, follow_re)
            pages += links(html, seed, follow_re)
        found = []
        for p in pages:
            if p == seed:
                ph = html
            else:
                p_status, p_body = fetch(p, a.delay, max_bytes=20 * 1024 * 1024)
                if p_status != 200:
                    continue
                ph = p_body.decode("utf-8", "replace")
            found += [u for u in links(ph, p, tor_re) if u not in found]
        if a.limit:
            found = found[: a.limit]
        log("official-%s: %d torrent links" % (label, len(found)))
        for u in found:
            st.get(u, a.delay)


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def main():
    p = argparse.ArgumentParser(
        prog="collect.py",
        description="Download .torrent metainfo files from legitimate public sources for the piece-size survey. "
                    "Metainfo only: no tracker contact, no swarm, no payload. Polite: one request per --delay "
                    "seconds per host. Resumable: URLs already in manifest.jsonl are skipped.",
        epilog="examples:\n  collect.py academic --out data\n  collect.py archive --limit 1000 --seed 2026\n"
               "  collect.py all --out data",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-v", "--version", action="version", version="%(prog)s " + VERSION)
    p.add_argument("source", choices=["academic", "foss", "archive", "official", "all"])
    p.add_argument("--out", default="data", help="output directory (default: data)")
    p.add_argument("--delay", type=float, default=1.0, help="seconds between requests to one host (default 1.0)")
    p.add_argument("--limit", type=int, default=0, help="cap per source (archive default 1000; others: all)")
    p.add_argument("--seed", type=int, default=2026, help="random seed for sampling (default 2026)")
    p.add_argument("--per-draw", type=int, default=5, help="archive: items taken per random hour window (default 5)")
    p.add_argument("--since", default="2024-01-01", help="archive: window start date (default 2024-01-01)")
    p.add_argument("--until", default="2026-12-01", help="archive: window end date (default 2026-12-01)")
    a = p.parse_args()
    if a.delay < 0.5:
        sys.exit("--delay below 0.5 s is not polite; refusing")
    run = {"academic": [src_academic], "foss": [src_foss], "archive": [src_archive], "official": [src_official],
           "all": [src_official, src_foss, src_academic, src_archive]}[a.source]
    for fn in run:
        fn(a)


if __name__ == "__main__":
    main()
