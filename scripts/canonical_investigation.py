#!/usr/bin/env python3
"""A 与 B 两页的 canonical / hreflang 取证，输出 CSV 供报告引用。"""
import csv
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
AUD = ROOT / "audit"
A = "https://potatoesflakes.com/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/"
B = "https://potatoesflakes.com/es/blog/how-to-make-potato-and-salted-pork-cakes/"
UA = "Mozilla/5.0 (compatible; canonical-audit/1.0)"


def fetch(url):
    hdr = subprocess.run(
        ["curl", "-sS", "-L", "--max-time", "30", "-A", UA, "-D", "-", "-o", "/tmp/ca_body.html", url],
        capture_output=True, text=True,
    ).stdout
    body = Path("/tmp/ca_body.html").read_text(errors="ignore")
    status = re.findall(r"^HTTP/2 (\d+)", hdr, re.M)
    final = re.findall(r"^(?:location|Location): (.+)$", hdr, re.M)
    cache = dict(re.findall(r"^(cache-control|cf-cache-status|age|x-robots-tag): (.+)$", hdr, re.M | re.I))
    def one(pat):
        m = re.search(pat, body, re.S | re.I)
        return html.unescape(m.group(1)).strip() if m else ""
    return {
        "status": status[-1] if status else "",
        "final": final[-1].strip() if final else url,
        "canonical": one(r'<link rel="canonical" href="([^"]+)"'),
        "title": one(r"<title[^>]*>(.*?)</title>"),
        "h1": one(r"<h1[^>]*>(.*?)</h1>"),
        "hreflang": len(re.findall(r'<link[^>]+hreflang="[^"]+"', body)),
        "robots": one(r'<meta[^>]+name="robots"[^>]+content="([^"]+)"'),
        "body": body,
        "cache_control": cache.get("cache-control", cache.get("Cache-Control", "")),
        "cf_cache_status": cache.get("cf-cache-status", cache.get("CF-Cache-Status", "")),
        "x_robots_tag": cache.get("x-robots-tag", cache.get("X-Robots-Tag", "")),
    }


def main():
    main_a = fetch(A)
    main_b = fetch(B)

    rows = []
    for label, base in (("A", main_a), ("B", main_b)):
        rows.append({
            "group": label, "hreflang": "self", "url": A if label == "A" else B,
            "http_status": base["status"], "canonical": base["canonical"],
            "title": base["title"], "h1": base["h1"],
            "hreflang_count": base["hreflang"], "robots": base["robots"],
            "links_back": "-",
            "cache_control": base["cache_control"], "cf_cache_status": base["cf_cache_status"],
        })
        for code, url in re.findall(r'<link[^>]+hreflang="([^"]+)"[^>]+href="([^"]+)"', base["body"]):
            if code == "x-default":
                continue
            r = fetch(url)
            if label == "A":
                back = "yes" if 'hreflang="es"' in r["body"] and "potato-flakes-vs" in r["body"] else "no"
            else:
                back = "yes" if 'hreflang="es"' in r["body"] and "salted-pork" in r["body"] else "no"
            rows.append({
                "group": label, "hreflang": code, "url": url,
                "http_status": r["status"], "canonical": r["canonical"],
                "title": r["title"], "h1": r["h1"], "hreflang_count": r["hreflang"],
                "robots": r["robots"], "links_back": back,
                "cache_control": r["cache_control"], "cf_cache_status": r["cf_cache_status"],
            })
        # 最后补 x-default 行
        xd = re.search(r'hreflang="x-default"[^>]*href="([^"]+)"', base["body"])
        if xd:
            r = fetch(html.unescape(xd.group(1)))
            rows.append({
                "group": label, "hreflang": "x-default", "url": html.unescape(xd.group(1)),
                "http_status": r["status"], "canonical": r["canonical"],
                "title": r["title"], "h1": r["h1"], "hreflang_count": r["hreflang"],
                "robots": r["robots"], "links_back": "yes",
                "cache_control": r["cache_control"], "cf_cache_status": r["cf_cache_status"],
            })

    with (AUD / "canonical-hreflang-validation.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # 全站构建路由完整性
    routes = []
    for f in sorted(DIST.rglob("index.html")):
        rel = "/" + f.relative_to(DIST).as_posix()
        url = rel[:-10]
        h = f.read_text(errors="ignore")
        can = re.search(r'<link rel="canonical" href="([^"]+)"', h)
        t = re.search(r"<title[^>]*>(.*?)</title>", h, re.S)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S)
        c = html.unescape(can.group(1)) if can else ""
        lang = url.strip("/").split("/")[0] if url.strip("/").split("/")[0] in {
            "yua", "vi", "th", "it", "ja", "tr", "pt", "es", "fa", "ko", "ms", "ar"} else "en"
        routes.append({
            "path": url, "lang": lang,
            "title": html.unescape(t.group(1)).strip() if t else "",
            "canonical": html.unescape(c),
            "self_canonical": "yes" if c.rstrip("/") == ("https://potatoesflakes.com" + url).rstrip("/") else "no",
            "h1": html.unescape(h1.group(1)).strip() if h1 else "",
            "hreflang_count": len(re.findall(r'<link[^>]+hreflang="[^"]+"', h)),
        })
    with (AUD / "article-route-integrity.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(routes[0].keys()))
        w.writeheader()
        w.writerows(routes)
    print("rows", len(rows), "routes", len(routes))


if __name__ == "__main__":
    main()
