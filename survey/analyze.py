#!/usr/bin/env python3
"""analyze.py - piece-size statistics over collected .torrent metainfo files.

Version: 0.1.0

Reads one or more collection directories (each holding manifest.jsonl and
torrents/<source>/*.torrent), parses every file with a strict stdlib bdecoder,
de-duplicates by infohash, and writes statistics.csv, report.md and a log-2
scatter chart (piece size against torrent size) as SVG.
"""
import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
import math
import re
import statistics
import sys
from pathlib import Path

VERSION = "0.1.0"
KIB, MIB, GIB = 1024, 1024 ** 2, 1024 ** 3


class BDecodeError(ValueError):
    pass


def bdecode(data):
    """Strict bdecode. Returns (value, info_span) where info_span is the raw byte span of the top-level info dict."""
    spans = {}

    def dec(i, depth, top):
        if depth > 64:
            raise BDecodeError("nesting too deep")
        c = data[i:i + 1]
        if c == b"i":
            j = data.index(b"e", i)
            return int(data[i + 1:j]), j + 1
        if c == b"l":
            i += 1
            out = []
            while data[i:i + 1] != b"e":
                v, i = dec(i, depth + 1, False)
                out.append(v)
            return out, i + 1
        if c == b"d":
            i += 1
            out = {}
            while data[i:i + 1] != b"e":
                k, i = dec(i, depth + 1, False)
                if not isinstance(k, bytes):
                    raise BDecodeError("non-string dict key")
                start = i
                v, i = dec(i, depth + 1, False)
                if top and k == b"info":
                    spans["info"] = (start, i)
                out[k] = v
            return out, i + 1
        if c.isdigit():
            j = data.index(b":", i)
            n = int(data[i:j])
            if n < 0 or j + 1 + n > len(data):
                raise BDecodeError("string overruns data")
            return data[j + 1:j + 1 + n], j + 1 + n
        raise BDecodeError("bad token at %d" % i)

    try:
        v, _ = dec(0, 0, True)
    except (IndexError, ValueError) as e:
        raise BDecodeError(str(e))
    if not isinstance(v, dict):
        raise BDecodeError("top level is not a dict")
    return v, spans.get("info")


def text(b):
    if isinstance(b, bytes):
        try:
            return b.decode("utf-8")
        except UnicodeDecodeError:
            return b.decode("latin-1")
    return "" if b is None else str(b)


def v2_files(tree):
    """Yield file lengths from a BEP 52 file tree."""
    for k, v in tree.items():
        if k == b"" and isinstance(v, dict) and b"length" in v:
            yield v[b"length"]
        elif isinstance(v, dict):
            yield from v2_files(v)


def tool(created_by):
    """Normalize 'created by' to a tool family name, version stripped."""
    s = created_by.strip()
    if not s:
        return "(absent)"
    s = re.sub(r"\(?https?://[^\s)]*\)?", "", s).strip()
    s = s.split("/")[0]  # "Transmission/4.0.6 (...)", "Enhanced-CTorrent/dnh3.3.2"
    s = re.sub(r"\s+v?\d[\w.+-]*.*$", "", s)  # "qBittorrent v4.6.2", "mktorrent 1.1", "py3createtorrent v0.9.5"
    return s.strip(" -_") or created_by.strip()


