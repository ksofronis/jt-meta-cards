"""v7 card renderer (live for the product groups listed in v7_groups.txt; driven by v7_cards.py): mobile-first Meta catalog card in the website card language.
Photo (uncropped, rounded) with up to 2 badges; name; dimensions as text; options as the site shows them
(real fabric/wood swatches: photo colour first, then a calm light-to-dark spread with at most 1 strong colour, "+N" circle when more exist; size chips for mattresses); phone always.
Every text is >= 34px on the 1080 canvas, so it stays readable at ~360px (Stories grid tile, phone feed).
Library only: v7_cards.py builds items from the live feed and calls card(item, out_path)."""
import unicodedata, ast, io, os, re, sys, json, math, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont, ImageChops
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bottom_left

HERE = os.path.dirname(os.path.abspath(__file__))  # generator/
ASSETS = os.path.join(HERE, 'v7')  # Inter fonts, the site's swatch sprites and library (snapshot of jtpk.js, 2026-10-19)
LIB = json.load(open(os.path.join(ASSETS, 'swatch_lib.json'), encoding='utf-8'))  # the site's swatch library (jtpk.js)
FONT = lambda w, s: ImageFont.truetype(os.path.join(ASSETS, 'fonts', f'Inter-{w}.ttf'), s)
S, M, X = 1080, 44, 4
INK, INK2, MUT, LINE, CREAM = '#352600', '#5c4a2a', '#8f8064', '#e4dacb', '#F7F3EC'  # site tokens
PHONE = '210 247 6585'
NS = {'g': 'http://base.google.com/ns/1.0'}

# badge rules: the live renderer's list, unchanged (only claims stated in the product's own text)
_src = open(os.path.join(HERE, 'make_cards.py'), encoding='utf-8').read()
BADGES = ast.literal_eval(re.search(r'BADGES = (\[.*?\n\])', _src, re.S).group(1))
DIM = re.compile(r'\d{2,3}(?:[,.]\d)?(?:\s*[xχΧ×*]\s*\d{2,3}(?:[,.]\d)?)+')
PLAIN = [(r'^μεταλλικό γκρι ανθρακί$', '#3d3f42'), (r'^γκρι σκούρο$', '#4a4a4a'), (r'^γκρι$', '#8c8c8a'), (r'^μπεζ$', '#d9c8aa'),
         (r'^κεραμικό λευκό$', '#efece6'), (r'^λευκό$', '#f5f3ef'), (r'^εκρού$', '#ece4d2'), (r'^καφέ σκούρο$', '#4a3424'),
         (r'^καφέ$', '#6b4a2f'), (r'^μόκα$', '#7b5a45'), (r'^μαύρο$', '#1d1d1d'), (r'^ανθρακί$', '#3b3b3b')]
