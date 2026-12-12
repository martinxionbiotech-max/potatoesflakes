# Recommended Fixes — Canonical Misclassification

**Context:** See `canonical-misclassification-report.md`.
**Root cause:** `www.potatoesflakes.com` and `potatoesflakes.com` both serve the same
Astro build with no redirect; Google selected the www copy of A as canonical.

## P0 — Consolidate the host (the actual fix)

1. **Deploy the www → apex redirect** — ✅ deployed 2026-12-12 (commit `b6ab4d1`)
   - Repo fix: `functions/_middleware.js` (301, preserves path + query).
   - Dashboard alternative: Cloudflare **Redirect Rule**
     `http.host eq "www.potatoesflakes.com"` → `https://potatoesflakes.com` + path,
     301, preserve query string.
   - Do **not** use `_redirects` (path-only) or a Page Rule.

2. **Verify the redirect after deploy**

   ```bash
   curl -sSI https://www.potatoesflakes.com/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/ | head -5
   ```

   Expect `HTTP/2 301` and `location: https://potatoesflakes.com/...`.
   Then confirm the apex URL still returns 200, self-canonical, 14 hreflang.

3. **Fix GSC property + sitemap**
   - GSC reported **no referring sitemap** for A. Use an **apex URL-prefix** property
     or a **Domain** property (not the www property).
   - Submit `https://potatoesflakes.com/sitemap-index.xml`.
   - Confirm the sitemap contains only apex URLs (it does: 1,092/1,092).

4. **Request indexing for A**
   - URL Inspection → A → **Request indexing**.
   - Do this **after** the www redirect is live, so the recrawl sees the 301.
   - Do not change A's canonical to B and do not redirect A to B.

## P1 — Verify over the next 2–4 weeks

5. Weekly URL Inspection for A. Acceptance:
   - A is indexed;
   - Google-selected canonical = `https://potatoesflakes.com/...` (apex A);
   - the www URL drops out of the cluster.
6. Check that `https://www.potatoesflakes.com/...` returns 301 for at least:
   A, B, `/`, one `/yua/` URL, one `/ko/` URL (the referrers GSC listed).
7. Keep both test suites green:

   ```bash
   npm ci && npm run build
   node scripts/verify.mjs              # 11 assertions
   node scripts/test-host-redirect.mjs  # 5 assertions
   ```

## P2 — Site-level context (unchanged)

8. The deeper risk is **scaled machine-translated thin content** (1,044 of 1,134
   URLs translated; English blog median 212 words). Fix by reducing translated
   slugs and deepening source articles, not by adding more redirects.
9. Keep the 2026-11-12 hreflang fix deployed.

## Acceptance criteria

- `curl -I https://www.potatoesflakes.com/<any-path>` → **301** to apex.
- `audit/article-route-integrity.csv`: 1,134/1,134 `self_canonical=yes`.
- `audit/host-canonicalization.csv`: www rows show 301 after deploy; apex rows 200.
- GSC: A indexed, Google-selected canonical = apex A.

## Do-not-do list

- Do not canonical A to B or redirect A↔B.
- Do not keep both hosts live with a canonical hint; Google already overrode it.
- Do not purge the whole Cloudflare cache or disable caching globally.
- Do not request indexing before the www redirect is live.
- Do not remove the hreflang cluster; it is valid and reciprocal.
