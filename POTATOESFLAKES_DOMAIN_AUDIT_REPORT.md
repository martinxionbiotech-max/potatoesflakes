# potatoesflakes.com — Production Domain Audit & 301 Redirect Report

**Audit date:** 2026-12-19 (UTC)
**Site:** https://potatoesflakes.com (apex, canonical) — https://www.potatoesflakes.com (alias)
**Repo:** `github.com/martinxionbiotech-max/potatoesflakes` (Astro 5.18.2 → Cloudflare Pages)
**Audit commit (after fixes):** `051e5ce` (previous: `fe8cd9a`)
**Scope:** DNS, HTTPS/HTTP, redirects, canonical, sitemap, robots, hreflang, legacy WordPress URLs, production crawl

---

## 0. Executive summary

| Area | Result |
|---|---|
| Canonical hostname | **https://potatoesflakes.com** (apex) — confirmed |
| www → apex 301 | ✅ live (`functions/_middleware.js`, 1 hop for `https://www…`, path + query preserved) |
| http → https 301 | ✅ live (Cloudflare edge) |
| Sitemap (1,092 URLs) | ✅ 1,092/1,092 HTTP 200, all apex/https, no redirects, no noindex, no duplicates |
| Canonical tags | ✅ 1,092/1,092 exactly one, self-referencing, apex only |
| Hreflang | ✅ 14 alternates on every page; 100% reciprocal; x-default present; no 404 targets |
| Internal links | ✅ 0 to www, 0 to http, 0 to redirected URLs, 0 broken |
| **Legacy 301 rules** | ⚠️ **Only 167 of 627 `_redirects` rules were being applied** (460 returned 404) → fixed, now **629/629 = 301** |
| SSL/TLS | ✅ Google Trust Services WE1 certs for both hosts, valid to Feb 2027, TLS 1.3 |

**Root cause found and fixed in this audit:** the `_redirects` file had a dynamic rule
(`/zh/*  /yua/:splat  301`) placed at rule #68. Cloudflare Pages counts **every rule
after the first dynamic rule** toward its 100-dynamic-rule budget; once the budget is
exhausted, **the rest of the file is silently skipped**. 67 static rules before it +
100 from the dynamic budget = 167 applied; the remaining **460 static 301 rules never
fired** (they returned 404). Moving the dynamic rule to the end of the file and
re-running the build restored all of them. Two historical URLs from the GSC 404 list
now also 301 to their correct equivalents.

---

## 1. Initial production environment status

| Item | Value |
|---|---|
| Hosting | Cloudflare Pages (custom domains: apex + www), `server: cloudflare`, `cf-cache-status: DYNAMIC` |
| Pages Functions | `functions/_middleware.js` — 301 www → apex (added 2026-12-12, `b6ab4d1`) |
| Framework | Astro 5.18.2, `site: https://potatoesflakes.com`, `trailingSlash: always` |
| Routes | 1,134 built pages → 1,092 indexable (sitemap) + 42 noindex (3 cart-flow + 39 `/category/*`) |
| Languages | 13 locales: en (root), ar, es, fa, it, ja, ko, ms, pt, th, tr, vi, yua (zh-Hant) |
| robots.txt | `User-agent: * / Allow: /` + `Sitemap: https://potatoesflakes.com/sitemap-index.xml` |
| Response time | Crawl 1,092 URLs: median 0.12 s, p95 0.24 s, max 0.53 s (full response) |
| Crawl result | 1,092/1,092 HTTP 200; 0 redirects in sitemap; 0 403; 0 5xx |

### What was broken at the start of this audit (pre-fix)

| Check | Before |
|---|---|
| `_redirects` rules applied | **167 / 627** (460 → 404) |
| `/fa/how-to-cook-spring-onion-potato-soup/` | **404** |
| `/zh-tw/the-latest-national-standard-for-potato-flakes-in-china-in-2024-effective-from-may-14th/` | **404** |
| `/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/` | 200, self-canonical ✅ |

All other signals (canonical, hreflang, sitemap, robots, meta robots, internal links,
HTTPS/TLS, www→apex 301) were already healthy before the fixes.

---

## 2. DNS configuration findings