# leading model codes ("1025-1 Τραπέζι", "309 Τραπέζι", "M30 Καθρέπτης"): dropped from the card name; quantities ("2 Καρέκλες", "10 Καρέκλες") stay
CODE = re.compile(r'^(?:[A-Za-z]{1,3}\d{2,}[A-Za-z]?(?:-\d+)*|\d{3,}(?:-\d+)*|\d+-\d+)\s+(?=[Α-Ωα-ωΆ-Ώά-ώ])')  # pure numbers under 100 are quantities: kept
# v11 deeper card (owner 22/10) for the main card and both videos. Switch: v11.txt ('on'); rollback: empty file
D11 = (lambda f: os.path.exists(f) and open(f).read().strip() == 'on')(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'v11.txt'))
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 22/10 owner: random half of the products stays on the v10 design (split test, stratified by impressions); ids in v11_holdout.txt
D11_HOLD = set(open(os.path.join(_ROOT, 'v11_holdout.txt')).read().split()) if os.path.exists(os.path.join(_ROOT, 'v11_holdout.txt')) else set()
d11_on = lambda iid: D11 and iid not in D11_HOLD
# v12 proposal 1 test (owner 26/10): room/showroom photo replaces the white cutout as the main photo of card + both videos
# for the test half. p1_room.json = {id: room photo url, QC'd by eye}; control half = ids in p1_holdout.txt. Rollback: empty p1_room.json ({})
P1_ROOM = json.load(open(os.path.join(_ROOT, 'p1_room.json'))) if os.path.exists(os.path.join(_ROOT, 'p1_room.json')) else {}
P1_HOLD = {l.strip() for l in open(os.path.join(_ROOT, 'p1_holdout.txt')) if l.strip() and not l.startswith('#')} if os.path.exists(os.path.join(_ROOT, 'p1_holdout.txt')) else set()
p1_on = lambda iid: iid in P1_ROOM and iid not in P1_HOLD
# Direction A "calm facts on v10" test (owner 21/12/2026): decor cards (lamps, mirrors, canvases, salon cushions) get one fact chip,
# a size line and a colour row, each only where the product's own page states it. a_facts.json = {id: {chip, dims, colours:[[name, hex]], src:{...}}};
# control half = ids in a_holdout.txt (random, stratified by impressions). Rollback: empty a_facts.json ({})
A_FACTS = json.load(open(os.path.join(_ROOT, 'a_facts.json'))) if os.path.exists(os.path.join(_ROOT, 'a_facts.json')) else {}
A_HOLD = {l.strip() for l in open(os.path.join(_ROOT, 'a_holdout.txt')) if l.strip() and not l.startswith('#')} if os.path.exists(os.path.join(_ROOT, 'a_holdout.txt')) else set()
a_on = lambda iid: iid in A_FACTS and iid not in A_HOLD
# TBI number-led instalments test (owner 21/12/2026, picked mocks A20 + B21): the treated half shows a "TBI" chip + big number:
# up to EUR 1,000 "6 άτοκες δόσεις" (site plan, jttbi snippet), EUR 1,000-10,000 "12 άτοκες | έως 60 δόσεις" (60 smaller, grey).
# Owner 28/12/2026: every product up to EUR 1,000 shows "TBI 6 άτοκες δόσεις", whatever list it is in (finance_line), so the lists now decide
# only EUR 1,000-10,000: control half keeps TBI Έως 60. tbi_ids.txt = treated ids, tbi_holdout.txt = control ids (record only). Rollback of that half: empty tbi_ids.txt
_ids = lambda f: {l.strip() for l in open(os.path.join(_ROOT, f)) if l.strip() and not l.startswith('#')} if os.path.exists(os.path.join(_ROOT, f)) else set()
T_IDS = _ids('tbi_ids.txt')
_t_clash = T_IDS & (set(A_FACTS) | set(P1_ROOM) | P1_HOLD)
if _t_clash: print('TBI test: ids also in direction A / v12 tests keep the old pill:', sorted(_t_clash)[:20])  # one test per product
tbi_on = lambda iid: iid in T_IDS and iid not in _t_clash
x_salt = lambda iid, bl=True: ('|V14' if d11_on(iid) else '|V13') + ('|P1' if p1_on(iid) else '') + ('|A1' if a_on(iid) else '') + (bottom_left.salt(iid) if bl else '')  # per-product video design salt
X_SALT_PREV = '|V13'  # supp_build keeps publishing the previous videos until each product's new ones are uploaded
X_SALT = '|V14' if D11 else '|V13'  # V14: v11 deeper-card video design; V13: video carries the warranty chip like the main card; V12: video gallery shots only from site photos cleared as product photos; V11: complete from frame 0 (21/10)  # v10 video (hook + gallery shots + swatch-row cycle, 2026-10-21): part of the extras key, so every extra rebuilds once
name_salt = lambda title: '|nc' if CODE.match(title or '') else ''  # in the card hash, so affected cards get a new file name
SIZE_PREF = ['90x200', '140x200', '160x200', '150x200', '170x200', '180x200', '100x200', '120x200']

# ---------- data ----------
def norm(s):  # same key normalisation as the site (jtpk.js norm)
    s = s.strip().lower()
    if not s.startswith('rustic/'): s = s.split('/')[0]
    s = re.sub(r'[^a-z0-9α-ωάέήίόύώ]', '', s.replace('bata', 'beta').replace('d.k', 'dk'))
    return re.sub(r'\d+', lambda m: str(int(m.group())), s)

def swatch(term):
    it = LIB['items'].get(norm(term))
    if it: c = LIB['colls'][it['coll']]; return {'hex': it['hex'], 'sprite': c['sp'], 'n': c['n'], 'i': it['i']}
    t = term.split('/')[0].strip().lower()
    for rx, h in PLAIN:
        if re.match(rx, t): return {'hex': h}
    return None

_store = {}
def store(gid):  # WooCommerce Store API (public): variation attributes; cached per run
    if gid not in _store:
        u = f'https://jthomedesign.gr/wp-json/wc/store/v1/products/{int(gid)}'
        try: _store[gid] = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))
        except urllib.error.HTTPError as e:  # deleted from the shop but still in its feed: draw the card without colours, never block it
            if e.code != 404 or b'product_invalid_id' not in e.read(): raise
            _store[gid] = {'attributes': []}
    return _store[gid]

