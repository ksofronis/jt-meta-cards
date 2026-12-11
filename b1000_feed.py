"""Campaign B test feed (owner 12/12): products above EUR 1,000 with the tbi "12 άτοκες δόσεις" card (direction 2).
Copies the live feed, keeps only the ids in b1000/ids.txt that have a card in b1000/item/, points image_link at it.
Feeds the separate B catalog only; the main feed and catalog are untouched. Refuses to publish a broken source."""
import os, re, sys, urllib.request, xml.etree.ElementTree as ET
SRC = 'https://jthomedesign.gr/wp-content/uploads/wpwoof-feed/xml/facebook.xml'
BASE = 'https://ksofronis.github.io/jt-meta-cards/b1000/item/'
OUT = 'b1000/feed/facebook.xml'
ids = set(open('b1000/ids.txt').read().split())
raw = urllib.request.urlopen(urllib.request.Request(SRC, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read().decode('utf-8')
ET.fromstring(raw.encode())  # source must be valid XML
blocks = re.split(r'(<item>.*?</item>)', raw, flags=re.S)
src_items = kept = 0
for i, b in enumerate(blocks):
    if not b.startswith('<item>'): continue
    src_items += 1
    m = re.search(r'<g:id>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</g:id>', b, re.S)
    iid = m.group(1).strip() if m else ''
    if iid in ids and os.path.exists(f'b1000/item/{iid}.jpg'):
        blocks[i] = re.sub(r'(<g:image_link>)(?:<!\[CDATA\[)?.*?(?:\]\]>)?(</g:image_link>)',
                           lambda x: f'{x.group(1)}<![CDATA[{BASE}{iid}.jpg]]>{x.group(2)}', b, count=1, flags=re.S)
        kept += 1
    else:
        blocks[i] = ''
out = re.sub(r'\n\s*\n+', '\n', ''.join(blocks))
ET.fromstring(out.encode())  # output must be valid XML
prev = len(re.findall(r'<item>', open(OUT).read())) if os.path.exists(OUT) else len(ids)
if src_items < 100 or kept < 0.9 * prev:
    sys.exit(f'REFUSED: kept {kept} of source {src_items} vs {prev} previously published')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w').write(out)
print(f'b1000: source {src_items} kept {kept} of {len(ids)} ids')
