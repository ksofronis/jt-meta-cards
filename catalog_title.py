"""Catalog title = phrase first, then the product name without dimensions (owner 28/12/2026).
Meta's "More From" grid shows the catalog title, never the ad headline. Model codes stay (D120, Magnistretch 10, 6φωτο 548, 070/2)."""
import re
N = r'\d+(?:[.,]\d+)?'
DIM = re.compile(
    rf'(?<![\w.,/-])(?:{N}\s?[ΥYΦ]?\s?[xXχΧ×*]\s?)+{N}\s?[ΥYΦ]?(?:\s?[xXχΧ×*])?(?:\s?(?:cm|εκ\.?))?(?!\w)'  # 120x80, 180×102Y×220, 34x9x43,50
    rf'|(?<![\w.,/-]){N}\s?Φ(?:\s?[xXχΧ×*]\s?{N}\s?[ΥYΦ]?)?(?!\w)')                                        # 95Φ, 90Φx45Y
def short_name(t):
    s = re.sub(r'(?<=\d)/(?=\d+\*\d)', ' ', t)  # Taso 3/45*52 = model 3, size 45*52
    s = DIM.sub(' ', s)
    s = re.sub(r'\s*[,/|–-]\s*(?=$|[,/|])', ' ', s)
    s = re.sub(r'\s+([,.])', r'\1', s)
    return re.sub(r'\s+', ' ', s).strip(' ,/|-–') or t
def catalog_title(line, live_title):
    return f'{line} {short_name(live_title)}'
if __name__ == '__main__':
    for a, b in {'Κρεβάτι Angel 185×249': 'Κρεβάτι Angel', 'D120 Καθρέπτης Τοίχου 158×83': 'D120 Καθρέπτης Τοίχου', 'Magnistretch 10': 'Magnistretch 10',
                 'Σκαμπό Lorentzo 82x42x43 με Αποθηκευτικό Χώρο': 'Σκαμπό Lorentzo με Αποθηκευτικό Χώρο', 'Φωτιστικό Κρεμαστό 070/2': 'Φωτιστικό Κρεμαστό 070/2',
                 'Βοηθητικό Τραπεζάκι σαλονιού Taso 3/45*52': 'Βοηθητικό Τραπεζάκι σαλονιού Taso 3', 'Καθρέπτης Tokyo 160×90 / 180x90': 'Καθρέπτης Tokyo',
                 'Κρεβάτι Box 180×102Y×220': 'Κρεβάτι Box', 'Σαλόνι 3θέσιος+2θέσιος Nikoletta 220x93, 170x93': 'Σαλόνι 3θέσιος+2θέσιος Nikoletta'}.items():
        assert short_name(a) == b, (a, short_name(a))
    print('ok')