def build(it):
    """Card spec from one <item> element of the live feed."""
    g = lambda k: it.findtext(f'g:{k}', namespaces=NS) or ''
    title, ptype = g('title'), g('product_type')
    dims = [re.sub(r'\s*[xχΧ×*]\s*', ' × ', d) for d in DIM.findall(title)]
    name = re.sub(r'(?:[\s,]+|\s[x×])+$', '', re.sub(r'\s{2,}', ' ', DIM.sub('', title))).strip(' ,-/')
    name = CODE.sub('', name)
    attrs = {a['taxonomy'] or a['name']: [t['name'] for t in a['terms']] for a in store(g('item_group_id') or g('id')).get('attributes', [])}
    mattress = 'Στρώματα' in ptype
    # primary option row: fabric/colour (pa_xroma, pa_chroma) first, then wood colour; sizes for mattresses
    sw, sw_label, sw_terms = [], '', []
    for tax, lbl in (('pa_xroma', 'χρώματα υφάσματος'), ('pa_chroma', 'χρώματα'), ('pa_xroma-xilou', 'χρώματα ξύλου')):
        terms = [t for t in attrs.get(tax, []) if not re.match(r'ως\s*φωτογραφ', t, re.I)]
        pairs = [(t, s) for t in terms for s in [swatch(t)] if s]; found = [s for _, s in pairs]
        if len(terms) > 1 and len(found) >= len(terms) / 2:
            sw_terms = [t for t, _ in pairs]  # fabric names, aligned with sw (video colour cycle)
            sw, sw_label = found, f"{len(terms)} {lbl if any(s.get('sprite') for s in found) else 'χρώματα'}"; break  # plain named colours: no material claim
    sizes = [s.replace('×', 'x') for s in attrs.get('pa_diastasis-stroma', []) + attrs.get('pa_diastasi', []) if re.fullmatch(r'\d{2,3}[x×]\d{3}', s)]
    # secondary line (footer, left)
    sec = ''
    if len(attrs.get('pa_gwnia', [])) == 2: sec = 'Αριστερή ή δεξιά γωνία'
    elif sizes and not mattress and len(sizes) > 1: sec = f'Σε {len(sizes)} διαστάσεις'
    elif len(attrs.get('Μηχανισμός', [])) > 1: sec = f"{len(attrs['Μηχανισμός'])} τύποι μηχανισμού"
    # badges: ΝΕΟ (site category) + feed-text rules + waterproof when every fabric is waterproof
    text = ' '.join(f'{title} | {g("description")} | {ptype}'.lower().split())
    b = [bd for rx, bd in BADGES if re.search(rx, text)]
    fab = attrs.get('pa_xroma', [])
    if fab and all('/αδιάβροχο' in t.lower() for t in fab): b.insert(0, 'Αδιάβροχο ύφασμα')
    if 'Νέα Προϊόντα' in ptype: b.insert(0, 'ΝΕΟ')
    if 'Καναπέδες' in ptype: b = [x for x in b if x != 'Στα μέτρα σας']
    dim_s = (dims[0] + ' cm') if dims and not mattress else ''
    af = A_FACTS[g('id')] if a_on(g('id')) else None
    if af:  # direction A: fills only what the card lacks; existing chips keep their order and the 2-chip / warranty-slot limits
        if af.get('chip') and af['chip'] not in b: b.append(af['chip'])
        if not dim_s and af.get('dims'): dim_s = af['dims']
        if not sw and len(af.get('colours') or []) > 1:
            sw_terms = [n for n, _ in af['colours']]; sw = [{'hex': h} for _, h in af['colours']]; sw_label = f'{len(sw)} χρώματα'
    return {'d11': d11_on(g('id')), 'id': g('id'), 'name': name, 'dims': dim_s, 'bl': bottom_left.line_of(g('id'), g('title')), 'image': P1_ROOM[g('id')] if p1_on(g('id')) else g('image_link'), 'p1': p1_on(g('id')), 'a1': bool(af),
            'badges': list(dict.fromkeys(b))[:2], 'swatches': sw, 'swatch_label': sw_label,
            'sizes': sizes if mattress else [], 'secondary': sec, 'finance': finance_line(g('sale_price') or g('price'), g('id')),
            'warranty': has_warranty(ptype), 'swatch_terms': sw_terms, 'gallery': [e.text.strip() for e in it.findall('g:additional_image_link', namespaces=NS) if e.text and site_photo_ok(e.text.strip())]}

WARRANTY = '10ετής εγγύηση'  # owner-approved 21/10: sofas and beds only (the "10 χρόνια γραπτή εγγύηση" claim in every JT ad)
def has_warranty(ptype): return 'Καναπέδες' in ptype or 'Κρεβατοκάμαρα > Κρεβάτι' in ptype