| Record | Value | Notes |
|---|---|---|
| NS | `ryleigh.ns.cloudflare.com`, `justin.ns.cloudflare.com` | Cloudflare DNS |
| apex A | `104.21.77.149`, `172.67.209.79` | Cloudflare proxy (orange) |
| apex AAAA | `2606:4700:3035::6815:4d95`, `2606:4700:3032::ac43:d14f` | Cloudflare proxy |
| www A | `104.21.77.149`, `172.67.209.79` | Same anycast IPs as apex → same Pages project |
| www AAAA | `2606:4700:3035::6815:4d95`, `2606:4700:3032::ac43:d14f` | Cloudflare proxy |
| TXT (apex) | `google-site-verification=fC0dzPbf66bUB3N2snFYQFLvALre2qAa1SrUyz4ZJMA` | Keep (GSC verification) |
| TXT (apex) | `google-site-verification=KR-ixJnyztWT8NiBQXcrSgIOrPf7syBMhJtv0_DxqyU` | Keep (GSC verification) |
| TXT (apex) | `v=spf1 include:spf.mail.qq.com ~all` | Mail SPF (QQ Enterprise) |
| TXT `_dmarc` | `v=DMARC1; p=none; rua=mailto:mailauth-reports@qq.com` | DMARC monitoring only |
| MX | `5 mxbiz1.qq.com`, `10 mxbiz2.qq.com` | QQ Enterprise Mail |
| CAA | (none) | No CAA restriction |

**Findings:** no DNS conflicts; no records were changed. The apex is flattened to
Cloudflare anycast A/AAAA (proxy), www is the same Pages deployment — hence the
host-level 301 is implemented in the Pages middleware, not in DNS. TXT verification
records and mail records were left untouched.

---

## 3. HTTP and HTTPS redirect matrix (after fixes, 2026-12-19)

| URL | 1st response | Location | Hops | Final |
|---|---|---|---|---:|
| `http://potatoesflakes.com/` | 301 | `https://potatoesflakes.com/` | 1 | 200 |
| `https://potatoesflakes.com/` | 200 | — | 0 | 200 |
| `http://www.potatoesflakes.com/` | 301 | `https://www.potatoesflakes.com/` | 2 | 200 → `https://potatoesflakes.com/` |
| `https://www.potatoesflakes.com/` | 301 | `https://potatoesflakes.com/` | 1 | 200 |
| `https://www.potatoesflakes.com/about-us/` | 301 | `https://potatoesflakes.com/about-us/` | 1 | 200 |
| `https://www.potatoesflakes.com/about-us/?a=1&b=2` | 301 | `https://potatoesflakes.com/about-us/?a=1&b=2` | 1 | 200 |
| `https://www.potatoesflakes.com/es/blog/…?utm_source=x&a=1` | 301 | `https://potatoesflakes.com/es/blog/…?utm_source=x&a=1` | 1 | 200 |
| `http://potatoesflakes.com/about-us/?a=1` | 301 | `https://potatoesflakes.com/about-us/?a=1` | 1 | 200 |

- **Path, query string and URL encoding are preserved** (verified with query strings + multilingual paths).
- **No redirect loops** (curl `-L --max-redirs 10` reaches 200 in all cases).
- **https://www → apex is exactly one redirect** (301), as required.
- `http://www` takes **two hops**: Cloudflare's edge HTTP→HTTPS 301 fires first
  (`http://www…` → `https://www…`), then the Pages middleware returns 301 to apex.
  This is Cloudflare's standard HTTP→HTTPS layer; per the brief ("if HTTP-to-HTTPS is
  already handled correctly by Cloudflare, do not introduce an unnecessary additional
  redirect layer") no extra layer was added. Optional single-hop upgrade: a Cloudflare
  Redirect Rule `http.host eq "www.potatoesflakes.com"` → `https://potatoesflakes.com`
  (dashboard) — see §13.
- Legacy `_redirects` destinations are relative path locations (e.g.
  `location: /fa/blog/how-to-cook-spring-onion-potato-soup/`); valid per RFC 7231 and
  resolved by clients/Google against the apex host.

---

## 4. SSL/TLS findings