def parse(path):
    raw = path.read_bytes()
    meta, span = bdecode(raw)
    info = meta.get(b"info")
    if not isinstance(info, dict) or span is None:
        raise BDecodeError("no info dict")
    info_raw = raw[span[0]:span[1]]
    pl = info.get(b"piece length")
    if not isinstance(pl, int) or pl <= 0:
        raise BDecodeError("bad piece length")
    has_v1 = b"pieces" in info
    has_v2 = info.get(b"meta version") == 2 and b"file tree" in info
    version = "hybrid" if has_v1 and has_v2 else ("v2" if has_v2 else "v1")
    if has_v1 and b"files" in info:
        # BEP 47 pad files (attr contains "p") are excluded so v1, v2 and hybrid copies of one content agree
        lengths = [f[b"length"] for f in info[b"files"] if "p" not in text(f.get(b"attr", b""))]
        total = sum(lengths)
        nfiles = len(lengths)
    elif has_v1:
        total, nfiles = info[b"length"], 1
    else:
        lengths = list(v2_files(info[b"file tree"]))
        total, nfiles = sum(lengths), len(lengths)
    npieces = len(info[b"pieces"]) // 20 if has_v1 else math.ceil(total / pl) if total else 0
    cd = meta.get(b"creation date")
    cdate = ""
    if isinstance(cd, int) and 978307200 <= cd < 4102444800:  # 2001-01-01 (BitTorrent's year) to 2100
        cdate = dt.datetime.fromtimestamp(cd, dt.timezone.utc).date().isoformat()
    created_by = text(meta.get(b"created by", b""))
    return {
        "infohash_v1": hashlib.sha1(info_raw).hexdigest() if has_v1 else "",
        "infohash_v2": hashlib.sha256(info_raw).hexdigest() if has_v2 else "",
        "version": version,
        "piece_length": pl,
        "total_size": total,
        "num_pieces": npieces,
        "num_files": nfiles,
        "created_by": created_by,
        "tool": tool(created_by),
        "creation_date": cdate,
        "private": int(info.get(b"private", 0) == 1),
        "web_seeds": int(b"url-list" in meta),
        "name": text(info.get(b"name", b""))[:120],
    }


