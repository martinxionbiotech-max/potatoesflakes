# Canonical Misclassification Report — potatoesflakes.com

**Date:** 2026-12-12 (UTC)
**Target URL (A):**
`https://potatoesflakes.com/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/`
**Google-selected canonical (B):**
`https://potatoesflakes.com/es/blog/how-to-make-potato-and-salted-pork-cakes/`

## 1. Executive summary

**No technical canonical defect was reproduced.** Production serves A with A's own
content, title, H1, publication date, self-referencing canonical and its correct
14-link hreflang cluster. B independently serves B's own content and self-canonical.
The Astro build maps every one of 1,134 routes to a self-canonical; zero duplicate
canonical targets exist. Cloudflare serves HTML with `cf-cache-status: DYNAMIC`
(`max-age=0, must-revalidate`), so no HTML cache key can mix the two articles.

A and B are **not duplicates**: main-text 5-gram Jaccard is **0.001**; whole-page
similarity (including shared header/footer) is **0.075**. Their titles, dates and
bodies are unrelated.

**Confidence:** High that current production/technical signals are correct.
Medium that the GSC report is stale from a crawl before the 2026-11-12 hreflang
deployment, or that Google grouped low-trust machine-translated Spanish pages and
picked the older URL (B: 2024-05-03, A: 2024-07-10) as representative.

## 2. Phase 1 — Production response verification

Both URLs were fetched 3× with `curl -L` and once with a Googlebot UA.

| Field | A | B |
|---|---|---|
| HTTP status | 200 (0 redirects) | 200 (0 redirects) |
| Final URL | identical to request | identical to request |
| HTML canonical | A (self) | B (self) |
| HTTP `Link` canonical | absent | absent |
| `X-Robots-Tag` | absent | absent |
| Meta robots | absent (indexable) | absent (indexable) |
| Title | Copos de Papa vs Harina de Papa \| Cuáles Son las Diferencias y Usos | Cómo Hacer Pasteles de Papa y Cerdo Salado - XION |
| H1 | same as title | Cómo Hacer Pasteles de Papa y Cerdo Salado |
| `datePublished` | 2024-07-10 | 2024-05-03 |
| hreflang links | 14 | 14 |
| `Cache-Control` | `public, max-age=0, must-revalidate` | same |
| `CF-Cache-Status` | `DYNAMIC` | `DYNAMIC` |
| `Age` | absent | absent |

Stability: title, canonical, og:url, robots, H1, datePublished were **identical
across all repeats**. Byte hashes differ only because Cloudflare rewrites the
email-obfuscation token (`/cdn-cgi/l/email-protection#…`) on every response.

URL variants:

| Variant | Result |
|---|---|
| A without trailing slash | 301 → A with slash |
| `http://` A | 301 → `https://` A |
| `https://www.potatoesflakes.com/...` | 200, canonical → apex A |
| A + `?utm_source=test` | 200, canonical → A without query |
| Googlebot UA on A | 200, canonical → A (content identical) |

## 3. Phase 2 — Astro source trace

**Content record:** `src/content/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses.md`
(frontmatter title/description/pubDate; body 1,154 tokens). B is a separate file
(`how-to-make-potato-and-salted-pork-cakes.md`, 164 tokens).

**Collection:** `src/content.config.ts` builds one collection per language with
`glob({ base: 'src/content/es', pattern: 'blog/*.md', generateId: filename })`.
IDs are file-name based, so A's ID is its own slug; no shared index or positional
lookup exists.

**Route generation:** `src/pages/[lang]/blog/[slug].astro`

```js
export async function getStaticPaths() {
  for (const l of LANGUAGES) {
    const posts = await getCollection(`${l.code}_blog`);
    for (const post of posts) paths.push({
      params: { lang: l.code, slug: post.id },
      props: { post, lang: l },
    });
  }
}
...
<BaseLayout canonical={`/${lang.code}/blog/${post.id}/`}
            relPath={`blog/${post.id}/`}
            currentLang={lang.code} ... />
```

The same `post` object drives title, H1, body (`render(post)`), Article JSON-LD
(`headline`, `url`, `datePublished`) and canonical. The route parameter and the
canonical are built from the same `post.id` in the same render; there is no
array-index lookup, no fallback article, no shared mutable metadata object and no
translation map that could substitute B for A.

**Layout:** `src/layouts/BaseLayout.astro`

```js
const canonicalUrl = canonical ? `${siteUrl}${canonical}` : Astro.url.href;
...
<link rel="canonical" href={canonicalUrl} />
...
const effectiveRelPath = relPath ?? autoRelPath;   // per-page slug
// en + 12 languages + x-default, all using effectiveRelPath
```

No `Astro.url.href` fallback is used on this route because `canonical` is always
passed. No code path can emit B's canonical on A's route.

**Build verification:** `npm ci && npm run build` → 1,135 HTML files, 1,134 routes.
`audit/article-route-integrity.csv` records every route: **0 non-self canonicals,
0 duplicate canonical targets, 0 route/canonical mismatches**.

