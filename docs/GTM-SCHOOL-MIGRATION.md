# GTM School articles (migrated from rncld.com and bofubaby.com)

The 57 blog posts from RAINCLOUD (31) and BoFu, Baby (26) now live in the existing **GTM School** area.

- Article URLs: `/gtm-school/<slug>/`. These are static pages, one per post.
- Index: the GTM School view on the home page (`/#gtm-school`). It shows one card per article with its featured image, ahead of the original "Coming soon" lessons.
  - The All / Videos / Articles / Brand / Demand / Expand filters work on the new cards too.
- No new nav item was added.

## Build
```
python3 scripts/build_posts.py            # pages, cards in index.html, sitemap.xml, llms.txt, assets/cc.css
python3 scripts/build_posts.py --images   # also re-render featured images (needs Pillow + Liberation Sans)
python3 scripts/validate_posts.py         # titles, descriptions, canonicals, noindex, schema, FAQ match, links, image sizes
```
To add an article:
1. Drop a markdown file in `content/posts/<category>/`. It needs front matter `title`, `description`, `slug` and `date`, plus optional `takeaways` and `faqs`.
2. Set its topic (Brand / Demand / Expand) in `content/post-overrides.json`.
3. Run the build.

## What each article gets
- `<title>`, meta description, canonical and og/twitter tags.
- An og:image at 1200x630 jpg, and a featured image at 1600x1000 webp under 200 KB with alt text.
- JSON-LD `@graph` with Organization, Person (Colin Dowling), WebSite, BlogPosting, BreadcrumbList and FAQPage. The FAQPage matches the visible FAQ.
- Key takeaways, a mid-article CTA, and an inline Calendly embed (`#book`, 20-minute-go-to-market-w-colin, per-post UTMs).
- Three related GTM School articles.
- Links between migrated posts point to `/gtm-school/<slug>/`.
- Calendly links become the inline `#book` embed.
- Links to offer pages that did not move (rncld.com Standing Hour / Scorecard / fractional-CRO pages; bofubaby.com Map / pricing / guides) stay absolute to those sites.

## Preview / go-live switches
- `site.config.json`
  - `base_url` is used for canonicals, schema and the sitemap. It is currently `https://b2bcheatcode.com`.
  - `noindex: true` keeps `noindex, nofollow` on every article. At go-live, set it to false and rebuild.
  - Also remove the noindex meta in `index.html`.
- At go-live, replace `robots.txt` (currently `Disallow: /`) with `Allow: /` plus `Sitemap: https://b2bcheatcode.com/sitemap.xml`.

## Review items
- The merge candidates listed in `content/post-overrides.json` → `merge_flags` were migrated as-is. Each carries an HTML `<!-- REVIEW -->` comment.
- `what-the-free-15-minute-call-includes` describes a 15-minute BoFu call, but the page books the 20-minute Cheat Code call.
- The GTM School index is a client-side view (`/#gtm-school`), so crawlers reach articles through the sitemap and the related links. A crawlable `/gtm-school/` index page would help rankings. That is a follow-up item.
