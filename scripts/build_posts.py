#!/usr/bin/env python3
"""Build GTM School articles for B2B Cheat Code.

Reads content/posts/<category>/*.md (front matter + markdown or HTML body) and writes:
  gtm-school/<slug>/index.html   static article pages (SEO head, JSON-LD, FAQ, inline Calendly)
  img/posts/<slug>.webp          featured image (1600x1000, used on GTM School cards + hero)
  img/posts/og/<slug>.jpg        1200x630 social image
  assets/cc.css                  site styles, copied verbatim from index.html's <style>
  index.html                     only the block between /*POSTS:START*/ and /*POSTS:END*/
  sitemap.xml, llms.txt
Run from the repo root:  python3 scripts/build_posts.py
Needs: markdown, PyYAML, Pillow (images are skipped if Pillow or fonts are missing and files already exist).
"""
import json, re, os, glob, html, math, hashlib, datetime
import yaml, markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
CFG = json.load(open('site.config.json'))
BASE = CFG['base_url'].rstrip('/')
CAL = CFG['calendly_url']
NOINDEX = CFG.get('noindex', True)
TOPIC_C = {'Brand': '#FFC800', 'Demand': '#FF4F9A', 'Expand': '#2ED3A0'}
SECTION = '/gtm-school/'

# ---------- content ----------
def load_posts():
    posts = []
    for f in sorted(glob.glob('content/posts/*/*.md')):
        cat = f.split('/')[2]
        raw = open(f, encoding='utf-8').read()
        _, fm, body = raw.split('---', 2)
        m = yaml.safe_load(fm)
        m['cat'] = cat
        m['body_src'] = body.strip()
        m['date'] = str(m.get('date'))
        m['updated'] = str(m.get('updated') or m['date'])
        posts.append(m)
    return posts

POSTS = load_posts()
SLUGS = {p['slug'] for p in POSTS}
BY = {p['slug']: p for p in POSTS}
OV = json.load(open('content/post-overrides.json'))  # topic (Brand/Demand/Expand), merge flags

REN = OV.get('renamed', {})
AWAY = OV.get('merged_away', {})
MODE = CFG.get('author_mode', {})
BRANDS = CFG.get('brands', {})

def rw(href, cat):
    """Rewrite links from the old RAINCLOUD / BoFu Baby sites.

    /gtm-school/ lives on this site, so those paths stay relative. Other
    root-relative paths are service pages that stayed on rncld.com or bofubaby.com.
    """
    h = href.strip()
    if 'calendly.com' in h:
        return '#book'
    # Absolute old-host copies of a GTM School URL belong here, not on rncld.com.
    m_here = re.match(r'^https?://(?:www\.)?(?:rncld|bofubaby)\.com(/gtm-school(?:/[^?#]*)?)([?#].*)?$', h)
    if m_here:
        return m_here.group(1) + (m_here.group(2) or '')
    m = re.match(r'^(?:https?://(?:www\.)?(?:rncld|bofubaby)\.com)?/blog/([a-z0-9-]+?)(?:\.html|/)?(#.*)?$', h)
    if m:
        s = m.group(1)
        if s == 'claudeforce-for-hubspot':
            return 'https://www.withants.com/blog/claudeforce-for-hubspot/'
        s = REN.get(s, s)
        if s in AWAY: return AWAY[s]
        if s in SLUGS:
            return SECTION + s + '/' + (m.group(2) or '')
    if re.match(r'^(?:https?://(?:www\.)?(?:rncld|bofubaby)\.com)?/blog/?$', h):
        return '/gtm-school/'
    if h.startswith('/') and not h.startswith('//'):
        path = h.split('#', 1)[0].split('?', 1)[0]
        if path == '/gtm-school' or path.startswith('/gtm-school/'):
            return h
        if cat == 'bofu-content':
            if h.startswith('/15minutes5xtraffic') or h.startswith('/contact'): return '#book'
            return 'https://www.bofubaby.com' + h
        if h.startswith('/scorecard/#teardown') or h.startswith('/contact'): return '#book'
        return 'https://rncld.com' + h
    return h

