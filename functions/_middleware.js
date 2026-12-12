/**
 * Cloudflare Pages middleware: consolidate the duplicate www host onto the apex.
 *
 * Why: www.potatoesflakes.com serves the same Astro build as the apex (identical
 * body, 200, no redirect). Google crawled A on 2026-12-03 and chose the www copy
 * as canonical instead of the declared apex URL. Canonical, hreflang, sitemap and
 * every internal link already use the apex, so www must 301 to apex.
 */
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