## 4. Phase 3 — Cloudflare request architecture

- Repository contains **no** `functions/`, `_worker.js`, `wrangler.*` or `_headers`
  for this site; it is a static Astro export on Cloudflare Pages.
- All responses: `CF-Cache-Status: DYNAMIC`, `Cache-Control: public, max-age=0,
  must-revalidate`, **no `Age` header**. HTML is not edge-cached, so a cache key
  cannot return B's document for A's URL.
- A and B were requested alternately 3× plus query-string/cache-bypass variants:
  each URL always returned its own document.
- Limitation: Cloudflare dashboard/Worker bindings are not accessible from this
  repository. If a dashboard-only Worker exists, its behaviour is contradicted by
  the observed headers (DYNAMIC, no cache) and by stable per-URL content.

See `cloudflare-cache-routing-audit.md`.

## 5. Phase 4 — SEO signal comparison

| Signal | A | B |
|---|---|---|
| HTML canonical | self | self |
| HTTP canonical | none | none |
| Sitemap | present exactly once (1,092-URL sitemap) | present exactly once |
| hreflang cluster | 14 (en, 12 languages, x-default) | 14 |
| Reciprocal hreflang | all 14 alternates return 200 and link back to `es` | same |
| Internal links | 2 (blog index + category) | 2 (blog index + category) |
| Breadcrumbs | Home → Blog → article | same pattern |
| Article JSON-LD URL | self | self |
| og:url | self | self |
| `<html lang>` | es | es |

All 14 A-cluster URLs return 200 with the same article in the matching language and
the same slug; every one points back to A's Spanish URL. No unrelated article is
referenced as a translation.

## 6. Phase 6 — Spanish blog collection scan

- 49 Spanish blog routes (`/es/blog/*/`) in the sitemap.
- **Live sweep of all 49 URLs (2026-12-12):** every page returns its own canonical,
  **0 non-self canonicals, 0 duplicate canonical targets**.
- Build scan: **0 duplicate canonical targets across all 1,134 routes**; A and B
  are the only pages whose canonical equals A or B respectively.
- Content comparison: A vs B = 0.001 Jaccard (main text); A's closest other Spanish
  post is 0.026. No title/H1/body mismatches found in the collection.

## 7. Phase 5 — Googlebot crawl checklist (manual in GSC)

GSC was not accessible from this environment. For the target URL, record:

- Last crawl date / crawled as (Googlebot smartphone).
- Crawl allowed, page fetch 200, indexing allowed.
- User-declared canonical = A, Google-selected canonical = B (current report).
- Rendered HTML: canonical, title, H1, main text.
- Compare the indexed version with the live response captured on 2026-12-12.

If the indexed version shows B's canonical or B's content, the report predates the
current deployment; request validation only after confirming a fresh crawl.

## 8. GSC observations supplied by the site owner (2026-12-12)

- **B** (`/es/blog/how-to-make-potato-and-salted-pork-cakes/`):
  - Status: **URL is on Google** (indexed, HTTPS, no manual action shown).
  - **Last crawl: 2026-11-19** — seven days after the hreflang/redirect
    deployment (`54dfa30`), so Google has a post-fix copy of B.
- B being indexed and freshly crawled is expected and does **not** validate
  Google's choice of B as A's canonical; canonical selection is evaluated per URL.
- A public web search (non-GSC backend) returns A at its own URL with the correct
  Spanish title, i.e. A is present in search indexes.
- **Crawl-budget signal:** B's last crawl is 23 days before this audit. On a
  1,134-URL site that is 92% machine-translated thin pages, recrawl is slow; A's
  "Google-selected canonical" may therefore still reflect a pre-2026-11-12 crawl.
  This is consistent with the stale-index hypothesis and argues for a manual
  "Request indexing" on A rather than a code change.

**Still required to close the case:** A's URL Inspection must show its own last
crawl date and Google-selected canonical. If A was crawled after 2026-11-12 and
Google still selects B, the remaining cause is Google clustering/quality
suppression, not a technical defect.

## 9. Root-cause assessment

| Hypothesis | Evidence | Verdict |
|---|---|---|
| Wrong canonical in source/build | 0/1,134 non-self canonicals | Rejected |
| Route/slug collision or array-index bug | per-language collections, `post.id`, no index lookup | Rejected |
| Cloudflare cache mixing articles | DYNAMIC, no Age, no cache headers, stable repeats | Rejected |
| Redirect chain sending A to B | A returns 200, no matching `_redirects` rule | Rejected |
| Content duplication | Jaccard 0.001 / whole-page 0.075 | Rejected |
| Stale Google index from pre-2026-11-12 deployment | hreflang was incomplete then (102 pages missing en/x-default) | **Likely** |
| Google clustering of machine-translated pages (quality suppression) | site audit: 92% translated thin pages; B older | **Possible contributor** |

No production change is justified by the evidence. The correct action is to confirm
Google recrawls the corrected deployment and to monitor; do not change A's canonical
to B.
