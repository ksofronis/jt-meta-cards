"""One-off: draw every pending card with the server's text engine, 4 at a time. Output goes to an artifact, nothing is published."""
import sys, json, hashlib, multiprocessing as mp
from PIL import features
assert features.check('raqm')
src = open('v7_cards.py').read(); exec(src[:src.index("os.makedirs('v7'")])
import os; os.makedirs('out/v7', exist_ok=True); IT = {g(it, 'id'): it for it in todo}
def do(i):
    it = IT[i]; img, title, crop, v9 = g(it, 'image_link'), g(it, 'title'), crop_of(it), v9_of(it)
    p = f"v7/{i}-{hashlib.sha1((img + '|' + title + ('|' + str(crop) if crop else '') + ('|' + v9 if v9 else '')).encode()).hexdigest()[:8]}.jpg"
    for a in range(3):
        try: m.card(dict(m.build(it), crop=crop, v9=bool(v9), r45=R45(it)), 'out/' + p); break
        except Exception as e: err = str(e)[:150]
    else: return i, None, err
    return i, p, {'image': img, 'title': title, 'path': p, **({'crop': crop} if crop else {}), **({'v9': v9} if v9 else {})}
with mp.get_context('fork').Pool(4) as P: R = P.map(do, IT, chunksize=8)
print('drawn', sum(1 for r in R if r[1]), 'failed', [r for r in R if not r[1]])
json.dump({i: e for i, p, e in R if p}, open('out/new_manifest.json', 'w'), ensure_ascii=False)