| Item | apex | www |
|---|---|---|
| Certificate subject | `CN = potatoesflakes.com` | `CN = www.potatoesflakes.com` |
| Issuer | Google Trust Services, WE1 | Google Trust Services, WE1 |
| Validity | 2026-11-03 → 2027-02-01 | 2026-11-10 → 2027-02-08 |
| SAN | `DNS:potatoesflakes.com` | `DNS:www.potatoesflakes.com` |
| Verification (`curl %{ssl_verify_result}`) | 0 (OK) | 0 (OK) |
| Negotiated protocol | TLS 1.3 (`TLS_AES_256_GCM_SHA384`) | TLS 1.3 |

- HTTP/2 and HTTP/3 (`alt-svc: h3=":443"`) advertised.
- No HSTS header (`strict-transport-security`) is sent — not required for the fix, noted in §13.

---

## 5. Canonical audit results

- **1,092 / 1,092** sitemap pages have **exactly one** `<link rel="canonical">`.
- **1,092 / 1,092** canonical URLs equal the page's own URL (self-referencing), use
  `https://potatoesflakes.com/…`, and never contain `www.` (0 instances).
- `og:url` matches the canonical on all sampled pages; JSON-LD `@id`/`url` follow the canonical.
- The 42 non-sitemap pages (`/cart/`, `/checkout/`, `/my-account/` + 39 `/category/*`
  pages) carry `<meta name="robots" content="noindex, nofollow">` and are excluded from the sitemap.
- No canonical points to a redirecting URL (verified against the 629-rule 301 set).

---

## 6. Sitemap and robots.txt results

**Sitemap**
- `https://potatoesflakes.com/sitemap-index.xml` → single child `sitemap-0.xml` (lastmod 2026-12-12T07:29:46Z).
- **1,092 URLs**, all `https://potatoesflakes.com/…` (0 http, 0 www), 0 duplicates.
- Every URL returns **HTTP 200**; 0 redirects; 0 404/403; 0 noindex; all self-canonical.
- `lastmod` present on every entry (build time).
- `/sitemap.xml` returns 404 by design — the declared sitemap is `sitemap-index.xml` (robots.txt points to it).
- Excluded as intended: cart/checkout/my-account and duplicate `/category/*` routes.

**robots.txt**
```
User-agent: *
Allow: /

Sitemap: https://potatoesflakes.com/sitemap-index.xml
```
- No `Disallow` rules; no important path blocked. Sitemap declaration points to the live index.

**Meta robots / headers**
- `noindex`: only the 42 non-sitemap pages above; **0 sitemap pages** carry noindex/nofollow.
- `X-Robots-Tag` header: **0 / 1,092** pages.

---

## 7. Hreflang audit results

- Every one of the 1,092 pages emits **14 alternates**: `en` + 12 locale codes + `yua`→`zh-yue` (Cantonese, `html lang="zh-Hant"`) + `x-default`.
- **Reciprocity: 100%** — for every hreflang link A→B, B's hreflang set links back to A (0 violations).
- **0 hreflang targets are 404 or redirects** — all 1,092 targets are in the sitemap and return 200.
- `x-default` is present on all pages and points to the English (unprefixed) version.
- Language counts balanced: 84 pages per language × 13 = 1,092.

---

## 8. Historical WordPress migration issues

| Old URL (previously reported) | Before this audit | After fix |
|---|---|---|
| `/fa/how-to-cook-spring-onion-potato-soup/` | **404** (rule existed in `_redirects` line 314 but was silently dropped — see §0) | **301** → `/fa/blog/how-to-cook-spring-onion-potato-soup/` (200) |
| `/zh-tw/the-latest-national-standard-for-potato-flakes-in-china-in-2024-effective-from-may-14th/` | **404** (no rule existed; old WP `zh-tw` locale prefix) | **301** → `/yua/blog/the-latest-national-standard-for-potato-flakes-in-china-in-2024-effective-from-may-14th/` (200) |
| `/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/` | 200, self-canonical | 200, self-canonical (unchanged) |

Additional legacy rules added: `/zh-tw/` → `/yua/` (301).
The pre-existing `/zh/` → `/yua/` and `/zh/*` → `/yua/:splat` rules remain and work.

**Legacy coverage now:** 629 legacy/dynamic rules in `public/_redirects`, **629/629 return 301**
with the expected destination (the 460 previously dropped static rules now fire). No
"redirect everything to homepage" behaviour; 404s are preserved for genuinely missing URLs.

