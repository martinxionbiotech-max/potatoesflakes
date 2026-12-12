# Cloudflare Cache & Routing Audit — potatoesflakes.com

**Date:** 2026-12-12
**Scope:** Determine whether Cloudflare could serve one article's HTML for another
article's URL (A: `/es/blog/potato-flakes-vs-potato-flour-…/`, B: `/es/blog/how-to-make-potato-and-salted-pork-cakes/`).

## 1. Deployment model

- Repository contains no `functions/` directory, no `_worker.js`, no `wrangler.*`
  and no `_headers` file: the site is a **static Astro export on Cloudflare Pages**.
- All HTML is emitted at build time; there is no server-side language routing or
  request rewriting in the repository.
- `public/_redirects` (627 rules) handles legacy WordPress URLs. **No rule matches
  A's URL**; A returns 200 directly. The only rules touching these slugs are exact
  301s from the old flat URLs to the corresponding `/blog/<slug>/` URL.

## 2. Response headers (both A and B)

```
HTTP/2 200
content-type: text/html; charset=utf-8
cache-control: public, max-age=0, must-revalidate
cf-cache-status: DYNAMIC
x-content-type-options: nosniff
referrer-policy: strict-origin-when-cross-origin
server: cloudflare
```

- **`cf-cache-status: DYNAMIC`** — the response is not served from Cloudflare's
  edge cache.
- **`Cache-Control: max-age=0, must-revalidate`** — browsers/CDN must revalidate;
  no shared HTML caching window.
- **No `Age` header** — consistent with an uncached origin response.
- No `Link: <…>; rel="canonical"` header, no `X-Robots-Tag`.

Because HTML is not edge-cached, a cache key cannot map A's request to B's document.
The only cache layer that could do so would be an external Worker; observed headers
and stable per-URL content contradict that.

## 3. Request matrix

| Request | Status | Final URL | Canonical | Content |
|---|---:|---|---|---|
| A (trailing slash) | 200 | A | A | A |
| A (no trailing slash) | 200 after 1 redirect | A | A | A |
| `http://` A | 200 after 1 redirect | https A | A | A |
| A + `?utm_source=test` | 200 | A + query | A (no query) | A |
| `www.` A | 200 | www A | apex A | A |
| A with Googlebot UA | 200 | A | A | A |
| A ×3 repeated (1s apart) | 200 | A | A | A |
| B ×3 repeated | 200 | B | B | B |

Repeated responses differed only in Cloudflare's per-response email-obfuscation
token; title, H1, canonical, date and body text were identical.

## 4. Redirect rules audit

- 627 active rules; exact-match rules exist for both A and B from their old flat
  WordPress URLs to the new `/blog/<slug>/` URLs.
- No wildcard or prefix rule matches `/es/blog/potato-flakes-vs-potato-flour-…/`.
- First-match simulation for A returned no rule, so Pages serves the static file.

## 5. Limitations

Cloudflare account/dashboard access is not available in this environment. A
dashboard-only Worker or Cache Rule cannot be inspected directly. However:

1. Any such Worker would have to emit `cf-cache-status: DYNAMIC` and
   `max-age=0, must-revalidate` while still substituting content — no evidence of
   that in 8 requests across UA/query/host variants;
2. Static Pages routing is deterministic by path, and the build contains one file
   per canonical URL.

## 6. Conclusion

**No Cloudflare cache or routing defect was found.** The observed architecture
cannot serve B's HTML for A's URL. If GSC still shows a different canonical, the
cause is upstream of Cloudflare (host-level duplication or Google's index), not the
edge cache.

## 6a. Post-audit change (host consolidation)

The confirmed root cause was host duplication, not cache: `www` served a second
copy with no redirect. A Pages Function was added at `functions/_middleware.js`
that 301s `www.potatoesflakes.com/*` to the apex before asset handling. It performs
no HTML caching and does not rewrite article paths; it only changes the host.
Production activation requires the next Pages deployment (or the equivalent
Cloudflare Redirect Rule). See `canonical-misclassification-report.md` §8.

## 7. If a dashboard Worker is later found

Check, in order: `event.request.url` cache key, `caches.default.match()` key,
any language-prefix rewrite that strips the first path segment, and any HTML
response cache keyed only on host + language. A Worker that caches by
`/es/blog/` prefix or by article index would reproduce cross-article serving; none
is present in this repository.
