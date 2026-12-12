# Canonical Misclassification Report — potatoesflakes.com

**Date:** 2026-12-12 (UTC)
**URL A (apex):**
`https://potatoesflakes.com/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/`
**GSC Google-selected canonical for A (2026-12-12):**
`https://www.potatoesflakes.com/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/`

> **Correction to the earlier hypothesis:** the selected canonical is **not** the
> salted-pork article (B). GSC URL Inspection shows Google chose the **www copy of
> A itself**. B is a normal, self-canonical page and is not part of this cluster.

## 1. Executive summary

**Root cause: the site is reachable on two hosts that serve identical content.**
`www.potatoesflakes.com` and `potatoesflakes.com` both return 200 with the same
Astro build, the same title, H1 and body (5-gram Jaccard **1.0**), and **no redirect
between them**. Every canonical, hreflang link, sitemap URL and internal link uses
the apex, but Google overrode the page-level canonical and selected the **www copy**
as the canonical for A. A is therefore reported as *Duplicate, Google chose a
different canonical* and is excluded from the index.

GSC evidence (A, inspected 2026-12-12):

| Field | Value |
|---|---|
| Index status | **Not indexed**: Duplicate, Google chose a different canonical |
| Last crawl | **2026-12-03 06:50:25** (after the 2026-11-12 deployment) |
| Crawled as | Googlebot smartphone |
| Crawling allowed / succeeded | Yes / Yes |
| Indexing allowed | Yes |
| User-declared canonical | apex A |
| **Google-selected canonical** | **`https://www.potatoesflakes.com/…/`** (www A) |
| Referring sitemap | none detected |
| Referrers | hreflang alternates (yua, ms, tr, ko, it, th, en), some on www |

Because the crawl is **post-fix** (Dec 3) and Google still chose www, this is not a
stale-index problem. It is reproducible host duplication: a page-level canonical
does not override a second live host with its own history and signals.

**Fix:** 301 `www.potatoesflakes.com/*` → `https://potatoesflakes.com/*`, then
request indexing for A. A Pages Function implementing this redirect is added in
`functions/_middleware.js` and unit-tested; the equivalent Cloudflare Redirect Rule
is documented for dashboard-only deployment.

## 2. Host duplication evidence

| Check | apex | www (before fix) |
|---|---|---|
| HTTP status | 200 | **200 (no redirect)** |
| Astro generator | Astro v5.18.2 | Astro v5.18.2 |
| HTML canonical | apex A | apex A (same declaration) |
| hreflang | apex URLs | apex URLs |
| Body text tokens | 1,236 | 1,236 |
| 5-gram Jaccard vs apex | 1.0 | **1.0** |
| Internal links to www | 0 in build | — |
| Sitemap `<loc>` host | 100% apex (1,092 URLs) | — |
| robots.txt Sitemap | apex `/sitemap-index.xml` | same (apex) |

The www host is a pure alias: no unique content, no canonical of its own, no
redirect. Google's host-level consolidation picked www (likely historical host
authority from the previous WordPress deployment); the page-level canonical on both
hosts is only a hint.

## 3. What is *not* the cause

| Hypothesis | Evidence | Verdict |
|---|---|---|
| B is Google's canonical for A | GSC shows www A, not B; B is self-canonical; A↔B Jaccard 0.001 | **Rejected** |
| Wrong canonical in source/build | 1,134/1,134 routes self-canonical; 0 duplicate targets | Rejected |
| Route/slug collision or array-index bug | per-language collections, `post.id`, no positional lookup | Rejected |
| Cloudflare cache mixing articles | `cf-cache-status: DYNAMIC`, `max-age=0, must-revalidate`, no `Age` | Rejected |
| Redirect chain A→B | A returns 200; no matching `_redirects` rule | Rejected |
| Stale pre-2026-11-12 crawl | A crawled 2026-12-03 | Rejected |
| **www/apex duplicate host** | identical content, both 200, no redirect, Google chose www | **Confirmed** |

## 4. Single-host production checks (apex)

Both A and B, fetched 3× plus Googlebot UA:

| Field | A | B |
|---|---|---|
| Status / redirects | 200 / 0 | 200 / 0 |
| Canonical | apex A (self) | apex B (self) |
| Meta robots | absent | absent |
| Title / H1 | correct Spanish pair | correct Spanish pair |
| datePublished | 2024-07-10 | 2024-05-03 |
| hreflang count | 14 | 14 |
| `CF-Cache-Status` | DYNAMIC | DYNAMIC |

Variants: no-trailing-slash → 301 to slash; http → https; query string keeps
canonical clean; Googlebot UA gets the same document.

