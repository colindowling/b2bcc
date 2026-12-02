import glob,yaml,re,json,sys
PRON=('This','It','Here','That','These','Those','They','We','I','You','So','But','And')
def strip_md(t): return re.sub(r'\*\*|__|`','',re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',t)).strip()
def check(t):
    w=t.split(); errs=[]
    if not 40<=len(w)<=60: errs.append('words %d'%len(w))
    if w and w[0].rstrip(',') in PRON: errs.append('pronoun opener')
    if re.search(r"\b(I|I'm|I've|we|We|we're|our|Our|my|My|me)\b",t): errs.append('first person')
    if not (re.search(r'\d',t) or re.search(r'(?<!^)(?<![.!?] )\b[A-Z][a-zA-Z]+',t)): errs.append('no number/entity')
    if re.search(r'below|this post|this article|as we',t,re.I): errs.append('not standalone')
    if re.search(r'Teardown|Autopsy|Calendly|book',t): errs.append('offer mention')
    return errs
if __name__=='__main__':
    for f in sorted(glob.glob('content/posts/*/*.md')):
        raw=open(f).read(); _,fm,body=raw.split('---',2); m=yaml.safe_load(fm)
        b=body if m.get('format')!='html' else re.sub(r'<[^>]+>','\n\n',body)
        paras=[p.strip() for p in re.split(r'\n\s*\n',b.strip()) if p.strip()]
        first=strip_md(paras[0]) if paras else ''
        e=check(first)
        print(('OK ' if not e else 'XX ')+m['slug'],'|',e,'|',first[:400])
