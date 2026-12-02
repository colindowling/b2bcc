#!/usr/bin/env python3
"""Quick SEO/AEO checks on built GTM School articles. Exit 1 on any error."""
import glob, json, os, re, sys
from bs4 import BeautifulSoup
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CFG = json.load(open('site.config.json')); BASE = CFG['base_url'].rstrip('/')
errs, warns, titles, descs = [], [], {}, {}
files = sorted(glob.glob('gtm-school/*/index.html'))
for f in files:
    slug = f.split('/')[1]; s = BeautifulSoup(open(f).read(), 'lxml')
    def E(m): errs.append(f'{slug}: {m}')
    def W(m): warns.append(f'{slug}: {m}')
    t = s.title.get_text() if s.title else ''
    if not t: E('no title')
    elif len(t) > 70: W(f'title {len(t)} chars')
    titles.setdefault(t, []).append(slug)
    d = (s.find('meta', attrs={'name': 'description'}) or {}).get('content', '')
    if not 50 <= len(d) <= 170: W(f'description {len(d)} chars')
    descs.setdefault(d, []).append(slug)
    c = (s.find('link', rel='canonical') or {}).get('href')
    if c != f'{BASE}/gtm-school/{slug}/': E(f'canonical {c}')
    r = (s.find('meta', attrs={'name': 'robots'}) or {}).get('content', '')
    if CFG['noindex'] and 'noindex' not in r: E('noindex missing on preview')
    if len(s.find_all('h1')) != 1: E('h1 count %d' % len(s.find_all('h1')))
    for p in ('og:title', 'og:description', 'og:image', 'og:url'):
        if not s.find('meta', property=p): E('missing ' + p)
    og = s.find('meta', property='og:image')['content'].replace(BASE, '.')
    if not os.path.exists(og): E('og image missing')
    img = f'img/posts/{slug}.webp'
    if not os.path.exists(img): E('featured image missing')
    elif os.path.getsize(img) >= 200_000: E('featured image >= 200KB')
    for im in s.find_all('img'):
        if not im.get('alt'): E('img without alt')
    types = set()
    for sc in s.find_all('script', type='application/ld+json'):
        try: g = json.loads(sc.string)
        except Exception as e: E('JSON-LD parse: %s' % e); continue
        for n in g.get('@graph', [g]): types.add(n.get('@type'))
        faq = [n for n in g.get('@graph', []) if n.get('@type') == 'FAQPage']
        vis = s.get_text(' ')
        for n in faq:
            for q in n['mainEntity']:
                if q['name'] not in vis: E('FAQ question not visible: ' + q['name'][:40])
    for need in ('Organization', 'WebSite', 'BlogPosting', 'BreadcrumbList', 'FAQPage', 'Person'):
        if need not in types: E('schema missing ' + need)
    for a in s.find_all('a', href=True):
        h = a['href']
        if '30min' in h: E('/30min link')
        if 'calendly.com' in h: E('calendly new-tab link (should be inline #book)')
        if h.startswith('/') and not h.startswith('//'):
            p = h.split('#')[0].split('?')[0]
            if p and p != '/' and not os.path.exists('.' + p + ('index.html' if p.endswith('/') else '')): E('broken internal link ' + h)
    if not s.select('#book .calendly-inline-widget'): E('no inline Calendly')
    if s.find(string=re.compile(r'\bstanding hour\b', re.I)) is None: pass
for t, v in titles.items():
    if len(v) > 1: errs.append('duplicate title: %s' % v)
for t, v in descs.items():
    if len(v) > 1: errs.append('duplicate description: %s' % v)
idx = open('index.html').read()
m = re.search(r'const POSTS = (\[.*?\]);\n/\*POSTS:END', idx, re.S)
n = len(json.loads(m.group(1))) if m else 0
if n != len(files): errs.append(f'index.html GTM School cards {n} != pages {len(files)}')
print(f'{len(files)} articles, {n} GTM School cards, {len(errs)} errors, {len(warns)} warnings')
for e in errs: print('ERROR', e)
for w in warns: print('warn ', w)
sys.exit(1 if errs else 0)