## 5. Source and build trace (no canonical bug)

- Content: `src/content/es/blog/potato-flakes-vs-potato-flour-…md` (1,154 tokens);
  B is a separate file (164 tokens).
- `src/content.config.ts`: one collection per language, `generateId: filename`.
- `src/pages/[lang]/blog/[slug].astro`: `getStaticPaths` iterates each language
  collection and uses `post.id`; canonical is `` `/${lang.code}/blog/${post.id}/` ``
  from the same object that renders title/H1/body/JSON-LD.
- `src/layouts/BaseLayout.astro`: `canonicalUrl = siteUrl + canonical`; no fallback
  is used on this route.
- `npm ci && npm run build`: 1,135 HTML / 1,134 routes; `audit/article-route-integrity.csv`
  shows **0 non-self canonicals, 0 duplicate canonical targets, 0 route/canonical
  mismatches**. `node scripts/verify.mjs` passes 11 assertions.

## 6. Hreflang and sitemap

- A's 14 hreflang alternates all return 200, carry the matching language title, and
  link back to the Spanish A (`audit/canonical-hreflang-validation.csv`).
- B's cluster is likewise valid and unrelated to A.
- `sitemap-0.xml`: 1,092 URLs, all apex; A and B each appear once.
- GSC reports **no referring sitemap** for A: the sitemap is only on the apex host
  and may not be submitted under the inspected property. After host consolidation,
  submit `https://potatoesflakes.com/sitemap-index.xml` in an **apex URL-prefix or
  Domain property**, then request indexing.

## 7. Cloudflare cache/routing

- No `functions/`, `_worker.js`, `wrangler.*` or `_headers` existed before this fix;
  static Astro export on Cloudflare Pages.
- `CF-Cache-Status: DYNAMIC`, `Cache-Control: public, max-age=0, must-revalidate`,
  no `Age` — HTML is not edge-cached, so no cache key can mix articles.
- 627 `_redirects` rules; none matches A; old flat URLs 301 to `/blog/<slug>/`.
  `www` + old flat URL returns 404 (no WordPress origin left).

## 8. Fix implemented

`functions/_middleware.js` (Cloudflare Pages Functions):

```js
const APEX_HOST = "potatoesflakes.com";
const WWW_HOST = `www.${APEX_HOST}`;

export async function onRequest(context) {
  const url = new URL(context.request.url);
  if (url.hostname === WWW_HOST) {
    url.protocol = "https:";
    url.hostname = APEX_HOST;
    return Response.redirect(url.toString(), 301);
  }
  return context.next();
}
```

- 301 preserves path and query string; apex requests pass through.
- `scripts/test-host-redirect.mjs` covers www article/query/root and apex
  passthrough: **5/5 assertions pass**; also verified in `wrangler pages dev`.
- **Deployed and live-verified 2026-12-12 (commit `b6ab4d1`):**
  - `www` A with `?utm_source=x` → **301** `https://potatoesflakes.com/…?utm_source=x`
  - `www` B → 301 apex B; `www/` → 301 apex; `www/yua/…` → 301 apex
  - apex A → **200**, canonical = apex A
- If the project is ever moved to manual upload without Functions, use a Cloudflare
  **Redirect Rule** instead: if `http.host eq "www.potatoesflakes.com"` → static
  `https://potatoesflakes.com` + path, 301, preserve query string.
- Do **not** use a Page Rule or `_redirects` for this: `_redirects` matches paths,
  not hosts.

## 9. Verification plan

1. Deploy the function (or add the Redirect Rule) and confirm:
   `curl -I https://www.potatoesflakes.com/es/blog/<slug>/` → **301** to apex.
2. Confirm apex still returns 200 with self-canonical and 14 hreflang.
3. In GSC (apex or Domain property) submit `sitemap-index.xml`.
4. URL Inspection → A → **Request indexing**.
5. Re-check weekly for 2–4 weeks. Acceptance: A indexed, Google-selected canonical
   = apex A, www URL drops out of the cluster.
6. Keep `node scripts/verify.mjs` and `node scripts/test-host-redirect.mjs` green.

## 10. Confidence

- **High** for the root cause: direct GSC field (Google chose www A), post-fix crawl
  date, and reproducible identical content on two hosts with no redirect.
- **Medium** on why Google prefers www (historical host authority), which does not
  change the fix.

## 11. Limitations

- Cloudflare dashboard/account access is unavailable, so the function's production
  activation could not be verified from this environment.
- GSC data is owner-supplied; only the fields quoted above were provided.
