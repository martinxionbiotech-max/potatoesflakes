# Recommended Fixes — Canonical Misclassification

**Context:** See `canonical-misclassification-report.md`. Current production and
build are technically correct; no code defect was reproduced. These actions are
therefore **verification and monitoring**, not a code rewrite.

## P0 — Do now (no code change)

1. **GSC URL Inspection on A**
   - Record last crawl date, crawled-as, user-declared canonical, Google-selected
     canonical, and the rendered HTML canonical.
   - If the indexed version still shows B, compare its crawl date with the
     **2026-11-12 deployment** (commit `54dfa30`: full hreflang fix + 559 redirects).
     A crawl before that date is the likely explanation.

2. **Request a fresh crawl only after confirming the live response**
   - Use "Request indexing" / "Validate fix" in GSC for A.
   - B's last crawl was **2026-11-19**, 23 days ago, on a 1,134-URL site that is
     mostly thin translated pages — recrawl is slow, so A may still be judged on a
     pre-2026-11-12 copy.
   - Do **not** request reindexing before the live URL is confirmed (it is:
     200, self-canonical, 14 hreflang, correct body).

3. **Keep A's canonical self-referencing**
   - Do not change A's canonical to B.
   - Do not add a redirect from A to B.

## P1 — Verify over the next 2–4 weeks

4. Re-check GSC URL Inspection for A weekly. Acceptance: Google-selected canonical
   becomes A (or Google drops the "Duplicate, Google chose different canonical"
   status).
5. Re-check the Spanish blog sample (10 URLs) for canonical/H1/title consistency.
6. Keep `node scripts/verify.mjs` green in CI (11 assertions, 1,092 pages).

## P2 — Site-level context (from 2026-11 audit)

7. The site's deeper problem is **scaled machine-translated thin content**
   (1,044 of 1,134 URLs translated; source English blog median 212 words). Google's
   quality suppression is a plausible reason it distrusts translated clusters and
   picks an older URL as representative. The durable fix is content strategy:
   reduce the number of translated slugs, deepen the English source articles, and
   keep translations only for pages with proven demand.
8. Keep the 2026-11-12 hreflang fix deployed (it was the main technical repair).

## Regression tests (run after any future change)

```bash
npm ci && npm run build
node scripts/verify.mjs          # 11 assertions
python3 scripts/canonical_investigation.py   # rebuilds both CSVs
```

Acceptance criteria:

- `audit/article-route-integrity.csv`: every row `self_canonical=yes` (currently
  1,134 / 1,134).
- `audit/canonical-hreflang-validation.csv`: A's 14 alternates all HTTP 200,
  canonical self, `links_back=yes`.
- A live response: `<link rel="canonical">` equals A, title/H1/date = 2024-07-10
  article, `cf-cache-status: DYNAMIC`.

## Do-not-do list

- Do not change A's canonical to B.
- Do not 301 A to B or B to A.
- Do not purge the whole Cloudflare cache or disable caching globally.
- Do not request reindexing before the live URL is verified.
- Do not "fix" hreflang by removing the cluster; it is currently valid and
  reciprocal.
