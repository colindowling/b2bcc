"""Featured images for GTM School articles: abstract, on-brand graphics (no people, no logos, no claims).
1600x1000 webp (cards + article hero, <200 KB) and 1200x630 jpg (og:image)."""
import os, re, random, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter
INK=(22,22,26); BONE=(243,241,234); BLUE=(45,91,255)
TC={'Brand':(255,200,0),'Demand':(255,79,154),'Expand':(46,211,160)}
FB=['/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf','DejaVuSans-Bold.ttf']
FR=['/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf','DejaVuSans.ttf']
FI=['/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf','DejaVuSans-BoldOblique.ttf']
def font(c,size):
    for f in c:
        try: return ImageFont.truetype(f,size)
        except OSError: pass
    return ImageFont.load_default()
MOTIFS=[('funnel',r'funnel|bofu|pipeline|bottom'),('lens',r'chatgpt|cited|search|seo|aeo|ai-|-ai|website|describe'),
 ('bubbles',r'outbound|cold|message|discovery|reply|conversation|story|pitch|audience'),('nodes',r'network|referral|committee|stakeholder|decision|influencer|distribution|channel'),
 ('target',r'icp|niche|position|problem|persona|outcome|category|me-too|brand'),('bars',r'cost|rate|forecast|cycle|test|measure|audit|signal|commission|proof|study'),
 ('steps',r'hire|founder|cro|sales|deal|retention|value|build')]
def motif_for(slug):
    for n,rx in MOTIFS:
        if re.search(rx,slug): return n
    return 'grid'
def draw_motif(d,kind,box,c,rnd):
    x0,y0,x1,y1=box; w=x1-x0; h=y1-y0; cx=(x0+x1)//2; cy=(y0+y1)//2
    dim=tuple(int(v*.35+11*.65) for v in c)
    if kind=='funnel':
        for i in range(6):
            t=i/6; tw=w*(1-t*.8); y=y0+h*t*.95
            d.rounded_rectangle([cx-tw/2,y,cx+tw/2,y+h*.12],radius=10,fill=c if i==5 else dim)
    elif kind=='bars':
        n=7; bw=w/(n*1.6)
        for i in range(n):
            bh=h*(.25+.7*((i+1)/n)*(0.75+rnd.random()*.25)); x=x0+i*bw*1.6
            d.rectangle([x,y1-bh,x+bw,y1],fill=c if i==n-1 else dim)
    elif kind=='nodes':
        pts=[(x0+rnd.random()*w,y0+rnd.random()*h) for _ in range(9)]
        for i,p in enumerate(pts):
            for q in pts[i+1:i+3]: d.line([p,q],fill=dim,width=5)
        for i,(px,py) in enumerate(pts):
            r=34 if i==0 else 18; d.ellipse([px-r,py-r,px+r,py+r],fill=c if i==0 else dim)
    elif kind=='target':
        for i,r in enumerate([1,.75,.5,.25]):
            R=min(w,h)/2*r; d.ellipse([cx-R,cy-R,cx+R,cy+R],outline=c if i==3 else dim,width=14 if i<3 else 0,fill=c if i==3 else None)
    elif kind=='lens':
        R=min(w,h)*.33; d.ellipse([cx-R-40,cy-R-40,cx+R-40,cy+R-40],outline=c,width=22)
        d.line([cx+R*.55,cy+R*.55,cx+R*1.15,cy+R*1.15],fill=c,width=34)
        for i in range(3): d.rounded_rectangle([cx-R*.75,cy-R*.6+i*R*.42,cx+R*(.35-i*.15),cy-R*.6+i*R*.42+R*.2],radius=8,fill=dim)
    elif kind=='bubbles':
        for i in range(3):
            bx=x0+(w*.08 if i%2==0 else w*.32); by=y0+i*h*.33; bw=w*.6
            d.rounded_rectangle([bx,by,bx+bw,by+h*.24],radius=28,fill=c if i==2 else dim)
    elif kind=='steps':
        n=5
        for i in range(n):
            sx=x0+i*w/n; sh=h*(i+1)/n
            d.rectangle([sx,y1-sh,sx+w/n-12,y1],fill=c if i==n-1 else dim)
    else:
        for i in range(4):
            for j in range(3):
                d.rounded_rectangle([x0+i*w/4,y0+j*h/3,x0+(i+1)*w/4-16,y0+(j+1)*h/3-16],radius=10,fill=c if (i,j)==(3,2) else dim)
def wrap(d,text,f,maxw):
    words=text.split(); lines=[]; cur=''
    for wd in words:
        t=(cur+' '+wd).strip()
        if d.textlength(t,font=f)<=maxw: cur=t
        else: lines.append(cur); cur=wd
    if cur: lines.append(cur)
    return lines
def render(W,H,title,topic,slug):
    c=TC[topic]; rnd=random.Random(int(hashlib.md5(slug.encode()).hexdigest(),16))
    im=Image.new('RGB',(W,H),INK); d=ImageDraw.Draw(im)
    s=W/1600
    mb=(int(W*.60),int(H*.18),int(W*.93),int(H*.80)); draw_motif(d,motif_for(slug),mb,c,rnd)
    lab=font(FB,int(26*s)); d.text((int(80*s),int(90*s)),'GTM SCHOOL  /  '+topic.upper(),font=lab,fill=c)
    size=int(84*s); maxw=int(W*.52)
    while True:
        tf=font(FB,size); lines=wrap(d,title,tf,maxw)
        if len(lines)<=4 or size<40*s: break
        size-=6
    y=int(160*s)
    for ln in lines[:5]:
        d.text((int(80*s),y),ln,font=tf,fill=(255,255,255)); y+=int(size*1.08)
    wm=font(FI,int(34*s)); d.text((int(80*s),H-int(90*s)),'B2B Cheat Code',font=wm,fill=(255,255,255))
    d.rectangle([int(80*s),H-int(40*s),int(80*s)+int(120*s),H-int(34*s)],fill=BLUE)
    return im
def save_webp(im,path,limit=200_000):
    q=86
    while True:
        im.save(path,'WEBP',quality=q,method=6)
        if os.path.getsize(path)<limit or q<40: return
        q-=8
def make_all(posts,topic_fn):
    os.makedirs('img/posts/og',exist_ok=True)
    for p in posts:
        t=topic_fn(p); title=p['title'].strip()
        save_webp(render(1600,1000,title,t,p['slug']),'img/posts/%s.webp'%p['slug'])
        render(1200,630,title,t,p['slug']).save('img/posts/og/%s.jpg'%p['slug'],'JPEG',quality=84,optimize=True,progressive=True)
    # site default og
    render(1200,630,'Every B2B business can grow. We help make that happen.','Demand','default').save('img/og-default.jpg','JPEG',quality=84,optimize=True)
    print('images:',len(posts))
