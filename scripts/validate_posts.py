#!/usr/bin/env python3
"""Quick SEO/AEO checks on built GTM School articles. Exit 1 on any error."""
import glob, json, os, re, sys
from bs4 import BeautifulSoup
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CFG = json.load(open('site.config.json')); BASE = CFG['base_url'].rstrip('/')
import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from answer_check import check
except ImportError:
    def check(t):
        w = t.split(); e = []
        if not 40 <= len(w) <= 60: e.append('words %d' % len(w))
        return e
BAN_R = [r'Standing Hour', r'Scorecard', r'\$4,500', r'\$4,000', r'\$37,500', r'\$7,500', r'90-Day Fix', r'\bAdvisory\b', r'Monthly operation', r'money back', r'\brefund', r'GTM Autopsy']
BAN_B = [r'\baudit\b', r'15-minute']
SITEMAP = dict(re.findall(r'<loc>[^<]*/gtm-school/([^/<]+)/</loc><lastmod>([^<]+)</lastmod>', open('sitemap.xml').read()))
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
    bofu = 'BoFu, Baby' in (s.select_one('.p-meta').get_text() if s.select_one('.p-meta') else '')
    need_t = ('Organization', 'WebSite', 'WebPage', 'Blog', 'BlogPosting', 'BreadcrumbList', 'FAQPage') + (() if bofu else ('Person',))
    for need in need_t:
        if need not in types: E('schema missing ' + need)
    # --- AEO spec section 8 ---
    lds = s.find_all('script', type='application/ld+json')
    if len(lds) != 1: E('expected one JSON-LD block, got %d' % len(lds))
    raw = lds[0].string if lds else '{}'
    if 'TODO_' in raw: E('TODO_ placeholder in JSON-LD')
    g = json.loads(raw).get('@graph', [])
    ids = {n.get('@id') for n in g}
    def refs(o):
        if isinstance(o, dict):
            if set(o) == {'@id'}: yield o['@id']
            for v in o.values(): yield from refs(v)
        elif isinstance(o, list):
            for v in o: yield from refs(v)
    for r_ in refs(g):
        if r_ not in ids: E('@id does not resolve: ' + r_)
    ans = s.select('[data-aeo=answer]')
    if len(ans) != 1: E('answer block count %d' % len(ans))
    else:
        for m_ in check(ans[0].get_text(' ', strip=True)): E('answer: ' + m_)
    tk = s.select('[data-aeo=takeaways] li')
    if not 3 <= len(tk) <= 5: E('takeaways %d' % len(tk))
    for li in tk:
        if len(li.get_text().split()) > 25: E('takeaway > 25 words')
    if len(d) > 155: E(f'description {len(d)} > 155')
    art = next((n for n in g if n.get('@type') == 'BlogPosting'), {})
    if art.get('headline') != s.h1.get_text(): E('headline != H1')
    tms = [t_['datetime'] for t_ in s.select('.p-meta time')]
    if not tms or tms[0] != art.get('datePublished') or tms[-1] != art.get('dateModified'): E('visible dates != JSON-LD')
    if SITEMAP.get(slug) != art.get('dateModified'): E('sitemap lastmod %s != dateModified %s' % (SITEMAP.get(slug), art.get('dateModified')))
    for n in g:
        if n.get('@type') == 'FAQPage':
            vis_a = {p_.get_text() for p_ in s.select('.p-q p')}
            for q in n['mainEntity']:
                a_ = q['acceptedAnswer']['text']
                if a_ not in vis_a: E('FAQ answer text differs from visible: ' + q['name'][:40])
                if re.match(r'(Yes|No|It)\b', a_): E('FAQ bare opener: ' + q['name'][:40])
    txt = s.get_text(' ')
    for b_ in (BAN_B if bofu else BAN_R):
        if re.search(b_, txt): E('banned string: ' + b_)
    if bofu:
        html_no_cal = re.sub(r'data-url="[^"]*"', '', str(s))
        if re.search(r'Colin|Dowling', html_no_cal): E('Colin/Dowling on a BoFu page')
        if re.search(r'Colin|Dowling', str(s)): W('Calendly embed URL contains the name (30minutechat/...-w-colin)')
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

# crawlable GTM School index
idxp='gtm-school/index.html'
if not os.path.exists(idxp):
    errs.append('gtm-school/index.html missing')
else:
    s=BeautifulSoup(open(idxp).read(),'lxml')
    def E(m): errs.append('gtm-school index: '+m)
    c=(s.find('link',rel='canonical') or {}).get('href')
    if c!=BASE+'/gtm-school/': E('canonical '+str(c))
    r=(s.find('meta',attrs={'name':'robots'}) or {}).get('content','')
    if CFG['noindex'] and 'noindex' not in r: E('noindex missing on preview')
    if len(s.find_all('h1'))!=1: E('h1 count %d'%len(s.find_all('h1')))
    cards=s.select('.school a.sc-a')
    if len(cards)!=len(files): E('cards %d != articles %d'%(len(cards),len(files)))
    for a in cards:
        img=a.find('img')
        if not img or not img.get('src') or not img.get('alt'): E('card missing image/alt')
        href=a.get('href','')
        if href.startswith('/gtm-school/'):
            path='.'+href+('index.html' if href.endswith('/') else '')
            if not os.path.exists(path): E('broken card link '+href)
    types=set(); graph=[]
    lds=s.find_all('script',type='application/ld+json')
    if len(lds)!=1: E('expected one JSON-LD block, got %d'%len(lds))
    else:
        g=json.loads(lds[0].string)
        graph=g.get('@graph',[g])
        types={n.get('@type') for n in graph}
    for need in ('ItemList','BreadcrumbList','CollectionPage','Organization','WebSite','Blog'):
        if need not in types: E('schema missing '+need)
    il=next((n for n in graph if n.get('@type')=='ItemList'),{})
    if il.get('numberOfItems')!=len(files) or len(il.get('itemListElement') or [])!=len(files):
        E('ItemList count %s'%il.get('numberOfItems'))
    sm=open('sitemap.xml').read()
    if BASE+'/gtm-school/</loc>' not in sm: E('sitemap missing /gtm-school/')
    home=open('index.html').read()
    if 'href="/gtm-school/"' not in home: E('homepage menu does not link to /gtm-school/')

print(f'{len(files)} articles, {n} GTM School cards, {len(errs)} errors, {len(warns)} warnings')
for e in errs: print('ERROR', e)
for w in warns: print('warn ', w)
sys.exit(1 if errs else 0)