---

## 9. All modifications performed

1. **`public/_redirects`**
   - Moved the dynamic rule `/zh/*  /yua/:splat  301` from line 87 to the very end of the file
     (below all static rules), with a comment explaining the Cloudflare Pages 100-dynamic-rule budget.
   - Added `/zh-tw/the-latest-national-standard-…/` → `/yua/blog/the-latest-national-standard-…/` (301)
     and `/zh-tw/` → `/yua/` (301) — placed before the dynamic rule.
   - Net: 626 static + 1 dynamic → **628 static + 1 dynamic (629 rules)**.
2. **`scripts/verify.mjs`** — new assertion #11: all static `_redirects` rules must appear before
   any dynamic (`*` / `:placeholder`) rule; fails the build check otherwise.
3. **New audit artifacts** (added to `audit/`):
   - `crawl_production.py` + `production-crawl-2026-12-19.json` (1,100 URLs: sitemap + probes)
   - `check_internal_links.py` + `internal-links-2026-12-19.json`
   - `redirect-matrix-2026-12-19.json`
4. **This report** — `POTATOESFLAKES_DOMAIN_AUDIT_REPORT.md`.

No page content, URL structure, canonical, hreflang, robots or DNS record was changed.

---

## 10. Files changed

```
public/_redirects                              (reorder dynamic rule; +2 zh-tw rules)
scripts/verify.mjs                             (assertion 11: dynamic rule ordering)
audit/crawl_production.py                      (new)
audit/check_internal_links.py                  (new)
audit/production-crawl-2026-12-19.json         (new, 2.4 MB)
audit/internal-links-2026-12-19.json           (new)
audit/redirect-matrix-2026-12-19.json          (new)
POTATOESFLAKES_DOMAIN_AUDIT_REPORT.md          (new)
```

Commit: `051e5ce` — `fix(redirects): move dynamic /zh/* rule to end of _redirects …`
Previous: `fe8cd9a` (docs) / `b6ab4d1` (www→apex 301 middleware, 2026-12-12).

---

## 11. Cloudflare configuration changes

- **No Cloudflare API/dashboard change was made** (no API token on this host). All changes
  shipped through the repository → Cloudflare Pages auto-deploy from `main`.
- Observed existing Cloudflare configuration (read-only, via DNS/HTTP):
  - DNS proxied (orange cloud) for apex and www; Cloudflare nameservers.
  - Page-level HTTPS: HTTP→HTTPS 301 at the edge (i.e. **Always Use HTTPS** is on).
  - Universal SSL: Google Trust Services WE1 certificates for apex and www (auto-renew).
  - Pages Functions: `functions/_middleware.js` returns 301 for `www.` host.
- Not directly inspectable without dashboard access (assumed none):
  Redirect Rules, Page Rules, Worker Routes, Pages custom-domain list, SSL mode.
  No conflicting rule was observed in production responses.

---

## 12. Before-and-after test results