def shield(size, color):
    b = size * 4; im = Image.new('RGBA', (b, b), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = int(b * .09)
    pts = [(b*.5, b*.06), (b*.88, b*.2), (b*.84, b*.56), (b*.5, b*.94), (b*.16, b*.56), (b*.12, b*.2)]
    d.line(pts + [pts[0]], fill=color, width=w, joint='curve')
    d.line([(b*.32, b*.5), (b*.45, b*.63), (b*.7, b*.36)], fill=color, width=w, joint='curve')
    return im.resize((size, size), Image.LANCZOS)

_SITE_QC = None
def site_photo_ok(u):
    """Site gallery photo cleared as showing the product (site_photos_qc.json, built by meta-cards/tools/site_photo_qc.py).
    Owner rule 21/10: swatch and sample charts never reach Meta. Unknown or unclassified = not ok (fail-closed)."""
    global _SITE_QC
    if _SITE_QC is None:
        p = os.path.join(os.path.dirname(HERE), 'site_photos_qc.json')
        _SITE_QC = json.load(open(p)) if os.path.exists(p) else {}
    return bool(_SITE_QC.get(u, {}).get('ok'))

def finance_line(price, iid=None, tbi=None):
    """v9 instalments pill, same split as the site (homepage instalments section + site product cards, 2026-10-19):
    up to EUR 1,000 -> TBI, 6 interest-free, every product (owner 28/12/2026; the site shows the same since 21/12); up to EUR 10,000 -> TBI Bank, up to 60.
    No monthly amount (credit-cost figures need a representative example). tbi=False still returns the old Klarna pill: supp_build uses it only to recognise
    a video that is not rebuilt yet. Rollback: tbi = bool(iid and tbi_on(iid)).
    Number-led pill (all up to EUR 1,000, test half above): 3-tuple (chip, groups, 'N') drawn number-led by fin_pill; groups split by ' | ', the first number of each group is big."""
    try: p = float(price.split()[0])
    except (ValueError, IndexError): return None
    if tbi is None: tbi = p <= 1000 or bool(iid and tbi_on(iid))  # tbi=True/False forces the arm (supp_build video fallback)
    if tbi:
        if 0 < p <= 1000: return ('TBI', '6 άτοκες δόσεις', 'N')
        if 1000 < p <= 10000: return ('TBI', '12 άτοκες | έως 60 δόσεις', 'N')
        return None
    if 0 < p <= 1000: return ('Klarna', '3 άτοκες δόσεις')
    if 1000 < p <= 10000: return ('TBI', 'Έως 60 δόσεις')
    return None

# ---------- colour: pick the most contrasting swatches (greedy farthest point in Lab) ----------
def lab(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = ((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    x, y, z = (r * .4124 + g * .3576 + b * .1805) / .95047, r * .2126 + g * .7152 + b * .0722, (r * .0193 + g * .1192 + b * .9505) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))

_tlab = {}
def slab(s):
    """Lab of what the swatch really shows: mean of its sprite tile centre (hex fallback for plain colours)."""
    if not s.get('sprite'): return lab(s['hex'])
    k = (s['sprite'], s['i'])
    if k not in _tlab:
        sp = Image.open(os.path.join(ASSETS, 'sprites', s['sprite'])).convert('RGB'); tw = sp.width / s['n']
        r, g, b = sp.crop((int(s['i'] * tw + tw * .25), int(sp.height * .25), int(s['i'] * tw + tw * .75), int(sp.height * .75))).resize((1, 1), Image.BOX).getpixel((0, 0))
        _tlab[k] = lab(f'#{r:02x}{g:02x}{b:02x}')
    return _tlab[k]

LOUD = 45  # e.g. pure red: skipped unless nothing calmer is left
STRONG = 20  # Lab chroma above this = a strong colour; at most one per card keeps the row calm
def chroma(l): return math.hypot(l[1], l[2])

def calm_pick(sw, k, first=None):
    """Spread picks over light and dark (lightness weighted 1.6x), at most 1 strong colour; `first` (photo match) leads."""
    if len(sw) <= k: return ([sw[first]] + [s for i, s in enumerate(sw) if i != first]) if first is not None else sw
    L = [slab(s) for s in sw]
    d = lambda a, b: math.sqrt((1.6 * (L[a][0] - L[b][0])) ** 2 + (L[a][1] - L[b][1]) ** 2 + (L[a][2] - L[b][2]) ** 2)
    neutral = sorted(range(len(sw)), key=lambda i: chroma(L[i]))[:max(1, len(sw) // 2)]
    pick = [first if first is not None else min(neutral, key=lambda i: abs(L[i][0] - 50))]
    while len(pick) < k:
        strong_used = sum(chroma(L[i]) > STRONG for i in pick) >= 1
        free = [i for i in range(len(sw)) if i not in pick]
        pool = [i for i in free if chroma(L[i]) <= LOUD and not (strong_used and chroma(L[i]) > STRONG)] or [i for i in free if not (strong_used and chroma(L[i]) > STRONG)] or free
        pick.append(max(pool, key=lambda i: min(d(i, p) for p in pick)))
    head, rest = pick[:1], sorted(pick[1:], key=lambda i: L[i][0])  # photo colour first, then dark to light
    return [sw[i] for i in (head + rest)]

def photo_match(im, sw):
    """Index of the swatch closest to the product's own colour in the photo, or None when nothing covers >= 3% of it."""
    import numpy as np
    sm = im.resize((160, round(160 * im.height / im.width)))
    a = np.asarray(sm, dtype=float)[int(sm.height * .2):int(sm.height * .9), int(sm.width * .12):int(sm.width * .88)] / 255
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    xyz = a @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / np.array([.95047, 1, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    px = np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1).reshape(-1, 3)
    px = px[px[:, 0] < 88]  # drop white walls and bright floors
    if all(s.get('sprite', '').startswith(('jtpk-bc', 'jtpk-rustic', 'jtpk-fellis')) for s in sw):
        px = px[np.hypot(px[:, 1], px[:, 2]) > 8]  # wood finishes: ignore grey floors/walls, keep the warm wood tones
    if not len(px): return None
    cnt = [int((np.linalg.norm(px - np.array(slab(s)), axis=1) < 10).sum()) for s in sw]
    best = max(range(len(sw)), key=lambda i: cnt[i])
    return best if cnt[best] >= 0.03 * len(px) else None

def is_cutout(im):
    """Product shot on plain white (no room): >= 90% of the outer 2% border is near white."""
    import numpy as np
    a = np.asarray(im.convert('RGB').resize((200, round(200 * im.height / im.width))))
    b = max(2, a.shape[0] // 50)
    edge = np.concatenate([a[:b].reshape(-1, 3), a[-b:].reshape(-1, 3), a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    return float((edge.min(1) > 235).mean()) >= 0.9

# ---------- drawing ----------
def mask(size, r=None):
    m = Image.new('L', (size[0] * X, size[1] * X), 0); dr = ImageDraw.Draw(m); box = (0, 0, m.width - 1, m.height - 1)
    dr.ellipse(box, fill=255) if r is None else dr.rounded_rectangle(box, radius=r * X, fill=255)
    return m.resize(size, Image.LANCZOS)

from PIL import ImageFilter
# depth: the website's own shadow recipes (live Texas page, 2026-10-19), warm ink rgba(53,38,0,a), px at 1080 ≈ 2.4x CSS px
PHOTO_SH = [(5, 10, 0, .06), (43, 96, -53, .30)]   # .woocommerce-product-gallery__wrapper: 0 2px 4px .06, 0 18px 40px -22px .3
BTN_SH = [(24, 66, -19, .45), (5, 14, 0, .12)]      # .jth-btn: 0 10px 28px -8px .45, 0 2px 6px .12
DOT_SH = [(3, 12, 0, .14), (10, 22, -8, .22)]       # swatch lift (site swatch: white ring + soft drop)
# v11 deeper card (owner pick 22/10): white card on a deeper cream, stronger lift on every layer, photo +4% vs v10
D11_GROUND, D11_INSET, D11_M = '#eae0cd', 16, 40
D11_CARD_SH = [(10, 24, 0, .16), (70, 140, -26, .50)]
D11_PHOTO_SH = [(6, 14, 0, .10), (50, 110, -46, .42)]
D11_BTN_SH = [(28, 70, -16, .55), (6, 16, 0, .18)]
D11_DOT_SH = [(4, 14, 0, .22), (12, 26, -6, .32)]
def split_name(nm):
    """v11 editorial name: 'Γωνιακός Καναπές Aigina' -> ('Γωνιακός Καναπές', 'Aigina'), split before the first Latin word.
    No Latin word, or nothing before it -> ('', nm): the full name stays one line."""
    w = nm.split(); k = next((j for j, t in enumerate(w) if t[:1].isascii() and t[:1].isalpha()), len(w))
    return (' '.join(w[:k]), ' '.join(w[k:])) if 0 < k < len(w) else ('', nm)
def caps(t): return ''.join(ch for ch in unicodedata.normalize('NFD', t.upper()) if unicodedata.category(ch) != 'Mn')  # Greek caps drop accents
def shadow(c, box, radius, layers):
    """Paint layered soft shadows under box=(x0,y0,x1,y1); spread<0 shrinks the shape, like CSS."""
    x0, y0, x1, y1 = box; pad = 140
    for dy, blur, spread, a in layers:
        m = Image.new('L', (int(x1 - x0) + 2 * pad, int(y1 - y0) + 2 * pad), 0)
        r = radius if radius is not None else (y1 - y0) / 2
        ImageDraw.Draw(m).rounded_rectangle((pad - spread, pad - spread, pad + x1 - x0 + spread, pad + y1 - y0 + spread), radius=max(0, r + spread), fill=int(255 * a))
        m = m.filter(ImageFilter.GaussianBlur(blur / 2))
        c.paste(Image.new('RGB', m.size, (53, 38, 0)), (int(x0 - pad), int(y0 - pad + dy)), m)

def ring(c, cx, cy, r, color=LINE, w=3, fill=None):
    big = Image.new('RGBA', ((2 * r + 6) * X,) * 2, (0, 0, 0, 0))
    ImageDraw.Draw(big).ellipse((X, X, big.width - X, big.height - X), outline=color, width=w * X, fill=fill)
    big = big.resize((2 * r + 6,) * 2, Image.LANCZOS); c.paste(big, (cx - r - 3, cy - r - 3), big)

def pill(c, x, y, text, font, fg, bg, h=64, pad=26, outline=None, depth=None, icon=None):
    d = ImageDraw.Draw(c); iw = icon.width + 14 if icon else 0; w = int(d.textlength(text, font=font) + 2 * pad + iw)
    if depth: shadow(c, (x, y, x + w, y + h), h / 2, depth)
    big = Image.new('RGBA', (w * X, h * X), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, big.width - 1, big.height - 1), radius=h * X // 2, fill=bg, outline=outline, width=3 * X if outline else 0)
    big = big.resize((w, h), Image.LANCZOS); c.paste(big, (int(x), int(y)), big)
    if icon: c.paste(icon, (int(x + pad), int(y + (h - icon.height) / 2)), icon)
    d.text((x + iw + (w - iw) / 2, y + h / 2), text, font=font, fill=fg, anchor='mm'); return w

_sprites = {}
def swatch_dot(c, s, cx, cy, r, sh=None):
    if s.get('sprite'):
        sp = _sprites.get(s['sprite']) or _sprites.setdefault(s['sprite'], Image.open(os.path.join(ASSETS, 'sprites', s['sprite'])).convert('RGB'))  # get first: setdefault alone re-decoded the WebP on every call
        tw = sp.width / s['n']; x0 = s['i'] * tw
        tile = sp.crop((int(x0 + tw * .2), int(sp.height * .2), int(x0 + tw * .8), int(sp.height * .8))).resize((2 * r, 2 * r), Image.LANCZOS)
    else:
        tile = Image.new('RGB', (2 * r, 2 * r), s['hex'])
    shadow(c, (cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4), None, sh or DOT_SH)
    ring(c, cx, cy, r + 2, color='white', w=5, fill='white')  # site swatch: 2px white ring
    c.paste(tile, (cx - r, cy - r), mask((2 * r, 2 * r))); ring(c, cx, cy, r, color=(53, 38, 0, 30), w=2)

def ruler_icon(size, color):
    b = size * X; im = Image.new('RGBA', (b * 2, b * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w, h, lw = b * 1.5, b * 0.5, int(b * 0.09); x0, y0 = (b * 2 - w) / 2, (b * 2 - h) / 2
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=b * 0.08, outline=color, width=lw)
    for i in range(1, 6): tx = x0 + w * i / 6; d.line((tx, y0, tx, y0 + h * (0.5 if i % 2 else 0.35)), fill=color, width=lw)
    return im.rotate(45, resample=Image.BICUBIC).crop((b // 2, b // 2, b * 3 // 2, b * 3 // 2)).resize((size, size), Image.LANCZOS)

bottom_left.RULER = ruler_icon
def fit(d, text, weight, size, maxw, floor=42):
    while size > floor and d.textlength(text, font=FONT(weight, size)) > maxw: size -= 2
    f = FONT(weight, size)
    while d.textlength(text, font=f) > maxw: text = text[:-2] + '…'
    return text, f

def trim_white(im):
    box = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).convert('L').point(lambda p: 255 if p > 12 else 0).getbbox()
    return im.crop(box) if box else im

def bg_alpha(t):
    """Soft mask for the v9 cream panel: only the white background CONNECTED TO THE PHOTO EDGE turns transparent
    (flood fill from a white frame, small colour tolerance). White parts inside the product stay white, not cream."""
    import numpy as np
    P = 4; pad = Image.new('RGB', (t.width + 2 * P, t.height + 2 * P), 'white'); pad.paste(t.convert('RGB'), (P, P))
    ImageDraw.floodfill(pad, (0, 0), (255, 0, 255), thresh=24)
    q = np.asarray(pad)[P:-P, P:-P].astype(int)
    bg = (q[..., 0] == 255) & (q[..., 1] == 0) & (q[..., 2] == 255)
    a = np.asarray(t.convert('RGB')).astype(int).min(2)
    near = np.asarray(Image.fromarray((bg * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5))) > 0
    soft = np.clip((250 - a) * 255 / 22, 0, 255)  # anti-aliased product edge next to the background
    alpha = np.where(bg, 0, np.where(near, np.maximum(soft, 0), 255)).astype('uint8')
    return Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(1))

FIN_H = lambda fin: 84 if fin and len(fin) == 3 else 72  # pill height; the bottom edge stays at y + 72 either way

def fin_groups(text):
    """'12 άτοκες | έως 60 δόσεις' -> [(pre, num, word, quiet)]: first numeric word is the big number; groups after the first are quiet."""
    out = []
    for i, gr in enumerate(text.split(' | ')):
        w = gr.split(); k = next(j for j, t in enumerate(w) if t.isdigit())
        out.append((' '.join(w[:k]), w[k], ' '.join(w[k + 1:]), i > 0))
    return out

def fin_pill_n(c, x, y, fin, sh=None):
    """TBI test pill (owner pick 21/12, mocks A20/B21): chip + big number + words; later groups smaller and grey, split by a thin line."""
    label, text, _ = fin; h = 84; top = y + 72 - h; d = ImageDraw.Draw(c); tl = lambda t, f: d.textlength(t, font=f)
    fonts = lambda q: (FONT(500, 24), FONT(700, 40), FONT(600, 28)) if q else (FONT(500, 26), FONT(700, 56), FONT(600, 30))
    gs = fin_groups(text)
    gw = lambda g: (tl(g[0], fonts(g[3])[0]) + 8 if g[0] else 0) + tl(g[1], fonts(g[3])[1]) + 10 + tl(g[2], fonts(g[3])[2])
    cw = tl(label, FONT(700, 28)) + 24 + 16
    w = int(12 + cw + sum(gw(g) for g in gs) + 40 * (len(gs) - 1) + 24)
    shadow(c, (x, top, x + w, top + h), h / 2, (sh or BTN_SH)[1:])
    big = Image.new('RGBA', (w * X, h * X), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, big.width - 1, big.height - 1), radius=h * X // 2, fill='white')
    big = big.resize((w, h), Image.LANCZOS); c.paste(big, (int(x), int(top)), big)
    pill(c, x + 12, top + (h - 48) / 2, label, FONT(700, 28), CREAM, INK, h=48, pad=12)
    cx, cy = x + 12 + cw, top + h / 2
    for i, (pre, num, word, q) in enumerate(gs):
        fp, fb, fs = fonts(q); col = INK2 if q else INK
        if i: d.line((cx + 19, top + 20, cx + 19, top + h - 20), fill=LINE, width=3); cx += 40
        if pre: d.text((cx, cy + 2), pre, font=fp, fill=INK2, anchor='lm'); cx += tl(pre, fp) + 8
        d.text((cx, cy), num, font=fb, fill=col, anchor='lm'); cx += tl(num, fb) + 10
        d.text((cx, cy + 2), word, font=fs, fill=col, anchor='lm'); cx += tl(word, fs)
    return w

def fin_pill(c, x, y, fin, h=72, sh=None):
    """White pill on the photo: dark provider chip (Klarna/TBI) + instalment line."""
    if len(fin) == 3: return fin_pill_n(c, x, y, fin, sh=sh)
    label, text = fin
    d = ImageDraw.Draw(c); f = FONT(600, 36); chip = FONT(700, 28)
    cw = int(d.textlength(label, font=chip)) + 24; w = int(d.textlength(text, font=f)) + cw + 26 + 26
    shadow(c, (x, y, x + w, y + h), h / 2, (sh or BTN_SH)[1:])
    big = Image.new('RGBA', (w * X, h * X), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, big.width - 1, big.height - 1), radius=h * X // 2, fill='white')
    big = big.resize((w, h), Image.LANCZOS); c.paste(big, (x, y), big)
    pill(c, x + 10, y + 12, label, chip, CREAM, INK, h=h - 24, pad=12)
    d.text((x + 10 + cw + 14, y + h / 2), text, font=f, fill=INK, anchor='lm')

ALLOWED_HOSTS = ('jthomedesign.gr', 'www.jthomedesign.gr')  # images are only fetched from the client's own site
def card(it, out):
    u = urllib.parse.urlparse(it['image'])
    if u.scheme != 'https' or u.hostname not in ALLOWED_HOSTS: raise ValueError(f"refused image host for {it['id']!r}")
    raw = urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(it['image'], safe=':/%?=&'), headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
    im = Image.open(io.BytesIO(raw))
    if im.mode in ('RGBA', 'LA', 'P'): im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, 'white'); bg.alpha_composite(im); im = bg
    im = im.convert('RGB'); cut = is_cutout(im); im = trim_white(im)
    if it.get('crop') and not cut and not it.get('p1'): im = im.crop(tuple(it['crop']))  # v8: zoom onto the product (box from v8_crops.json, QC'd offline)
    # v10 4:5 (owner-approved 2026-10-21, rolled out per group): crop-safe, so a centre square crop (carousels) keeps every
    # readable element; only the bottom showroom strip and a little of the photo top fall outside the square
    HC = 1350 if it.get('r45') else S; BOT = 135 if it.get('r45') else 0
    d11 = it.get('d11'); mg = D11_M if d11 else M
    psh, bsh, dsh = (D11_PHOTO_SH, D11_BTN_SH, D11_DOT_SH) if d11 else (PHOTO_SH, BTN_SH, DOT_SH)
    c = Image.new('RGB', (S, HC), D11_GROUND if d11 else 'white'); d = ImageDraw.Draw(c)
    if d11:  # v11: the whole card is a white sheet lifted off a deeper cream
        cw = S - 2 * D11_INSET; shadow(c, (D11_INSET, D11_INSET, S - D11_INSET, HC - D11_INSET), 36, D11_CARD_SH)
        c.paste(Image.new('RGB', (cw, HC - 2 * D11_INSET), 'white'), (D11_INSET, D11_INSET), mask((cw, HC - 2 * D11_INSET), 36))
    # info block anchored to the bottom; the photo takes the rest at full width (never cropped)
    has_opt = bool(it['swatches'] or it['sizes'])
    # v10 (2026-10-21, owner-approved proposal 7): same information, sized for a ~300 px carousel tile:
    # bold 72 px name, 84 px rows, 5 bigger swatches, bold size/colour count, larger phone pill
    NM, ROW, GAP, TOP = 72, 84, 32, 36
    nm = it['name'].replace('"', '').replace('  ', ' ')
    if d11 and d.textlength(nm, font=FONT(600, 52)) > S - 2 * mg - 8 and ' με ' in nm: nm = nm.split(' με ')[0]
    cat, model = split_name(nm) if d11 else ('', nm)
    if d11: NM, GAP, TOP = 80, 14, 22  # v11: tighter rows pay for the category line, the photo grows instead of shrinking
    EH = 36 if cat else 0
    info_h = NM + GAP + (ROW + GAP if has_opt else 0) + ROW + EH
    area_top, area_bot = mg, HC - mg - BOT - info_h - TOP
    v9 = it.get('v9'); fin = it.get('finance') if v9 else None
    if v9 and cut:  # v9: cream panel the size of the photo frame, product centred, kept clear of the instalments pill
        aw, ah = S - 2 * mg, area_bot - area_top; free = 24 + FIN_H(fin) + 12 if fin else 0
        pr = min(aw * 0.94 / im.width, (ah - free) * 0.94 / im.height); t = im.resize((round(im.width * pr), round(im.height * pr)), Image.LANCZOS)
        shadow(c, (mg, area_top, mg + aw, area_top + ah), 28, psh)
        panel = Image.new('RGB', (aw, ah), CREAM); panel.paste(t, ((aw - t.width) // 2, (ah - free - t.height) // 2 + 8), bg_alpha(t))
        c.paste(panel, (mg, area_top), mask(panel.size, 28)); px, py, tw, th = mg, area_top, aw, ah
    else:
        r = min((S - 2 * mg) / im.width, (area_bot - area_top) / im.height); t = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
        px, py = (S - t.width) // 2, area_top + (area_bot - area_top - t.height) // 2; tw, th = t.size
        if cut: c.paste(t, (px, py))  # white-background shot: no box, no shadow, the product sits on the card
        else: shadow(c, (px, py, px + t.width, py + t.height), 28, psh); c.paste(t, (px, py), mask(t.size, 28))
    bx = px + 24
    for b in it['badges'][:1 if it.get('warranty') else 2]:  # warranty takes the 2nd chip slot
        dark = b == 'ΝΕΟ'
        bx += pill(c, bx, py + 24, b, FONT(700 if dark else 600, 36), CREAM if dark else INK, INK if dark else (255, 255, 255),
                   h=68, pad=28, depth=bsh[1:]) + 14
    if it.get('warranty'): pill(c, bx, py + 24, WARRANTY, FONT(600, 36), INK, (255, 255, 255), h=68, pad=26, depth=bsh[1:], icon=shield(38, INK))

    if fin: fin_pill(c, px + 24, py + th - 24 - 72, fin, sh=bsh)  # v9 instalments, on the photo (photo keeps its size)
    x, y = mg + 4, area_bot + TOP
    if not d11 and d.textlength(nm, font=FONT(600, 52)) > S - 2 * mg - 8 and ' με ' in nm: nm = model = nm.split(' με ')[0]  # "… με Σκαμπό/αποθηκευτικό" is detail, not name
    if cat: d.text((x, y), caps(cat), font=FONT(600, 30), fill=INK2, anchor='lt'); y += EH  # v11 editorial: category line over the model name
    name, f = fit(d, model, 700, NM, S - 2 * mg - 8, floor=50)
    d.text((x, y), name, font=f, fill=INK, anchor='lt'); y += NM + GAP
    if it['swatches']:
        rad, gap, show = 42, 18, 5
        if d11: show, gap = 8, 30 - rad  # v11: 7 overlapping swatches + "+N", no colour-count text (owner 22/10)
        many = len(it['swatches']) > show; pick = calm_pick(it['swatches'], show - 1 if many else show, photo_match(im, it['swatches']))
        cx = x + rad + 4
        for s_ in pick: swatch_dot(c, s_, cx, y + rad + 2, rad, sh=dsh); cx += 2 * rad + gap
        if many:  # "+N" overflow cue: same size and lift as a swatch, cream face
            shadow(c, (cx - rad - 4, y - 2, cx + rad + 4, y + 2 * rad + 6), None, dsh)
            ring(c, cx, y + rad + 2, rad + 2, color='white', w=5, fill='white'); ring(c, cx, y + rad + 2, rad, color=LINE, w=2, fill=CREAM)
            d.text((cx, y + rad + 2), f"+{len(it['swatches']) - len(pick)}", font=FONT(600, 38), fill=INK, anchor='mm'); cx += 2 * rad + gap
        if not d11: d.text((cx + 6, y + rad + 2), f"{len(it['swatches'])} χρώματα", font=FONT(600, 46), fill=INK, anchor='lm')
        y += ROW + GAP
    elif it['sizes']:
        pref = [s_ for s_ in SIZE_PREF if s_ in it['sizes']][:3] or it['sizes'][:3]
        cx = x
        for s_ in pref: cx += pill(c, cx, y, s_.replace('x', '×'), FONT(600, 44), INK, 'white', h=ROW, pad=26, outline=LINE, depth=dsh) + 14
        if len(it['sizes']) > len(pref): cx += pill(c, cx, y, f"+{len(it['sizes']) - len(pref)}", FONT(600, 44), INK, CREAM, h=ROW, pad=24, outline=LINE, depth=dsh) + 14
        y += ROW + GAP
    # last row: dimensions (icon + text) left, phone as the site's dark pill button right
    ph = Image.open(os.path.join(HERE, 'icon-phone-hi.png')).convert('RGBA'); ph = ph.resize((round(ph.width * 44 / ph.height), 44), Image.LANCZOS)
    ph = Image.merge('RGBA', (*Image.new('RGB', ph.size, CREAM).split(), ph.split()[3]))  # cream icon on the dark button
    pf = FONT(700, 46); pw = int(d.textlength(PHONE, font=pf) + 2 * 30 + ph.width + 14)
    pill(c, S - mg - pw, y, PHONE, pf, CREAM, INK, h=ROW, pad=30, depth=bsh, icon=ph)
    if it.get('bl'): bottom_left.draw(c, it['bl'], x, y, ROW, S - mg - pw - 24, FONT, INK, INK2)  # approved line (owner 27/12)
    elif it['dims']:
        ic = ruler_icon(52, INK2); c.paste(ic, (x - 2, y + 16), ic)
        dt, df = fit(d, it['dims'], 600, 48, S - mg - pw - 24 - (x + 68), floor=36)
        d.text((x + 68, y + ROW / 2), dt, font=df, fill=INK, anchor='lm')
    if BOT:  # showroom + nationwide delivery strip below the centre square
        import make_v9x as x9
        sy = HC - BOT; c.paste(Image.new('RGB', (S, BOT), CREAM), (0, sy)); d.line((0, sy, S, sy), fill=LINE, width=2)
        lw_ = x9.loc_line(c, 0, 0, 60, size=40, measure=True); x9.loc_line(c, (S - lw_) // 2, sy + (BOT - 60) // 2, 60, size=40, color=INK)
    os.makedirs(os.path.dirname(out), exist_ok=True); c.save(out, quality=90, optimize=True)
