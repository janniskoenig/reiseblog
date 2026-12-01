"""Vorschaubild für die Startseiten-Karte: Foto (3:2) mit Verlauf und überlagertem Track der 8 Etappen.
Aufruf: python3 scripts/alpencross-vorschaubild.py img-4432 public/bilder/mtb-alpencross/vorschau-karte.jpg rechts"""
import json, math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path
R=str(Path(__file__).resolve().parent.parent)+'/'
foto=sys.argv[1]; out=sys.argv[2]; seite=sys.argv[3] if len(sys.argv)>3 else 'links'
W,H=1200,800; S=2
im=Image.open(R+f'public/bilder/mtb-alpencross/{foto}.jpg').convert('RGB')
w,h=im.size; ch=int(w*2/3); top=int((h-ch)*0.35)
im=im.crop((0,top,w,top+ch)).resize((W*S,H*S),Image.LANCZOS)
# Verlauf zur Track-Seite hin
g=Image.new('L',(W*S,H*S),0); gd=ImageDraw.Draw(g)
for x in range(W*S):
    t=x/(W*S) if seite=='rechts' else 1-x/(W*S)
    a=int(175*max(0,(t-0.4)/0.6)**1.3)
    gd.line([(x,0),(x,H*S)],fill=a)
im=Image.composite(Image.new('RGB',im.size,(10,18,24)),im,g)
tr=json.load(open(R+'scripts/daten/alpencross-track.json'))[:8]
pts=[p for d in tr for p in d]
la=[p[0] for p in pts]; lo=[p[1] for p in pts]
k=math.cos(math.radians(sum(la)/len(la)))
ex=(max(lo)-min(lo))*k; ey=max(la)-min(la)
boxh=H*S*0.74; sc=boxh/ey; bw=ex*sc
x0=(W*S*0.07) if seite=='links' else (W*S*0.93-bw); y0=H*S*0.13
P=lambda p:(x0+(p[1]-min(lo))*k*sc, y0+(max(la)-p[0])*sc)
d=ImageDraw.Draw(im)
line=[P(p) for p in pts]
sh=Image.new('L',im.size,0); ImageDraw.Draw(sh).line(line,fill=170,width=14*S//2,joint='curve'); sh=sh.filter(ImageFilter.GaussianBlur(6*S))
im=Image.composite(Image.new('RGB',im.size,(0,0,0)),im,sh); d=ImageDraw.Draw(im)
d.line(line,fill=(255,255,255),width=7*S,joint='curve')
d.line(line,fill=(217,72,15),width=4*S,joint='curve')
for dd in tr[:-1]:
    x,y=P(dd[-1]); r=5*S
    d.ellipse([x-r,y-r,x+r,y+r],fill=(255,255,255),outline=(217,72,15),width=2*S)
F=lambda s,n:ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{s}.otf',n*S)
for p,txt,anc in [(tr[0][0],'Füssen','ls'),(tr[-1][-1],'Gardasee','lt')]:
    x,y=P(p); r=8*S
    d.ellipse([x-r,y-r,x+r,y+r],fill=(217,72,15),outline=(255,255,255),width=3*S)
    dx=14*S if seite=='links' else -14*S
    if seite=='rechts': anc='rs' if anc=='ls' else 'rt'
    yy=y-10*S if anc[1]=='s' else y+10*S
    d.text((x+dx,yy),txt,font=F('SemiBold',26),fill=(255,255,255),anchor=anc,stroke_width=3*S//2,stroke_fill=(0,0,0,))
# Kennzahl unten
xg,yg=P(tr[-1][-1])
d.text((xg+(14*S if seite=='links' else -14*S),yg+46*S),'8 Etappen · 437 km · 11.300 Hm',font=F('Medium',19),fill=(235,235,235),anchor='lt' if seite=='links' else 'rt',stroke_width=3*S//2,stroke_fill=(0,0,0))
im.resize((W,H),Image.LANCZOS).save(out,quality=86,optimize=True,progressive=True)