| Test | Before (2026-12-19 03:11 UTC) | After (2026-12-19, post-`051e5ce`) |
|---|---:|---:|
| `_redirects` rules returning 301 | **167 / 627** | **629 / 629** |
| Legacy rule URLs returning 404 | **460** | **0** |
| `/fa/how-to-cook-spring-onion-potato-soup/` | 404 | **301** → `/fa/blog/…` (200) |
| `/zh-tw/the-latest-national-standard-…/` | 404 | **301** → `/yua/blog/…` (200) |
| www HTTPS → apex | 301, 1 hop | 301, 1 hop |
| http → https | 301 | 301 |
| Query string preserved | yes | yes |
| Redirect loops | 0 | 0 |
| Sitemap URLs HTTP 200 | 1,092 / 1,092 | 1,092 / 1,092 |
| Canonical = self, single, apex | 1,092 / 1,092 | 1,092 / 1,092 |
| Hreflang reciprocal | 100% | 100% |
| Internal links to www / http / redirected | 0 / 0 / 0 | 0 / 0 / 0 |
| Internal broken links | 0 (1 CF email-protection artifact) | 0 |
| `npm run build` + `scripts/verify.mjs` | — | ✅ all checks pass (incl. new #11) |
| `scripts/test-host-redirect.mjs` | ✅ | ✅ |

**Automated validation (Phase 6) — all PASS**
1. HTTP→HTTPS 301 ✅ 2. www→non-www 301 ✅ 3. Path preserved ✅ 4. Query preserved ✅
5. No loops ✅ 6. ≤1 redirect for www HTTPS ✅ 7. Important pages 200 ✅
8. Canonical consistent ✅ 9. Sitemap = canonical URLs only ✅ 10. robots allows ✅
11. Hreflang valid + reciprocal ✅ 12. No internal links to www ✅

---

## 13. Remaining problems / notes

1. **`http://www` is a 2-hop chain** (CF edge HTTP→HTTPS, then middleware www→apex).
   Not a loop; harmless for SEO. Optional single-hop: Cloudflare Redirect Rule
   `(http.host eq "www.potatoesflakes.com")` → `https://potatoesflakes.com` (301,
   preserve query). Requires dashboard access.
2. **No HSTS header** — optional hardening; adding `strict-transport-security` is safe
   after confirming subdomains are all HTTPS. Not done in this pass.
3. **No CAA record** — optional; certs are issued by Google Trust Services (Cloudflare
   universal SSL) — if added, must allow `pki.goog`.
4. Cloudflare dashboard internals (Redirect Rules / Page Rules / Workers routes /
   custom-domain bindings) could not be inspected programmatically (no API token).
   Nothing conflicting was observed from the outside.
5. **Site-level content risk is unchanged** — the 2026-11-12 audit flagged scaled
   machine-translated thin content (1,044 of 1,134 URLs translated; English blog median
   212 words). That is a content-quality issue, not a domain/redirect issue; see
   `audit/AUDIT-2026-11-12.md` and `audit/recommended-fixes.md`.
6. `/sitemap.xml` returns 404 (expected; the declared sitemap is `/sitemap-index.xml`).
7. 42 `noindex` pages return 200 (cart/checkout/my-account + 39 `/category/*`) — intentional.

---

## 14. Recommended Google Search Console actions

- Use a **Domain property** (or an **apex URL-prefix** property `https://potatoesflakes.com/`),
  not the www property.
- **Submit `https://potatoesflakes.com/sitemap-index.xml`** (1,092 URLs).
- URL Inspection → **homepage**, 2–3 representative **product** pages, 2–3 **blog** pages,
  and 2–3 **multilingual** pages; confirm *User-declared canonical = the page itself*.
- For the previously mis-canonicalised page
  `/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/`:
  **Request indexing** now that the www 301 is live, and check that the www copy has dropped out.
- Re-check the following 1–3 weeks:
  - www URLs report **"Page with redirect"** (expected after 301),
  - the old legacy URLs (`/fa/…spring-onion…`, `/zh-tw/…national-standard…`) move to
    "Page with redirect" → then to "Not indexed" as duplicates of the target,
  - watch "Page indexing → Not found (404)" for legacy URLs — should decrease after the `_redirects` fix.
- Submitting a sitemap does not guarantee indexing; indexing still depends on quality signals
  (see §13 point 5).

---

## Appendix — reproduction

```bash
# redirect matrix
curl -sS -o /dev/null -D - --max-time 20 https://potatoesflakes.com/
curl -sS -o /dev/null -D - --max-time 20 https://www.potatoesflakes.com/
curl -sS -L --max-redirs 10 -o /dev/null -w '%{http_code} %{num_redirects} %{url_effective}\n' https://www.potatoesflakes.com/about-us/?a=1

# validate every _redirects rule (expect 301 for every source)
python3 - <<'PY'
import requests
from concurrent.futures import ThreadPoolExecutor
rules=[l.split() for l in open('public/_redirects') if l.strip() and not l.startswith('#')]
S=requests.Session(); S.headers['User-Agent']='Mozilla/5.0 audit'
def f(p):
    r=S.get('https://potatoesflakes.com'+p[0], allow_redirects=False, timeout=20)
    return r.status_code, p[0], r.headers.get('location')
with ThreadPoolExecutor(8) as ex: print(sorted(set(x[0] for x in ex.map(f, rules))), len(rules))
PY

# local checks
npm ci && npm run build
node scripts/verify.mjs
node scripts/test-host-redirect.mjs
```
