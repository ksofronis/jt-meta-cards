"""Build feed/supplementary.csv (id,image_link) for Meta.
Includes the first N ids of the rollout order (supp_count.txt) whose manifest photo+title still match the live feed.
Products whose photo or title changed are left out, so Meta keeps their original image."""
import csv, json, re, html, urllib.request
SRC = 'https://jthomedesign.gr/wp-content/uploads/wpwoof-feed/xml/facebook.xml'
raw = urllib.request.urlopen(urllib.request.Request(SRC, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read().decode()
cur, ptype, extra, price = {}, {}, {}, {}
for b in re.findall(r'<item>.*?</item>', raw, re.S):
    g = lambda t: (re.search(rf'<g:{t}>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</g:{t}>', b, re.S) or [None, ''])[1].strip()
    cur[g('id')] = (html.unescape(g('image_link')), html.unescape(g('title')))  # same text as the XML parser (&quot; etc.)
    ptype[g('id')] = html.unescape(g('product_type'))
    extra[g('id')] = [html.unescape(u.strip()) for u in re.findall(r'<g:additional_image_link>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</g:additional_image_link>', b, re.S)]
    price[g('id')] = g('sale_price') or g('price')
man = json.load(open('manifest_items.json'))
order = [l.strip() for l in open('supp_order.txt') if l.strip()]
n = int(open('supp_count.txt').read().strip())
import datetime, os
# v2 cards (fixed names, sofa line, new badges) switch on at V2_AT so the image change happens at night
V2_AT = datetime.datetime(2026, 10, 10, 20, 55, tzinfo=datetime.timezone.utc)  # 23:55 Athens, Meta reads at 00:06
v2 = set(open('v2_ids.txt').read().split()) if os.path.exists('v2_ids.txt') and datetime.datetime.now(datetime.timezone.utc) >= V2_AT else set()
v2 |= set(open('v2_now.txt').read().split()) if os.path.exists('v2_now.txt') else set()  # name fixes + sofas: switched immediately
v3 = set(open('v3_now.txt').read().split()) if os.path.exists('v3_now.txt') else set()  # sofas, customization strip on the photo
# v4: 9 modular sofas with the Πολυμορφικός badge; switch with the rest at V2_AT (no second daytime dropout)
v4 = set(open('v4_ids.txt').read().split()) if os.path.exists('v4_ids.txt') and datetime.datetime.now(datetime.timezone.utc) >= V2_AT else set()
# v5: up to 2 badges side by side (138 cards); also switches at V2_AT, highest priority
v5 = set(open('v5_ids.txt').read().split()) if os.path.exists('v5_ids.txt') and datetime.datetime.now(datetime.timezone.utc) >= V2_AT else set()
v6 = set(open('v6_ids.txt').read().split()) if os.path.exists('v6_ids.txt') else set()  # 11/10: clock, latex, velvet, colour choice, storage, Σε N διαστάσεις/χρώματα (live immediately)
url = lambda i: f'https://ksofronis.github.io/jt-meta-cards/{"v6" if i in v6 else "v5" if i in v5 else "v4" if i in v4 else "v3" if i in v3 else "v2" if i in v2 else "item"}/{i}.jpg'
# auto cards (auto_cards.py): new products and products whose photo/title changed; used while they match the live feed
auto = json.load(open('auto_manifest.json')) if os.path.exists('auto_manifest.json') else {}
ok_auto = lambda i: i in auto and i in cur and cur[i] == (auto[i]['image'], auto[i]['title'])
ok_man = lambda i: i in man and i in cur and cur[i] == (man[i]['image'], man[i]['title'])
# v7 cards (v7_cards.py): highest priority, only for groups enabled in v7_groups.txt and while they match the live feed
import sys; sys.path.insert(0, 'generator'); import v7_groups
v7on = v7_groups.enabled()
v7m = json.load(open('v7_manifest.json')) if os.path.exists('v7_manifest.json') else {}
ok_v7 = lambda i: i in v7m and i in cur and cur[i] == (v7m[i]['image'], v7m[i]['title']) and v7_groups.group_of(ptype.get(i, '')) in v7on
ids = order[:n] + [i for i in cur if i not in set(order)]
pick = lambda i: v7m[i]['path'] if ok_v7(i) else auto[i]['path'] if ok_auto(i) and not ok_man(i) else None
rows = [(i, f"https://ksofronis.github.io/jt-meta-cards/{pick(i)}" if pick(i) else url(i)) for i in ids if ok_v7(i) or ok_man(i) or ok_auto(i)]
main_of = dict(rows).get
# v9 extras (v9_extras.py, top products): cards 2/3 lead the gallery, the site's own gallery photos follow (never dropped);
# videos as video[0] (9:16) and video[1] (1:1). Every row repeats its site gallery so the column never blanks a product's photos.
import make_v7
V9 = os.path.exists('v9.txt') and open('v9.txt').read().strip() == 'on'
v9x = json.load(open('v9x_manifest.json')) if V9 and os.path.exists('v9x_manifest.json') else {}
crops = json.load(open('v8_crops.json')) if os.path.exists('v8_crops.json') else {}
def x_ok(i):
    if i not in v9x or i not in cur: return False
    crop = crops[i]['crop'] if i in crops and crops[i]['image'] == cur[i][0] else None
    fin = '|'.join(make_v7.finance_line(price.get(i, ''), i) or ('-',)) + make_v7.name_salt(cur[i][1])
    # TBI test (21/12): the other arm's video stays live until this product's new one is uploaded (start of the test and rollback alike)
    fins = {fin} | {'|'.join(make_v7.finance_line(price.get(i, ''), i, tbi=t) or ('-',)) + make_v7.name_salt(cur[i][1]) for t in (False, True)}
    nobl = lambda k: k[:3] + [re.sub(r'\|BL[0-9a-f]{6}', '', k[3])]  # bottom-left line (27/12): a video with the old or no line stays live until its new one is uploaded
    ok = nobl(v9x[i]['key']) in [nobl(k) for k in [[cur[i][0], cur[i][1], crop, f + sl] for f in fins for sl in (make_v7.x_salt(i), make_v7.X_SALT_PREV)]]  # previous design stays live until the new upload
    return ok and bool(v9x[i].get('r2'))  # published only once uploaded to R2: v9x/ is gitignored, a local file is not a public URL (21/10)
PAGES = 'https://ksofronis.github.io/jt-meta-cards/'
R2_PUBLIC = open('r2_public.txt').read().strip().rstrip('/') + '/' if os.path.exists('r2_public.txt') else None  # bucket's public URL
def more(i):
    f = v9x[i]['files'] if x_ok(i) else {}
    base = R2_PUBLIC if v9x.get(i, {}).get('r2') and R2_PUBLIC else PAGES
    qc = v9x.get(i, {}).get('qc', {}); f = {k: v for k, v in f.items() if qc.get(k) is True}  # guardrail (21/10): only assets that passed qc_assets reach Meta; no flag = not published
    # owner decisions 21/10 ("0 chance of a photo with no context"): no colour card, no detail card, no site gallery photos
    # (sample charts and detail close-ups shown alone). The main card fills the field: an empty cell may keep Meta's old copy.
    imgs = [main_of(i)]
    # video[0] = Meta's default: the 1:1 file (safe in every placement); video[1] = 9:16 alternative for Stories/Reels (owner 22/10)
    return [','.join(imgs[:20]), base + f['feed'] if 'feed' in f else '', base + f['story'] if 'story' in f else '']
# weekly product tiers (meta-cards/scorecard/build.py, owner 22/10): jt_a / jt_b / jt_c / jt_new as custom_label_4 for product sets.
# Labels 0 and 1 belong to the site feed. A label alone changes no delivery: only product sets that filter on it do.
tiers = json.load(open('product_tiers.json')) if os.path.exists('product_tiers.json') else {}
# One true line per product for the ad headline {{product.custom_label_2}} (owner 26/12/2026). No live ad reads this field except the clones. Not short_description: the shop's main feed owns it and Meta blocks it here.
# A line applies only while the live title still equals expected_live_title; new or renamed products get the general line, so no cell is empty.
# Undo: delete ad_lines.csv (the column then repeats the general line).
AD_LINE = 'Από τη JT Home Design.'
adl = {r['id']: r for r in csv.DictReader(open('ad_lines.csv', encoding='utf-8'))} if os.path.exists('ad_lines.csv') else {}
line = lambda i: adl[i]['line'] if i in adl and cur[i][1] == adl[i]['expected_live_title'] else AD_LINE
# Catalog title = that line first, then the name without dimensions (owner 28/12/2026): the "More From" grid shows the catalog title, never the ad headline.
# New or renamed products keep the live title until they get a line. This ended the A9 title test on Meta early (a9_titles.csv is no longer read; the Google copy runs on).
# Undo: title(...) returns cur[i][1].
from catalog_title import catalog_title
title = lambda i: catalog_title(line(i), cur[i][1]) if line(i) != AD_LINE else cur[i][1]
with open('feed/supplementary.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['id', 'image_link', 'additional_image_link', 'video[0].url', 'video[1].url', 'custom_label_4', 'title', 'custom_label_2'])
    w.writerows([r[0], r[1], *more(r[0]), tiers.get(r[0], 'jt_new'), title(r[0]), line(r[0])] for r in rows)
print('supplementary rows', len(rows), 'of first', n, '| auto', sum(1 for r in rows if '/auto/' in r[1]), '| v2', sum(1 for r in rows if '/v2/' in r[1]), '| v3', sum(1 for r in rows if '/v3/' in r[1]), '| v4', sum(1 for r in rows if '/v4/' in r[1]), '| v5', sum(1 for r in rows if '/v5/' in r[1]), '| v6', sum(1 for r in rows if '/v6/' in r[1]), '| v7', sum(1 for r in rows if '/v7/' in r[1]), '| v9 extras', sum(1 for r in rows if x_ok(r[0])))