def rewrite_links(htm, cat):
    def sub(mo):
        new = rw(html.unescape(mo.group(1)), cat)
        ext = new.startswith('http') and 'b2bcheatcode' not in new
        return 'href="%s"%s' % (html.escape(new, quote=True), ' rel="noopener"' if ext else '')
    return re.sub(r'href="([^"]*)"', sub, htm)

def body_html(p):
    if p.get('format') == 'html':
        h = p['body_src']
    else:
        h = markdown.markdown(p['body_src'], extensions=['extra', 'sane_lists', 'smarty'])
    h = re.sub(r'<h1\b', '<h2', h).replace('</h1>', '</h2>')
    def hid(mo):
        txt = re.sub('<[^>]+>', '', mo.group(2))
        i = re.sub(r'[^a-z0-9]+', '-', html.unescape(txt).lower()).strip('-')[:60]
        return '<h2 id="%s"%s>' % (i, mo.group(1))
    h = re.sub(r'<h2((?:\s[^>]*)?)>(.*?)(?=</h2>)', lambda mo: hid(mo) + mo.group(2), h, flags=re.S)
    h = re.sub(r'<h2 id="([^"]*)"((?:\s[^>]*)?) id="[^"]*"', r'<h2 id="\1"\2', h)
    return rewrite_links(h, p['cat'])

def words(t): return len(re.sub('<[^>]+>', ' ', t).split())
def esc(s): return html.escape(str(s or ''), quote=True)
def ymd(d): return datetime.date.fromisoformat(d[:10])
def nice(d): return ymd(d).strftime('%B %-d, %Y')
def is_org(p): return MODE.get(p['cat'], 'person') == 'org'

# ---------- shared chrome, pulled from index.html so it never drifts ----------
IDX = open('index.html', encoding='utf-8').read()
css = re.search(r'<style>(.*?)</style>', IDX, re.S).group(1)
os.makedirs('assets', exist_ok=True)
open('assets/cc.css', 'w').write('/* Generated by scripts/build_posts.py from index.html <style>. Do not edit here. */\n' + css.strip() + '\n')
hdr = re.search(r'(<header class="nav">.*?</header>\s*<div class="mnav".*?</div>)', IDX, re.S).group(1)
ftr = re.search(r'(<footer>.*?</footer>)', IDX, re.S).group(1)
def realize(x, current=None):
    x = x.replace('class="brand" href="#"', 'class="brand" href="/"')
    x = re.sub(r'href="#([a-z-]*)"', lambda m: 'href="/#%s"' % m.group(1) if m.group(1) else 'href="/"', x)
    x = x.replace('src="img/', 'src="/img/')
    if current:
        x = x.replace('class="nav-link" href="/gtm-school/" data-p="gtm-school"', 'class="nav-link on" href="/gtm-school/" data-p="gtm-school"')
        x = re.sub(r'<a href="/gtm-school/" data-p="gtm-school">', '<a class="on" href="/gtm-school/" data-p="gtm-school">', x)
    return x
HDR, FTR = realize(hdr), realize(ftr)
HDR_SCHOOL, FTR_SCHOOL = realize(hdr, "gtm-school/"), realize(ftr)

def ld(obj): return '<script type="application/ld+json">%s</script>' % json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

def brand_node(cat):
    b = BRANDS[cat]
    n = {'@type': 'Organization', '@id': BASE + '/' + b['id'], 'name': b['name'], 'parentOrganization': {'@id': BASE + '/#org'}}
    if b.get('alternateName'): n['alternateName'] = b['alternateName']
    if b.get('url'): n['url'] = b['url']
    return n
def org_node(p):
    n = {'@type': 'Organization', '@id': BASE + '/#org', 'name': 'B2B Cheat Code', 'url': BASE + '/',
         'logo': {'@type': 'ImageObject', 'url': BASE + '/img/og-default.jpg'},
         'address': {'@type': 'PostalAddress', 'addressLocality': 'Fort Worth', 'addressRegion': 'TX', 'addressCountry': 'US'},
         'subOrganization': [{'@id': BASE + '/' + BRANDS[c]['id']} for c in BRANDS]}
    if not is_org(p): n['founder'] = {'@id': BASE + '/#colin'}
    return n
