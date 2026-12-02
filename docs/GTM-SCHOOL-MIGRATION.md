# GTM School articles (migrated from rncld.com and bofubaby.com)

52 articles live at `/gtm-school/<slug>/`: 27 from RAINCLOUD (`content/posts/sales-and-gtm/`) and 25 from BoFu, Baby (`content/posts/bofu-content/`). They show as cards, with featured images, on the crawlable index at `/gtm-school/` and at the top of the in-home GTM School view (`/#gtm-school`), ahead of the placeholder cards. The menu GTM School item and the sitemap both point at `/gtm-school/`. The in-home view is unchanged and still opens from `/#gtm-school` (for example the homepage quote-row button).

## Build
    python3 scripts/build_posts.py --images   # pages, cards block in index.html, sitemap.xml, llms.txt, images
    python3 scripts/validate_posts.py         # SEO + AEO checks, exits 1 on any error

Edit the markdown in `content/posts/`, never the generated `gtm-school/` pages. The builder only rewrites the block between `/*POSTS:START*/` and `/*POSTS:END*/` in index.html. `assets/cc.css` is copied from index.html's `<style>`.

## Front matter
title (H1), description (meta, 155 max), slug, date, updated, answer (40-60 word direct answer, rendered as `data-aeo="answer"`), takeaways (3-5, 25 words max each), faqs, target_query, seo_title, alternative_headline, old_slugs, merged_from, modified_reason (shown as "What changed").

Dates are honest: the migration does not change dateModified. Only the three posts that absorbed merges carry updated 2026-12-02. Visible dates, JSON-LD and sitemap lastmod come from the same field.

## Authors (site.config.json `author_mode`)
- `sales-and-gtm: person` -> byline and schema author Colin Dowling.
- `bofu-content: org` -> byline and author "BoFu, Baby" (Organization, alternateName "BoFu Baby", parentOrganization B2B Cheat Code). Colin is not named on these pages.

## Schema
One `@graph` per page: Organization #org (+ brand sub-organizations #brand-raincloud, #brand-bofubaby), WebSite, Blog (GTM School), Person (RAINCLOUD pages only), BlogPosting, WebPage with speakable, BreadcrumbList, FAQPage. sameAs and credentials are intentionally left out until confirmed.

## Links and booking
Old internal links are rewritten to `/gtm-school/<slug>/`, including renamed and merged slugs (`content/post-overrides.json` -> renamed, merged_away). Calendly links become `#book`, the inline Calendly embed (20-minute-go-to-market-w-colin) at the bottom of each article.

## Redirects
`docs/redirect-map.csv` lists post URLs only (63 rows). Non-post pages on rncld.com and bofubaby.com stay on those sites and are not in the map. NOTHING IS APPLIED. Redirects go live only after each target returns 200 on b2bcheatcode.com and Colin approves. Specific rules must be applied before the prefix `/blog/` rules (`rule_order` column). The 15-minute-call post maps to `https://b2bcheatcode.com/#contact`.

## Go-live
`site.config.json` noindex is true (preview). At go-live set it false, rebuild, and update robots.txt.