def hsize(n):
    for unit, d in (("GiB", GIB), ("MiB", MIB), ("KiB", KIB)):
        if n >= d and n % d == 0:
            return "%d %s" % (n // d, unit)
    if n & (n - 1) == 0 or n < KIB:
        return "%d B" % n
    for unit, d in (("GiB", GIB), ("MiB", MIB), ("KiB", KIB)):
        if n >= d:
            return "%.1f %s" % (n / d, unit)
    return "%d B" % n


def hpiece(n):
    """Piece lengths: exact power-of-two units, otherwise the exact byte count."""
    return hsize(n) if n & (n - 1) == 0 else "{:,} bytes".format(n)


BANDS = [(0, 512 * MIB, "< 512 MiB"), (512 * MIB, GIB, "512 MiB to 1 GiB"), (GIB, 4 * GIB, "1 to 4 GiB"),
         (4 * GIB, 10 * GIB, "4 to 10 GiB"), (10 * GIB, 50 * GIB, "10 to 50 GiB"), (50 * GIB, 1 << 62, ">= 50 GiB")]


def band(n):
    for lo, hi, label in BANDS:
        if lo <= n < hi:
            return label
    return BANDS[-1][2]


def pct(a, b):
    return "%.1f%%" % (100.0 * a / b) if b else "n/a"


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def svg_scatter(rows, path, sources):
    """Log-2 scatter: x = torrent size, y = piece length; one colour per source."""
    W, H, L, B, T, R = 900, 560, 80, 60, 30, 190
    xs = [math.log2(max(r["total_size"], 1)) for r in rows]
    ys = [math.log2(r["piece_length"]) for r in rows]
    x0, x1 = math.floor(min(xs)), math.ceil(max(xs))
    y0, y1 = math.floor(min(ys)), math.ceil(max(ys))
    sx = lambda v: L + (v - x0) / max(x1 - x0, 1) * (W - L - R)
    sy = lambda v: H - B - (v - y0) / max(y1 - y0, 1) * (H - B - T)
    palette = ["#2a6fdb", "#e07b00", "#1a9e55", "#c4314b", "#7a4fc9", "#8a6d00", "#0096a8", "#222222", "#e05fb0",
               "#7fb800"]
    col = {s: palette[i % len(palette)] for i, s in enumerate(sources)}
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" font-family="sans-serif" font-size="12">' % (W, H),
           '<rect width="100%" height="100%" fill="white"/>']
    for e in range(y0, y1 + 1):
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#e5e5e5"/>' % (L, W - R, sy(e), sy(e)))
        out.append('<text x="%d" y="%.1f" text-anchor="end" dominant-baseline="middle">%s</text>' % (L - 6, sy(e), hsize(2 ** e)))
    for e in range(x0 + (-x0) % 5, x1 + 1, 5):  # one label every 5 powers of two keeps the axis legible
        out.append('<line y1="%d" y2="%d" x1="%.1f" x2="%.1f" stroke="#eeeeee"/>' % (T, H - B, sx(e), sx(e)))
        out.append('<text x="%.1f" y="%d" text-anchor="middle">%s</text>' % (sx(e), H - B + 18, hsize(2 ** e)))
    out.append('<text x="%d" y="%d" text-anchor="middle">Torrent size (log 2)</text>' % ((L + W - R) // 2, H - 15))
    out.append('<text transform="translate(18,%d) rotate(-90)" text-anchor="middle">Piece length (log 2)</text>' % ((T + H - B) // 2))
    for r, x, y in zip(rows, xs, ys):
        jitter = ((int(r["key"][:4], 16) % 100) - 50) / 400.0
        out.append('<circle cx="%.1f" cy="%.1f" r="2.4" fill="%s" fill-opacity="0.45"/>' % (sx(x), sy(y + jitter), col[r["source"]]))
    for i, s in enumerate(sources):
        y = T + 10 + i * 20
        out.append('<circle cx="%d" cy="%d" r="5" fill="%s"/><text x="%d" y="%d" dominant-baseline="middle">%s</text>'
                   % (W - R + 15, y, col[s], W - R + 26, y, s))
    out.append("</svg>")
    path.write_text("\n".join(out))


def main():
    p = argparse.ArgumentParser(prog="analyze.py", description=(
        "Parse collected .torrent files (v1, v2 and hybrid), de-duplicate by infohash, and write statistics.csv, "
        "report.md and piece-size-vs-torrent-size.svg."),
        epilog="example:\n  analyze.py data data_ia --out results", formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-v", "--version", action="version", version="%(prog)s " + VERSION)
    p.add_argument("dirs", nargs="+", help="collection directories (each with manifest.jsonl)")
    p.add_argument("--out", default="results", help="output directory (default: results)")
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    fetched = collections.Counter()
    failed = collections.Counter()
    files = []
    for d in map(Path, a.dirs):
        for line in (d / "manifest.jsonl").read_text().splitlines():
            rec = json.loads(line)
            if rec.get("sha256"):
                fetched[rec["source"]] += 1
                files.append((rec["source"], d / "torrents" / rec["source"] / (rec["sha256"] + ".torrent"), rec))
            elif not rec["url"].endswith(".zip"):
                failed[rec["source"]] += 1

    unique, bad, dup = {}, collections.Counter(), collections.Counter()
    for source, path, rec in files:
        try:
            r = parse(path)
        except (BDecodeError, KeyError, TypeError, OSError):
            bad[source] += 1
            continue
        key = r["infohash_v1"] or r["infohash_v2"]
        if key in unique:
            dup[source] += 1
            continue
        r.update(key=key, source=source, url=rec["url"] + ("#" + rec["member"] if rec.get("member") else ""))
        unique[key] = r
    # Second pass: one row per content. A publisher that issues the same content as v1, v2 and hybrid
    # torrents (FOSS Torrents does) yields three infohashes; keep one, preferring hybrid, then v1.
    pref = {"hybrid": 0, "v1": 1, "v2": 2}
    content, variants = {}, collections.Counter()
    for r in sorted(unique.values(), key=lambda r: pref[r["version"]]):
        ck = (r["name"], r["total_size"])
        variants[r["source"]] += 1
        if ck in content:
            dup[r["source"]] += 1
            if content[ck]["piece_length"] != r["piece_length"]:
                content[ck]["variant_piece_differs"] = 1
            continue
        r["variant_piece_differs"] = 0
        content[ck] = r
    rows = sorted(content.values(), key=lambda r: (r["source"], r["total_size"]))
    if not rows:
        sys.exit("no parsable torrents")
    sources = sorted({r["source"] for r in rows})

    cols = ["source", "infohash_v1", "infohash_v2", "version", "piece_length", "total_size", "num_pieces", "num_files",
            "creation_date", "created_by", "tool", "private", "web_seeds", "variant_piece_differs", "name", "url"]
    with (out / "statistics.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    svg_scatter(rows, out / "piece-size-vs-torrent-size.svg", sources)

    n = len(rows)
    md = ["# BitTorrent piece-size survey", "",
          "Generated %s by analyze.py %s from %d unique torrents." % (dt.date.today().isoformat(), VERSION, n), ""]

    md += ["## Sample", "",
           "Duplicates are counted in two passes: the same infohash, then the same content (name and size, pad files "
           "excluded) published under another infohash, such as v1, v2 and hybrid copies of one release. "
           "Each content counts once. Unique-infohash torrents before the content pass: %d." % sum(variants.values()),
           ""]
    srows = []
    for s in sources:
        rs = [r for r in rows if r["source"] == s]
        dates = sorted(r["creation_date"] for r in rs if r["creation_date"])
        srows.append([s, fetched[s], failed[s], bad[s], dup[s], len(rs),
                      (dates[0] + " to " + dates[-1]) if dates else "n/a", pct(len(dates), len(rs))])
    md.append(table(["Source", "Files fetched", "Fetch failures", "Unparsable", "Duplicates", "Unique",
                     "Creation dates", "Dated"], srows))

    sizes = sorted({r["piece_length"] for r in rows})
    md += ["", "## Piece length by source (count of unique torrents)", ""]
    prow = []
    for pl in sizes:
        c = [sum(1 for r in rows if r["piece_length"] == pl and r["source"] == s) for s in sources]
        tot = sum(c)
        prow.append([hpiece(pl)] + c + [tot, pct(tot, n)])
    md.append(table(["Piece length"] + sources + ["All", "Share"], prow))

    md += ["", "## The 2016 claims measured again", ""]
    small = [r for r in rows if r["total_size"] < GIB]
    big = [r for r in rows if r["total_size"] > 10 * GIB]
    s256 = sum(1 for r in small if r["piece_length"] == 256 * KIB)
    big2 = sum(1 for r in big if r["piece_length"] >= 2 * MIB)
    md.append(table(["Claim in 2016 (169 torrents, legittorrents.info)", "2016", "This sample"], [
        ["Torrents under 1 GiB", "44%", "%d of %d (%s)" % (len(small), n, pct(len(small), n))],
        ["Under 1 GiB with a 256 KiB piece", "71 of 76 (93%)", "%d of %d (%s)" % (s256, len(small), pct(s256, len(small)))],
        ["Torrents over 10 GiB", "7%", "%d of %d (%s)" % (len(big), n, pct(len(big), n))],
        ["Over 10 GiB with a piece of 2 MiB or more", "all", "%d of %d (%s)" % (big2, len(big), pct(big2, len(big)))],
    ]))
    md += ["", "## 256 KiB share by creation year", ""]
    yrow = []
    for lo, hi, label in [("2001", "2016", "2001 to 2015"), ("2016", "2020", "2016 to 2019"),
                          ("2020", "2024", "2020 to 2023"), ("2024", "2100", "2024 to 2026"), ("", "", "Undated")]:
        rs = [r for r in rows if (lo <= r["creation_date"][:4] < hi if lo else not r["creation_date"])]
        if rs:
            c = sum(1 for r in rs if r["piece_length"] == 256 * KIB)
            yrow.append([label, len(rs), "%d (%s)" % (c, pct(c, len(rs))),
                         hpiece(statistics.median_low(r["piece_length"] for r in rs)),
                         hsize(statistics.median_low(r["total_size"] for r in rs))])
    md.append(table(["Created", "Torrents", "At 256 KiB", "Median piece", "Median size"], yrow))

    md += ["", "## Piece length by torrent size (all sources)", ""]
    brow = []
    for lo, hi, label in BANDS:
        rs = [r for r in rows if lo <= r["total_size"] < hi]
        if not rs:
            continue
        cnt = collections.Counter(r["piece_length"] for r in rs)
        mode, mc = cnt.most_common(1)[0]
        brow.append([label, len(rs), pct(len(rs), n), hpiece(statistics.median_low(r["piece_length"] for r in rs)),
                     "%s (%s)" % (hpiece(mode), pct(mc, len(rs))), pct(cnt.get(256 * KIB, 0), len(rs)),
                     hpiece(min(cnt)) + " to " + hpiece(max(cnt))])
    md.append(table(["Torrent size", "Torrents", "Share", "Median piece", "Most common piece", "At 256 KiB", "Range"], brow))

    md += ["", "## Piece length by source and torrent size (median piece length)", ""]
    mrow = []
    for s in sources:
        line = [s]
        for lo, hi, label in BANDS:
            rs = [r["piece_length"] for r in rows if r["source"] == s and lo <= r["total_size"] < hi]
            line.append("%s (n=%d)" % (hpiece(statistics.median_low(rs)), len(rs)) if rs else "")
        mrow.append(line)
    md.append(table(["Source"] + [b[2] for b in BANDS], mrow))

    md += ["", "## Creating tool (from the 'created by' key)", ""]
    tcount = collections.Counter(r["tool"] for r in rows)
    trow = []
    for t, c in tcount.most_common(25):
        rs = [r for r in rows if r["tool"] == t]
        trow.append([t.replace("|", "/"), c, pct(c, n), ", ".join(sorted({r["source"] for r in rs})),
                     hpiece(statistics.median_low(r["piece_length"] for r in rs)),
                     int(statistics.median(r["num_pieces"] for r in rs))])
    md.append(table(["Tool", "Torrents", "Share", "Sources", "Median piece", "Median pieces"], trow))

    md += ["", "## Pieces per torrent", ""]
    np_ = sorted(r["num_pieces"] for r in rows)
    md.append(table(["Statistic", "Value"], [
        ["Median pieces per torrent", int(statistics.median(np_))],
        ["10th to 90th percentile", "%d to %d" % (np_[n // 10], np_[(9 * n) // 10])],
        ["Most pieces", "%d (%s, piece %s)" % ((lambda r: (r["num_pieces"], hsize(r["total_size"]), hpiece(r["piece_length"])))(max(rows, key=lambda r: r["num_pieces"])))],
        ["Largest torrent", "%s (piece %s)" % ((lambda r: (hsize(r["total_size"]), hpiece(r["piece_length"])))(max(rows, key=lambda r: r["total_size"])))],
    ]))

    md += ["", "## Format details", ""]
    vc = collections.Counter(r["version"] for r in rows)
    pow2 = sum(1 for r in rows if r["piece_length"] & (r["piece_length"] - 1) == 0)
    md.append(table(["Property", "Torrents", "Share"], [
        ["v1 only", vc["v1"], pct(vc["v1"], n)], ["Hybrid v1+v2 (BEP 52)", vc["hybrid"], pct(vc["hybrid"], n)],
        ["v2 only", vc["v2"], pct(vc["v2"], n)], ["Power-of-two piece length", pow2, pct(pow2, n)],
        ["Exactly 250 KB (256,000 bytes)", sum(1 for r in rows if r["piece_length"] == 256000), ""],
        ["Exactly 256 KiB (262,144 bytes)", sum(1 for r in rows if r["piece_length"] == 256 * KIB),
         pct(sum(1 for r in rows if r["piece_length"] == 256 * KIB), n)],
        ["Private flag set", sum(r["private"] for r in rows), pct(sum(r["private"] for r in rows), n)],
        ["Web seeds (url-list)", sum(r["web_seeds"] for r in rows), pct(sum(r["web_seeds"] for r in rows), n)],
    ]))
    (out / "report.md").write_text("\n".join(md) + "\n")
    print("%d unique torrents from %d sources -> %s" % (n, len(sources), out))


if __name__ == "__main__":
    main()
