# B2B Cheat Code go-live runbook

**Do not execute this runbook until Colin approves go-live in his own words.**
This file is the plan only. It does not attach a domain, change DNS, change robots/noindex on the live preview, or apply any redirects.

Preview stays noindex until step 4 is deliberately deployed. The b2bcc DigitalOcean app (`2d3fd69f-04b3-488d-b49e-88d03176d3c0`) currently has no custom domain and is served at https://b2bcc-5p5tz.ondigitalocean.app. Do not change ingress or redirect rules on raincloud-site, bofu-baby, or any other app as part of a preview deploy.

Sources for the DNS values below:
- [How to Manage Domains in App Platform](https://docs.digitalocean.com/products/app-platform/how-to/manage-domains/)
- [How to Add Static IP Addresses to App Platform Apps](https://docs.digitalocean.com/products/app-platform/how-to/add-ip-address/) (static ingress IPs, updated 2026-11-05)
- Live b2bcc app: region `nyc`, static site `web` from `colindowling/b2bcc` `main`, starter domain `b2bcc-5p5tz.ondigitalocean.app`, no domains attached.

---

## 1. Add the domains on the DigitalOcean app (do this before or with DNS)

In the DigitalOcean control panel: Apps → **b2bcc** → **Networking** → **Add domain**.

Add both:

- `b2bcheatcode.com`
- `www.b2bcheatcode.com`

Choose **You manage your domain** (nameservers stay at GoDaddy). App Platform will show a CNAME alias ending in `ondigitalocean.app`; that alias is this app's starter domain, `b2bcc-5p5tz.ondigitalocean.app`.

Do **not** enable DNSSEC on the domain. App Platform does not support DNSSEC-enabled domains.

If the zone already has CAA records, they must allow both `letsencrypt.org` and `pki.goog` or certificate issuance can fail.

## 2. GoDaddy DNS for b2bcheatcode.com

Colin sets these at GoDaddy when ready. Leave the nameservers on GoDaddy.

GoDaddy cannot CNAME the apex (`@`), so the root uses App Platform's public static ingress IPs (shared, free). `www` can CNAME to the starter domain.

| Type | Name | Value | TTL (seconds) |
| --- | --- | --- | --- |
| A | `@` | `162.159.140.98` | 600 |
| A | `@` | `172.66.0.96` | 600 |
| AAAA | `@` | `2606:4700:7::60` | 600 |
| AAAA | `@` | `2a06:98c1:58::60` | 600 |
| CNAME | `www` | `b2bcc-5p5tz.ondigitalocean.app.` | 600 |

Notes:

- If a parking or leftover A/AAAA/CNAME/ALTS record exists on `@` or `www`, remove or replace it so only the rows above remain.
- `www` may instead use the same four A/AAAA values as `@` if a CNAME is inconvenient. Do not mix a CNAME and A records on `www`.
- After adding the domains in step 1 and publishing DNS, wait until DigitalOcean shows the certificates as issued and `https://b2bcheatcode.com/` and `https://www.b2bcheatcode.com/` both serve this app. DNS can take up to 72 hours; it is often faster. Keep the site **noindex** during this wait.

Optional, after the custom domain is live: in the b2bcc app spec, add a rule that redirects the starter domain (`${STARTER_DOMAIN}`) to `b2bcheatcode.com` so the preview URL does not compete with the canonical host. See "Use Subdomain Routing" on the manage-domains page. Do not add this rule before the custom domain serves 200s with a valid certificate.

## 3. Confirm the custom domain before flipping indexing

On `https://b2bcheatcode.com` (not only the preview host):

- `/`, `/gtm-school/`, and each of the 52 `/gtm-school/<slug>/` pages return 200
- Each of those pages still has `noindex, nofollow` (expected until step 4)
- Featured images at `/img/posts/<slug>.webp` return 200
- `/sitemap.xml` and `/llms.txt` return 200
- `www` either serves the same site or 301s to the apex (decide one canonical host; the built canonicals use the apex `https://b2bcheatcode.com/...`)

## 4. Noindex and robots flip (one deploy, after step 3)

Still do not apply redirects in this step.

1. In `site.config.json`, set `"noindex": false`.
2. Replace `robots.txt` with:

```
User-agent: *
Allow: /

Sitemap: https://b2bcheatcode.com/sitemap.xml
```

3. Run `python3 scripts/build_posts.py` so every article and `/gtm-school/` rebuild with `index, follow, max-image-preview:large` and a canonical on `b2bcheatcode.com`.
4. Deploy that commit to `colindowling/b2bcc` `main` (b2bcc app only).
5. Recheck the URLs in step 3: `noindex` is gone, `robots.txt` allows crawlers and lists the sitemap, titles and schema are unchanged, Calendly is still the 20-minute event.

## 5. Sitemap submission

After step 4 is live on the custom domain:

1. Create a Google Search Console domain or URL-prefix property for `b2bcheatcode.com` (and `www` if it is not a domain property).
2. Submit `https://b2bcheatcode.com/sitemap.xml`.
3. The sitemap lists the homepage, `/gtm-school/`, and all 52 articles (with image entries).
4. A Bing Webmaster Tools sitemap submission is optional and uses the same URL.

A Search Console Change of Address for bofubaby.com needs a verified bofubaby.com property, which did not exist as of 2026-12-02. Start verification only if Colin wants that tool used.

## 6. Redirect application (last, and only after Colin OKs)

File: `/workspace/cheatcode-migration/redirect-map.csv` (copy also in the repo at `docs/redirect-map.csv`).

**63 rows, posts only.** Every leftover non-post row for rncld.com and bofubaby.com was removed. The rncld.com homepage, offer pages, problem pages, and all bofubaby.com non-post pages (home, offers, pricing, about, contact, keyword pages) stay live on those sites. Do not add rules for them.

Do not apply any rule until:

- its `new_url` returns 200 on `https://b2bcheatcode.com` (hash targets such as `/#contact` count as the homepage 200 plus the `#contact` view), and
- Colin has approved go-live.

Application order, taken from the `rule_order` column:

1. Apply every row marked `specific` first (each `/blog/<slug>` path, including merges, slug changes, and retired stubs).
2. Apply the two `prefix (apply last)` rows only after the specific rules are in place:
   - `https://rncld.com/blog/` → `https://b2bcheatcode.com/gtm-school/`
   - `https://www.bofubaby.com/blog/` → `https://b2bcheatcode.com/gtm-school/`
   If a prefix rule is installed first, it will swallow every post URL.

Special targets to preserve exactly as mapped:

- `https://www.bofubaby.com/blog/what-the-free-15-minute-call-includes/` → `https://b2bcheatcode.com/#contact`
- `https://rncld.com/blog/why-is-our-outbound-not-working.html` → `https://rncld.com/problems/outbound-not-landing/` (stays on rncld.com)
- `https://rncld.com/blog/claudeforce-for-hubspot.html` → `https://www.withants.com/blog/claudeforce-for-hubspot/`

Apply the rules on the **old** hosts (the raincloud-site / rncld.com and bofu-baby / bofubaby.com apps or their current ingress). Do **not** add these redirects on the b2bcc app. Do **not** change any non-post path on either old site.

After they are live, spot-check a renamed slug, a merged slug, a rejected-merge slug, a blog index, and the 15-minute-call URL. Each should 301 in one hop to the mapped target, with no redirect chain through a 404.

---

## Checklist (all still pending Colin)

- [ ] Colin approves go-live
- [ ] Domains added on the b2bcc app (not done)
- [ ] GoDaddy DNS records published (not done)
- [ ] Certificates issued; apex and www serve the app
- [ ] Spot-check 200s on the custom domain while still noindex
- [ ] noindex/robots flip deployed
- [ ] Sitemap submitted
- [ ] Redirects applied, specific then prefix
- [ ] Old post URLs verified
