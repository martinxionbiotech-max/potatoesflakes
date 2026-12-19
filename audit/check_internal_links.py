#!/usr/bin/env python3
"""Internal-link audit for potatoesflakes.com production HTML (2026-12-19).

Fetches every sitemap page, extracts internal <a href>, and reports:
- links to www. / http:// (should be 0)
- internal link targets that are not in the sitemap, with their HTTP status
Output: audit/internal-links-2026-12-19.json
"""
import json, re, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
BASE = "https://potatoesflakes.com"
OUT = "/home/ubuntu/work/potatoesflakes/audit/internal-links-2026-12-19.json"
HREF_RE = re.compile(r'<a\b[^>]*\bhref\s*=\s*("([^"]*)"|\'([^\']*)\')', re.I)

crawl = json.load(open("/home/ubuntu/work/potatoesflakes/audit/production-crawl-2026-12-19.json"))
SM = set(crawl["sitemap_urls"])
S = requests.Session()
S.headers.update({"User-Agent": UA})


def page_links(u):
    try:
        r = S.get(u, timeout=25)
        html = r.text
        hrefs = []
        for m in HREF_RE.finditer(html):
            h = (m.group(2) if m.group(2) is not None else m.group(3) or "").strip()
            if h:
                hrefs.append(h)
        return u, hrefs
    except Exception as e:
        return u, ["ERR:" + str(e)]


def main():
    www_links = []
    http_links = []
    external = Counter()
    internal = Counter()
    with ThreadPoolExecutor(max_workers=8) as ex:
        for u, hrefs in ex.map(page_links, sorted(SM)):
            for h in hrefs:
                if h.startswith("ERR:"):
                    continue
                if h.startswith("//"):
                    h = "https:" + h
                full = urljoin(u, h)
                sp = urlsplit(full)
                host = sp.netloc
                if host == "www.potatoesflakes.com":
                    www_links.append((u, h))
                elif host == "potatoesflakes.com":
                    if sp.scheme == "http":
                        http_links.append((u, h))
                    internal[sp.path or "/"] += 1
                else:
                    external[host] += 1
    # check status of internal targets not in sitemap
    targets = [t for t in internal if t not in {urlsplit(x).path for x in SM}]
    print("internal link targets:", len(internal), "not in sitemap:", len(targets))

    def st(p):
        try:
            r = S.get(BASE + p, timeout=20, allow_redirects=False)
            return p, r.status_code, r.headers.get("location")
        except Exception as e:
            return p, "ERR", str(e)[:60]

    with ThreadPoolExecutor(max_workers=8) as ex:
        stats = list(ex.map(st, targets))
    off = [(p, s, l) for p, s, l in stats if s != 200]
    print("non-200 internal link targets:", len(off))
    print(Counter(s for _, s, _ in stats))
    print("sample:", off[:12])
    json.dump({"www_links": www_links[:50], "www_count": len(www_links),
               "http_links": http_links[:50], "http_count": len(http_links),
               "internal_targets": len(internal), "targets_not_in_sitemap": len(targets),
               "non_200_targets": off, "status_counts": dict(Counter(str(s) for _, s, _ in stats)),
               "top_external_hosts": external.most_common(15)},
              open(OUT, "w"), ensure_ascii=False)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
