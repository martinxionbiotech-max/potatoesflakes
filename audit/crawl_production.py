#!/usr/bin/env python3
"""Production crawl for potatoesflakes.com domain audit (2026-12-19).

Fetches every URL in the live sitemap plus a list of probe URLs, and records
status / redirect chain / canonical / noindex / hreflang / title / description.
Output: audit/production-crawl-2026-12-19.json
"""
import json, re, time, sys
from concurrent.futures import ThreadPoolExecutor
import requests

BASE = "https://potatoesflakes.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
OUT = "/home/ubuntu/work/potatoesflakes/audit/production-crawl-2026-12-19.json"

PROBES = [
    "https://potatoesflakes.com/",
    "https://www.potatoesflakes.com/",
    "https://www.potatoesflakes.com/about-us/",
    "https://www.potatoesflakes.com/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/",
    "https://www.potatoesflakes.com/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/?utm_source=audit&x=1",
    "http://www.potatoesflakes.com/about-us/?a=1",
    "http://potatoesflakes.com/about-us/?a=1",
    "https://potatoesflakes.com/fa/how-to-cook-spring-onion-potato-soup/",
    "https://potatoesflakes.com/zh-tw/the-latest-national-standard-for-potato-flakes-in-china-in-2024-effective-from-may-14th/",
    "https://potatoesflakes.com/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/",
]

S = requests.Session()
S.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})

LINK_RE = re.compile(r"<link\b[^>]*>", re.I)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
META_RE = re.compile(r"<meta\b[^>]*>", re.I)
ATTR_RE = re.compile(r"([a-zA-Z:-]+)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)")
HREFLANG_RE = re.compile(r"<link\b[^>]*hreflang\s*=[^>]*>", re.I)


def attrs(tag):
    out = {}
    for k, v in ATTR_RE.findall(tag):
        out[k.lower()] = v.strip("\"'")
    return out


def probe(url):
    rec = {"url": url}
    try:
        t0 = time.time()
        r = S.get(url, timeout=25, allow_redirects=True)
        rec["elapsed"] = round(time.time() - t0, 2)
        rec["status"] = r.status_code
        rec["final_url"] = r.url
        rec["redirects"] = len(r.history)
        rec["history"] = [{"status": h.status_code, "url": h.url,
                           "location": h.headers.get("location")} for h in r.history]
        rec["x_robots"] = r.headers.get("x-robots-tag")
        html = r.text
        rec["bytes"] = len(html)
        rec["noindex_meta"] = None
        can, hl = [], []
        for m in LINK_RE.finditer(html):
            a = attrs(m.group(0))
            rel = a.get("rel", "").lower()
            if rel == "canonical":
                can.append(a.get("href"))
            if "hreflang" in a:
                hl.append([a.get("hreflang"), a.get("href")])
        for m in META_RE.finditer(html):
            a = attrs(m.group(0))
            if (a.get("name") or "").lower() == "robots":
                rec["noindex_meta"] = a.get("content")
            if (a.get("name") or "").lower() == "description":
                rec["description"] = a.get("content", "")
            if a.get("property") == "og:url":
                rec["og_url"] = a.get("content")
        m = TITLE_RE.search(html)
        rec["title"] = re.sub(r"\s+", " ", m.group(1)).strip() if m else None
        rec["canonical"] = can
        rec["hreflang"] = hl
        m = re.search(r'<html[^>]*\blang\s*=\s*"([^"]+)"', html, re.I)
        rec["html_lang"] = m.group(1) if m else None
        rec["has_hreflang"] = "hreflang" in html
        rec["text_tokens"] = len(re.sub(r"<[^>]+>", " ", html).split())
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"
    return rec


def main():
    sm = S.get(BASE + "/sitemap-0.xml", timeout=30).text
    urls = re.findall(r"<loc>([^<]+)</loc>", sm)
    print("sitemap urls", len(urls))
    all_urls = urls + [p for p in PROBES if p not in urls]
    out = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, rec in enumerate(ex.map(probe, all_urls)):
            out[rec["url"]] = rec
            if (i + 1) % 200 == 0:
                print("done", i + 1, flush=True)
    json.dump({"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "sitemap_urls": urls, "pages": out},
              open(OUT, "w"), ensure_ascii=False)
    print("wrote", OUT, len(out))


if __name__ == "__main__":
    main()