PERSON = {'@type': 'Person', '@id': BASE + '/#colin', 'name': 'Colin Dowling', 'url': BASE + '/#about', 'jobTitle': 'Founder', 'worksFor': {'@id': BASE + '/#org'}}
SITE = {'@type': 'WebSite', '@id': BASE + '/#website', 'name': 'B2B Cheat Code', 'url': BASE + '/', 'publisher': {'@id': BASE + '/#org'}, 'inLanguage': 'en-US'}
BLOG = {'@type': 'Blog', '@id': BASE + '/#gtm-school', 'name': 'GTM School', 'url': BASE + '/gtm-school/', 'publisher': {'@id': BASE + '/#org'}, 'isPartOf': {'@id': BASE + '/#website'}}

def topic(p): return OV['topic'].get(p['slug'], 'Demand')

def related(p, n=3):
    rel = [REN.get(s, s) for s in (p.get('related') or [])]
    rel = [s for s in rel if s in SLUGS and s != p['slug']]
    same = sorted([q for q in POSTS if q['slug'] != p['slug'] and q['slug'] not in rel and topic(q) == topic(p)],
                  key=lambda q: (q['cat'] != p['cat'], -ymd(q['updated']).toordinal()))
    out = list(dict.fromkeys(rel + [q['slug'] for q in same]))
    return [BY[s] for s in out[:n]]

def card(q, lazy=True):
    k = topic(q)
    return ('<article class="sc sc-post" data-t="article" data-k="{k}" style="--c:{c}"><a class="sc-a" href="{u}">'
            '<div class="sc-m sc-img"><img src="/img/posts/{s}.webp" alt="{alt}" width="1600" height="1000"{lz} decoding="async"></div>'
            '<span class="sc-k">{k} / Article</span><h3>{t}</h3><p>{d}</p><span class="sc-go">Read article <span aria-hidden="true">&rarr;</span></span></a></article>'
            ).format(k=k, c=TOPIC_C[k], u=SECTION + q['slug'] + '/', s=q['slug'], alt=esc(alt_text(q)), lz=' loading="lazy"' if lazy else '',
                     t=esc(q['title']), d=esc(q.get('excerpt') or q['description']))

def alt_text(q): return 'GTM School graphic: %s, %s article on B2B Cheat Code' % (q['title'].rstrip('?.'), topic(q).lower())

CTA = {  # rendered constants (AEO spec 7.1); no retired offers, no prices
  'sales-and-gtm': ('Start with the free 20 Minute Teardown.', 'A 20-minute call that scores the 40 points of your go-to-market visible from public sources, and the one fix that matters most right now.', 'Book the 20-minute call'),
  'bofu-content': ('Book a free 20-minute BoFu Autopsy call.', 'Five high-intent searches your buyers make, where you are missing from them, and whether AI tools name you or a competitor.', 'Book the 20-minute call'),
}
BOOK = {
  'sales-and-gtm': ('Fix my GTM in 20 minutes', 'Pick a time below. Twenty minutes with Colin, no deck, and you leave with the next move.'),
  'bofu-content': ('Your free 20-minute BoFu Autopsy', 'Pick a time below. Twenty minutes, no deck. You leave with five high-intent searches and where you are missing from them.'),
}
def cta_mid(p):
    t, s, b = CTA[p['cat']]
    return '<aside class="p-cta t-blue"><p class="p-cta-h">%s</p><p>%s</p><a class="cta" href="#book" data-cta="mid">%s</a></aside>' % (esc(t), esc(s), esc(b))

def meta_desc(p):
    d = OV.get('meta_description', {}).get(p['slug']) or p['description'].strip()
    if len(d) <= 155: return d
    # shorten from the answer paragraph at a sentence boundary
    out = ''
    for sent in re.split(r'(?<=[.!?])\s+', p['answer']):
        if len(out) + len(sent) + 1 > 155: break
        out = (out + ' ' + sent).strip()
    return out or d[:152].rsplit(' ', 1)[0] + '...'

