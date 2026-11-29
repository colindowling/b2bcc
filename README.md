# b2bcheatcode.com

Static, no-build marketing site. One HTML file plus an `img/` folder. No framework, no package manager, no bundler.

## Repo layout

```
index.html          the whole site (HTML, CSS, JS inline)
img/                photos, hero video, headshot
img/logos/          client logos (mono PNGs, recolored by CSS per section)
README.md           this file
```

## Run locally

Open `index.html` in a browser, or serve the folder:

```
python3 -m http.server 8000     # then visit http://localhost:8000
```

## Deploy

It is plain static files, so any static host works. Publish the repo root.

- **Cloudflare Pages / Netlify / Vercel:** connect the GitHub repo, build command: none, output directory: `/` (repo root).
- **GitHub Pages:** Settings > Pages > deploy from branch `main`, folder `/ (root)`. Set the custom domain to b2bcheatcode.com and add the DNS records GitHub lists.
- **S3 + CloudFront / nginx:** upload `index.html` and `img/` as-is. No rewrite rules needed.

Routing is hash-based (`#about`, `#privacy`, `#contact`, `#gtm-school`, `#p-owner-found-s`), so no server-side rewrites are required.

Serve `img/hero.mp4` with range requests (all the hosts above do) and gzip/brotli on `index.html`.

## What needs finishing before launch

1. **Form backend.** Both forms (the "Outside-In Growth Review" on every landing page, and the Contact page) are mock-only. Set `CONFIG.webhookUrl` near the top of the `<script>` block in `index.html` to a CRM or form webhook that accepts a JSON POST. With it empty, the forms show a "Preview: nothing was sent" panel. Landing form payload includes role, stage, size, name, email, company and source; contact payload is `{source, name, email, company, message}`. If the endpoint needs different field names or CORS headers, edit `submit` / `submitContact` (search for `webhookUrl`).
2. **LinkedIn link.** `LINKEDIN_URL` (search `const LINKEDIN_URL`) is currently a people-search placeholder. Replace with Colin's real profile URL.
3. **Placeholder tags.** `CONFIG.showPlaceholderTags` is `true`, which shows "Placeholder" tags on the industry case-study tiles. Set to `false` once real case studies replace them, or replace the tile copy first.
4. **GTM School page.** The nine cards are "Coming soon" placeholders with sample titles. Replace them with real posts and videos.
5. **Privacy Policy.** Draft text in the `privacy` page of `renderPage()`. Have counsel review it, and update it to match whatever form backend, analytics and cookies are used.
6. **Missing logos.** wrrk and Sightview Software. Drop mono PNGs into `img/logos/`, then add entries to the `LOGOS` array. Format: `['file-slug','Display Name',widthPx]`.
7. **SEO/analytics (not included).** Add meta description, Open Graph tags, favicon, canonical URL, and an analytics snippet in `<head>`. Because routing is hash-based, individual landing pages are not separately indexable; if SEO per page matters, convert to real routes.

## Where things live in index.html

- `<style>`: themes `.t-ink`, `.t-bone`, `.t-blue` via CSS variables; logo recolor via `--lf`.
- `CONFIG`: webhook URL, placeholder tag toggle.
- `ROLES`, `STAGES`, `SIZES` and the landing copy: drive the 64 role/stage/size landing pages.
- `LOGOS`: client logo band.
- `HIW`: the "How it works" timeline.
- `whoHtml()`: "Who is behind this" bio section (home and About).
- `renderHome()`, `renderLanding()`, `renderPage()`: page templates. `route()` picks one from `location.hash`.

## Fonts

Montserrat (italic 800/900) is loaded from Google Fonts for the wordmark. Remaining text uses system fallbacks. Self-host the font if you want zero third-party requests.

## Notes

- Hero video `img/hero.mp4` is about 4.6 MB; `hero-poster.jpg` is the fallback frame.
- Logos are single-color alpha PNGs. Do not add colored logos; the CSS filter will flatten them.
