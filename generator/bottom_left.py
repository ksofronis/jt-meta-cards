"""Approved line for the bottom-left spot of the card (owner 27/12/2026): icon, one large line, one small line under it.
bottom_left.json = {id: {title, icon, l1, l2}}. l2 is a text, "" (one line only) or 1-5 (mattress firmness bar).
A line applies only while the live title equals the stored title; otherwise the card shows the plain size, as before.
Rollback: replace bottom_left.json with {}; cards and videos rebuild to the previous design."""
import json, os, hashlib
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
_P = os.path.join(os.path.dirname(HERE), 'bottom_left.json')
LINES = json.load(open(_P, encoding='utf-8')) if os.path.exists(_P) else {}
RULER = None  # make_v7 sets its own ruler icon here
def line_of(iid, title):
    s = LINES.get(iid); return s if s and s['title'] == title else None
def salt(iid):
    s = LINES.get(iid); return '|BL' + hashlib.sha1(json.dumps([s['icon'], s['l1'], s['l2']], ensure_ascii=False).encode()).hexdigest()[:6] if s else ''
def icon(kind,size=76,col='#5c4a2a'):
    k=8;u=size*k/64;im=Image.new('RGBA',(size*k,size*k),(0,0,0,0));d=ImageDraw.Draw(im);w=int(4*u)
    def L(*p,c=col,wd=w):
        q=[(p[i]*u,p[i+1]*u) for i in range(0,len(p),2)];d.line(q,fill=c,width=wd,joint='curve')
        for a,b in q:d.ellipse((a-wd/2,b-wd/2,a+wd/2,b+wd/2),fill=c)
    def RR(a,b,c_,e,r=4,fill=None):d.rounded_rectangle((a*u,b*u,c_*u,e*u),radius=r*u,outline=col,width=w,fill=fill)
    def AR(x,y0,y1):L(x,y0,x,y1);L(x-5,y0+6,x,y0,x+5,y0+6);L(x-5,y1-6,x,y1,x+5,y1-6)
    def AH(x0,x1,y):L(x0,y,x1,y);L(x0+6,y-5,x0,y,x0+6,y+5);L(x1-6,y-5,x1,y,x1-6,y+5)
    if kind=='seat':L(26,6,26,34);L(26,34,54,34);L(28,34,26,58);L(52,34,54,58);AR(10,34,58)
    elif kind=='chair':L(18,6,18,34);L(18,34,46,34);L(20,34,18,58);L(44,34,46,58)
    elif kind=='stool':L(28,24,54,24);L(33,24,28,58);L(49,24,54,58);L(31,44,51,44);AR(10,24,58)
    elif kind=='updown':L(24,8,24,30);L(24,30,50,30);L(37,30,37,48);L(26,56,37,48,48,56);AR(9,18,50)
    elif kind=='lamp':L(28,8,46,8,54,28,20,28,28,8);L(37,28,37,56);L(26,56,48,56);AR(8,8,56)
    elif kind=='mattress':RR(4,22,60,46,7);L(4,34,60,34,wd=int(3*u))
    elif kind=='bed':L(6,14,6,54);L(58,36,58,54);L(6,46,58,46);L(6,34,52,34);L(52,34,58,38);RR(13,22,28,34,4)
    elif kind=='box':L(6,24,58,16);RR(8,28,56,54,3);L(26,38,38,38)
    elif kind=='set':
        RR(5,20,37,50,3);L(5,38,37,38);RR(43,30,59,50,2);L(48,40,54,40)
    elif kind=='dia':d.ellipse((6*u,6*u,58*u,58*u),outline=col,width=w);AH(13,51,32)
    elif kind=='ext':RR(6,16,58,28,3);L(14,28,14,44);L(50,28,50,44);AH(6,58,56)
    elif kind=='turn':
        L(22,8,22,28);L(22,28,46,28);L(34,28,34,40);d.arc((8*u,34*u,60*u,58*u),-20,200,fill=col,width=w);L(6,40,10,49,18,44)
    elif kind=='wood':[d.ellipse(((32-q)*u,(32-q)*u,(32+q)*u,(32+q)*u),outline=col,width=w) for q in (26,16,6)]
    elif kind=='drop':  # three real wood samples (v7/wood_samples.png, cut from the Venus nightstand card)
        smp=Image.open(os.path.join(HERE,'v7','wood_samples.png')).convert('RGB')
        for n_,cx in enumerate((16,32,48)):
            t=smp.crop((n_*288,0,n_*288+288,288)).resize((int(28*u),)*2);k2=Image.new('L',t.size,0);ImageDraw.Draw(k2).ellipse((0,0,t.width-1,t.height-1),fill=255)
            d.ellipse(((cx-16)*u,16*u,(cx+16)*u,48*u),fill='white');im.paste(t,(int((cx-14)*u),int(18*u)),k2)
    elif kind=='corner':L(6,18,58,18);L(6,18,6,46);L(6,46,26,46);L(26,46,26,34);L(26,34,58,34);L(58,34,58,18)
    elif kind=='both':d.ellipse((4*u,14*u,42*u,30*u),outline=col,width=w);L(23,30,23,52);d.ellipse((36*u,32*u,60*u,42*u),outline=col,width=w);L(48,42,48,54)
    elif kind=='water':L(32,6,50,34);L(32,6,14,34);d.arc((12*u,20*u,52*u,60*u),-20,200,fill=col,width=w)
    elif kind=='ruler':return RULER(size-14,col)
    return im.resize((size,size),Image.LANCZOS)

def draw(c, s, x, top, h, right, font, ink, ink2, k=1.0, dy=0):
    """Row of height h at (x, top); text runs from x+88k to right. k scales the approved 1080 card sizes."""
    d = ImageDraw.Draw(c); r = lambda v: round(v * k); mid = top + h / 2 + dy; tx = x + r(84)
    im = icon(s['icon'], r(76)); c.paste(im, (round(x - 4 * k), int(mid - im.height / 2)), im)
    def fit(t, w, z, lo):
        z, lo = r(z), r(lo)
        while d.textlength(t, font=font(w, z)) > right - tx and z > lo: z -= 1
        if d.textlength(t, font=font(w, z)) > right - tx: raise ValueError(f'bottom-left line does not fit: {t!r}')
        return font(w, z)
    two = s['l2'] != ''
    d.text((tx, mid - r(24) if two else mid), s['l1'], font=fit(s['l1'], 600, 48, 32), fill=ink, anchor='lm')
    if isinstance(s['l2'], int):
        for j in range(5): d.rounded_rectangle((tx + r(j * 62), mid + r(22), tx + r(j * 62 + 54), mid + r(42)), radius=r(10), fill=ink if j == s['l2'] - 1 else (222, 210, 192))
    elif two: d.text((tx, mid + r(30)), s['l2'], font=fit(s['l2'], 500, 38, 30), fill=ink2, anchor='lm')