def page(p):
    s, k, cat = p['slug'], topic(p), p['cat']
    org = is_org(p)
    url = BASE + SECTION + s + '/'
    body = body_html(p)
    hs = [m.start() for m in re.finditer(r'<h2[\s>]', body)]
    if len(hs) >= 3: body = body[:hs[2]] + cta_mid(p) + body[hs[2]:]
    elif len(hs) == 2: body = body[:hs[1]] + cta_mid(p) + body[hs[1]:]
    faqs = p.get('faqs') or []
    tk = p.get('takeaways') or []
    wc = words(body) + words(p['answer']) + sum(words(f['a']) for f in faqs)
    rt = max(2, math.ceil(wc / 230))
    rel = related(p)
    utm = 'utm_source=%s&utm_medium=site&utm_campaign=gtm_school_%s&utm_content=article_end' % (CFG['utm_source'], s)
    cal = CAL + '?hide_event_type_details=1&hide_gdpr_banner=1&background_color=0b0b0c&text_color=ffffff&primary_color=2d5bff&' + utm
    desc = meta_desc(p)
    title = p['title'].strip()
    st = p.get('seo_title') or OV.get('seo_title', {}).get(s) or title
    ttag = st if (len(st) > 45 or '|' in st) else st + ' | B2B Cheat Code'
    img = BASE + '/img/posts/og/' + s + '.jpg'
    pub, mod = p['date'][:10], p['updated'][:10]
    author_ref = {'@id': BASE + '/' + BRANDS[cat]['id']} if org else {'@id': BASE + '/#colin'}
    art = {'@type': 'BlogPosting', '@id': url + '#article', 'headline': title[:110], 'description': desc, 'url': url,
           'mainEntityOfPage': {'@id': url + '#webpage'}, 'datePublished': pub, 'dateModified': mod,
           'image': [img, BASE + '/img/posts/' + s + '.webp'], 'author': author_ref, 'publisher': {'@id': BASE + '/#org'},
           'isPartOf': {'@id': BASE + '/#gtm-school'}, 'articleSection': 'GTM School / ' + k, 'keywords': p.get('target_query', ''),
           'wordCount': wc, 'inLanguage': 'en-US'}
    if p.get('alternative_headline'): art['alternativeHeadline'] = p['alternative_headline']
    graph = [org_node(p)] + [brand_node(c) for c in BRANDS] + [SITE, BLOG]
    if not org: graph.append(PERSON)
    graph += [art,
        {'@type': 'WebPage', '@id': url + '#webpage', 'url': url, 'name': st, 'isPartOf': {'@id': BASE + '/#website'},
         'breadcrumb': {'@id': url + '#breadcrumb'}, 'primaryImageOfPage': {'@type': 'ImageObject', 'url': img},
         'datePublished': pub, 'dateModified': mod, 'inLanguage': 'en-US',
         'speakable': {'@type': 'SpeakableSpecification', 'cssSelector': ["[data-aeo='answer']", "[data-aeo='takeaways']"]}},
        {'@type': 'BreadcrumbList', '@id': url + '#breadcrumb', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': BASE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'GTM School', 'item': BASE + '/gtm-school/'},
            {'@type': 'ListItem', 'position': 3, 'name': title, 'item': url}]}]
    if faqs:
        graph.append({'@type': 'FAQPage', '@id': url + '#faq', 'mainEntity': [
            {'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in faqs]})
    flag = OV['merge_flags'].get(s)
    review = '<!-- REVIEW: %s -->\n' % esc(flag) if flag else ''
    robots = '<meta name="robots" content="noindex, nofollow"><!-- PREVIEW ONLY: remove at go-live (site.config.json noindex) -->' if NOINDEX else '<meta name="robots" content="index, follow, max-image-preview:large">'
    tk_html = ('<div class="p-tk" data-aeo="takeaways"><h2 class="lab">Key takeaways</h2><ul>%s</ul></div>' % ''.join('<li>%s</li>' % esc(t) for t in tk)) if tk else ''
    faq_html = ('<section class="p-faq" id="faq"><h2>Common questions</h2>%s</section>' % ''.join(
        '<div class="p-q"><h3>%s</h3><p>%s</p></div>' % (esc(f['q']), esc(f['a'])) for f in faqs)) if faqs else ''
    changed = ('<p class="p-changed"><strong>What changed on %s:</strong> %s</p>' % (nice(mod), esc(p['modified_reason']))) if p.get('modified_reason') and mod != pub else ''
    byline = ('By <a href="/#about">Colin Dowling</a>' if not org else 'By %s' % esc(BRANDS[cat]['name']))
    dates = 'Published <time datetime="%s">%s</time>' % (pub, nice(pub)) + (' <span aria-hidden="true">&middot;</span> Updated <time datetime="%s">%s</time>' % (mod, nice(mod)) if mod != pub else '')
    sub = '<p class="p-alt">%s</p>' % esc(p['alternative_headline']) if p.get('alternative_headline') else ''
    bh, bl = BOOK[cat]
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{robots}
<title>{esc(ttag)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="B2B Cheat Code">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{esc(st)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(alt_text(p))}">
<meta property="article:published_time" content="{pub}">
<meta property="article:modified_time" content="{mod}">
<meta property="article:section" content="{k}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(st)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{img}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@1,800;1,900&display=swap" rel="stylesheet">
<link rel="preload" as="image" href="/img/posts/{s}.webp">
<link rel="stylesheet" href="/assets/cc.css">
<link rel="stylesheet" href="/assets/post.css">
{ld({'@context': 'https://schema.org', '@graph': graph})}
</head>
<body class="post-page">
{review}{HDR_SCHOOL}
<main id="main">
<section class="l-hero t-ink p-hero"><div class="wrap">
  <nav class="p-crumbs" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">/</span><a href="/gtm-school/">GTM School</a><span aria-hidden="true">/</span><span>{k}</span></nav>
  <span class="lab lab-a" style="color:{TOPIC_C[k]}">GTM School / {k} / Article</span>
  <h1>{esc(title)}</h1>
  {sub}
  <p class="p-meta">{byline} <span aria-hidden="true">&middot;</span> {dates} <span aria-hidden="true">&middot;</span> {rt} min read</p>
</div></section>
<section class="t-bone p-wrap"><div class="wrap p-grid">
  <figure class="p-fig" style="--c:{TOPIC_C[k]}"><img src="/img/posts/{s}.webp" alt="{esc(alt_text(p))}" width="1600" height="1000" fetchpriority="high" decoding="async"></figure>
  <article class="p-body" id="article">
    <p class="p-answer" data-aeo="answer">{esc(p['answer'])}</p>
    {tk_html}
    {body}
    {faq_html}
    {changed}
  </article>
</div></section>
<section class="sec t-ink p-book" id="book"><div class="wrap">
  <span class="lab lab-a">Book a call</span>
  <h2 class="mid-big">{esc(bh)}</h2>
  <p class="lede" style="margin-top:22px">{esc(bl)}</p>
  <div class="calendly-wrapper" id="cal"><div class="calendly-inline-widget" data-url="{esc(cal)}" data-lazy="1"></div></div>
</div></section>
<section class="sec t-ink p-rel" style="padding-top:0"><div class="wrap">
  <span class="lab">Keep reading in GTM School</span>
  <div class="school">{''.join(card(q) for q in rel)}</div>
  <p style="margin-top:36px"><a class="gs-btn" href="/gtm-school/">All GTM School articles <span aria-hidden="true">&rarr;</span></a></p>
</div></section>
</main>
{FTR_SCHOOL}
<script src="/assets/post.js" defer></script>
</body>
</html>
'''

def school_placeholders():
    m = re.search(r'const SCHOOL = (\[.*?\]);', IDX, re.S)
    return __import__('ast').literal_eval(m.group(1)) if m else []

def soon_card(row):
    t, k, ti, d, im = row
    if t == 'video':
        media = ('<div class="sc-m"><div class="ph color"><img src="/img/%s" alt="" width="800" height="500" loading="lazy" decoding="async"></div>'
                 '<span class="play" aria-hidden="true"></span></div>') % esc(im)
    else:
        media = '<div class="sc-m"><span class="sc-t">Article</span></div>'
    return ('<article class="sc" data-t="%s" data-k="%s" style="--c:%s">%s'
            '<span class="sc-k">%s / %s</span><h3>%s</h3><p>%s</p><span class="soon">Coming soon</span></article>'
            ) % (esc(t), esc(k), TOPIC_C[k], media, esc(k), 'Video' if t == 'video' else 'Article', esc(ti), esc(d))

def write_index(posts):
    url = BASE + '/gtm-school/'
    desc = 'Articles and short videos on brand, demand and expansion for B2B owners, heads of sales and heads of marketing. Practical, plain and free.'
    title = 'GTM School | B2B Cheat Code'
    today = max(p['updated'][:10] for p in posts)
    cards = ''.join(card(p, lazy=(i > 2)) for i, p in enumerate(posts)) + ''.join(soon_card(r) for r in school_placeholders())
    chips = ''.join(
        '<button class="chip%s" type="button" data-f="%s">%s</button>' % (' on' if i == 0 else '', f, l)
        for i, (f, l) in enumerate([('all', 'All'), ('video', 'Videos'), ('article', 'Articles'), ('Brand', 'Brand'), ('Demand', 'Demand'), ('Expand', 'Expand')])
    )
    items = [{'@type': 'ListItem', 'position': i, 'url': BASE + SECTION + p['slug'] + '/', 'name': p['title']} for i, p in enumerate(posts, 1)]
    graph = [org_node(posts[0] if posts else {'cat': 'sales-and-gtm'})] + [brand_node(c) for c in BRANDS] + [SITE,
        {'@type': 'Blog', '@id': BASE + '/#gtm-school', 'name': 'GTM School', 'url': url, 'publisher': {'@id': BASE + '/#org'}, 'isPartOf': {'@id': BASE + '/#website'}},
        {'@type': 'CollectionPage', '@id': url + '#webpage', 'url': url, 'name': 'GTM School', 'description': desc,
         'isPartOf': {'@id': BASE + '/#website'}, 'breadcrumb': {'@id': url + '#breadcrumb'},
         'mainEntity': {'@id': url + '#itemlist'}, 'dateModified': today, 'inLanguage': 'en-US'},
        {'@type': 'ItemList', '@id': url + '#itemlist', 'name': 'GTM School articles', 'numberOfItems': len(posts),
         'itemListOrder': 'https://schema.org/ItemListOrderDescending', 'itemListElement': items},
        {'@type': 'BreadcrumbList', '@id': url + '#breadcrumb', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': BASE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'GTM School', 'item': url}]}]
    robots = '<meta name="robots" content="noindex, nofollow"><!-- PREVIEW ONLY: remove at go-live (site.config.json noindex) -->' if NOINDEX else '<meta name="robots" content="index, follow, max-image-preview:large">'
    page_html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
ROBOTS
<title>TITLE</title>
<meta name="description" content="DESC">
<link rel="canonical" href="URL">
<meta property="og:type" content="website">
<meta property="og:site_name" content="B2B Cheat Code">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="GTM School">
<meta property="og:description" content="DESC">
<meta property="og:url" content="URL">
<meta property="og:image" content="OG">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="GTM School">
<meta name="twitter:description" content="DESC">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@1,800;1,900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/cc.css">
<link rel="stylesheet" href="/assets/post.css">
JSONLD
</head>
<body class="school-index t-ink">
HEADER
<main id="main">
<section class="l-hero t-ink"><div class="wrap">
  <nav class="p-crumbs" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">/</span><span>GTM School</span></nav>
  <span class="lab lab-a">GTM School</span>
  <h1>Go-to-market tips anyone can understand</h1>
  <p class="lede" style="margin-top:22px">DESC</p>
  <div class="chips" role="group" aria-label="Filter lessons">CHIPS</div>
</div></section>
<section class="sec t-ink" style="padding-top:0"><div class="wrap">
  <div class="school">CARDS</div>
</div></section>
<section class="sec t-blue"><div class="wrap">
  <h2 class="mid-big">Not sure where to start?</h2>
  <p class="lede" style="margin-top:22px">Book a free 20-minute call and we will point you to the next move that fits where you are.</p>
  <a class="cta" href="/#contact">Fix my GTM in 20 minutes</a>
</div></section>
</main>
FOOTER
<script src="/assets/post.js" defer></script>
</body>
</html>
"""
    page_html = (page_html
        .replace('ROBOTS', robots)
        .replace('TITLE', esc(title))
        .replace('DESC', esc(desc))
        .replace('URL', url)
        .replace('OG', BASE + '/img/og-default.jpg')
        .replace('JSONLD', ld({'@context': 'https://schema.org', '@graph': graph}))
        .replace('HEADER', HDR_SCHOOL)
        .replace('FOOTER', FTR_SCHOOL)
        .replace('CHIPS', chips)
        .replace('CARDS', cards))
    os.makedirs('gtm-school', exist_ok=True)
    open('gtm-school/index.html', 'w', encoding='utf-8').write(page_html)

def build():
    posts = sorted(POSTS, key=lambda p: (-ymd(p['updated']).toordinal(), p['title']))
    for p in posts:
        d = 'gtm-school/%s' % p['slug']
        os.makedirs(d, exist_ok=True)
        open(d + '/index.html', 'w', encoding='utf-8').write(page(p))
    # GTM School cards in the SPA
    data = [[topic(p), p['title'], p.get('excerpt') or p['description'], SECTION + p['slug'] + '/', '/img/posts/%s.webp' % p['slug'], alt_text(p)] for p in posts]
    block = '/*POSTS:START*/\nconst POSTS = ' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + ';\n/*POSTS:END*/'
    idx = re.sub(r'/\*POSTS:START\*/.*?/\*POSTS:END\*/', lambda m: block, IDX, flags=re.S)
    assert idx != IDX or block in IDX, 'POSTS markers missing in index.html'
    open('index.html', 'w', encoding='utf-8').write(idx)
    # sitemap (home + articles; hash routes are not separate URLs)
    today = max(p['updated'][:10] for p in posts)
    urls = [
        '<url><loc>%s/</loc><lastmod>%s</lastmod></url>' % (BASE, today),
        '<url><loc>%s/gtm-school/</loc><lastmod>%s</lastmod></url>' % (BASE, today),
    ] + [
        '<url><loc>%s%s%s/</loc><lastmod>%s</lastmod><image:image><image:loc>%s/img/posts/%s.webp</image:loc></image:image></url>' % (BASE, SECTION, p['slug'], p['updated'][:10], BASE, p['slug']) for p in posts]
    open('sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + '\n'.join(urls) + '\n</urlset>\n')
    # llms.txt
    L = ['# B2B Cheat Code', '', '> B2B Cheat Code helps B2B owners, heads of sales and heads of marketing grow: brand, demand and expansion. Fort Worth, TX. GTM School articles from the RAINCLOUD (sales and go-to-market) and BoFu, Baby (bottom-of-funnel content and AI answer visibility) series.', '',
         '## GTM School', '', '- Index: %s/gtm-school/' % BASE, '', '## GTM School articles', '']
    for kk in ('Brand', 'Demand', 'Expand'):
        ps = [p for p in posts if topic(p) == kk]
        if not ps: continue
        L += ['### ' + kk, ''] + ['- [%s](%s%s%s/): %s' % (p['title'], BASE, SECTION, p['slug'], meta_desc(p)) for p in ps] + ['']
    open('llms.txt', 'w').write('\n'.join(L))
    write_index(posts)
    print('built', len(posts), 'articles and the /gtm-school/ index')

if __name__ == '__main__':
    import sys
    if '--images' in sys.argv or not all(os.path.exists('img/posts/%s.webp' % p['slug']) for p in POSTS):
        from make_images import make_all
        make_all(POSTS, topic)
    build()
