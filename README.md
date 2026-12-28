# JT Home Design: Meta catalog product cards

Handover document for the developer maintaining the JT Home Design website and product feed.

## 1. Purpose

Meta catalog ads (Advantage+ catalog / DPA) render product images inside square cards. In Instagram and Facebook Stories they appear as a grid. The website's product photos are mostly landscape (3:2), so each card showed a small photo with large white bands above and below, and no product information.

This project replaces each product's main catalog image **in Meta only** with a square card (1080×1080) that keeps the original photo uncropped and uses the bands for:

- the product name (top band),
- a USP badge, only when the product description states that feature,
- dimensions taken from the product title, when present,
- the store phone number with the phone icon used in the newsletters.

No price is shown on the card, because a static image cannot follow price changes.

Nothing changes on the website, in WooCommerce, or in the wpwoof feed (`facebook.xml`). Product data (titles, prices, stock, links, exclusions) keeps coming exclusively from the existing feed.

## 2. How it works

```
jthomedesign.gr (WooCommerce + wpwoof)
   └─ facebook.xml ──────────────► Meta primary feed "NO ORION FEED" (unchanged, REPLACE every 3h)
                                        ▲
GitHub repo ksofronis/jt-meta-cards     │ supplementary feed overrides image_link only
   ├─ item/<g:id>.jpg  (cards)          │
   ├─ manifest_items.json               │
   └─ feed/supplementary.csv ───────────┘ Meta supplementary feed (hourly, :06)
        ▲
   GitHub Action "meta-feed" (hourly, :35) rebuilds supplementary.csv
```

1. Cards are generated once per product and published on GitHub Pages at `https://ksofronis.github.io/jt-meta-cards/item/<g:id>.jpg`.
2. `manifest_items.json` records, for every card, the original `image_link` and `title` it was built from.
3. Every hour a GitHub Action downloads the live wpwoof feed and writes `feed/supplementary.csv` with two columns, `id` and `image_link`. A product is included only when its current photo **and** title in the live feed still match the manifest. Otherwise it is left out and Meta keeps the original photo.
4. A Meta **supplementary feed** reads that CSV hourly and overrides `image_link` for the listed products. A supplementary feed cannot add or delete products; it only updates fields of products that already exist in the primary feed.

## 3. Repository contents

| Path | Role |
|---|---|
| `item/<g:id>.jpg` | One card per product (1,884 at build time). This is what Meta uses. |
| `manifest_items.json` | `{ "<g:id>": { "image": "<original image_link>", "title": "<original title>" } }` |
| `supp_order.txt` | Rollout order of product IDs. |
| `supp_count.txt` | How many IDs from `supp_order.txt` are currently included. The Action raises it by 300 per run until it covers all products. |
| `supp_build.py` | Builds `feed/supplementary.csv` from the live feed, manifest and count. |
| `feed/supplementary.csv` | File read by the Meta supplementary feed. |
| `.github/workflows/feed.yml` | Hourly job (minute 35): runs `feed_rewrite.py`, increments `supp_count.txt`, runs `supp_build.py`, commits changes. |
| `feed_rewrite.py`, `feed/facebook.xml` | Full copy of the wpwoof feed with card image links. Built hourly but **not used by Meta**. Kept as a fallback option only. |
| `generator/make_cards.py` | Card renderer (single source of the design and badge rules). |
| `generator/build_per_item.py` | Builds a card for every product in a feed file and writes `manifest_items.json`. |
| `generator/icon-phone-hi.png` | Phone icon (Tabler "phone" outline, same as the newsletters), colour #7A6645. |
| `cards/`, `u/` | Removed 19/10/2026 (pilot builds, never referenced by either feed; 243 MB freed for v9 under the 1 GB Pages limit). Still in git history. |
| `docs/` | Before/after illustration. |

## 4. Card design

- Canvas 1080×1080, white background.
- Top band 170 px: product name, Arial Bold, starting at 64 px and shrinking to fit (minimum 40 px). When the name is too long and contains " με ", the text after " με " is dropped (e.g. "Σαλόνι γωνία - κρεβάτι Nisos με αποθηκευτικό χώρο" becomes "Σαλόνι γωνία - κρεβάτι Nisos").
- Middle area: the original photo, never cropped, scaled to fit 1040×740 and centred. White borders already present in packshots are trimmed first. Transparent PNGs are flattened on white.
- Bottom band 170 px:
  - dimensions line (Arial, 44 px, colour #6E6458) when the title contains dimensions, e.g. `260x85x200` becomes `260×85×200 εκ.`; several sets are joined with commas;
  - phone line: icon plus `210 247 6585` (Arial Bold, 42 px, #222222).
- Badge: rounded pill at the top-left of the photo area, fill #6E6458, white Arial Bold 38 px.
- Output JPEG, quality 88.

The dimensions are removed from the name shown in the top band and shown only in the bottom band.

## 5. Badge rules

Badges are assigned from the feed's own text (title + description + product_type, lower-cased). The first matching rule wins; no match means no badge. Rules are deliberately strict so that the badge never claims something the description does not state.

| Badge | Matches (regex) |
|---|---|
| Γίνεται κρεβάτι | `μετατρέπεται σε κρεβάτι`, `γίνεται κρεβάτι`, `γωνία - κρεβάτι`, category `καναπέδες κρεβάτια` |
| Με αποθηκευτικό χώρο | `με αποθηκευτικό χώρο` |
| Ανοιγόμενο | title contains `τραπέζι` and description contains `ανοιγόμεν`, `επεκτειν` or `επιπλέον χώρο όποτε` |
| Στα μέτρα σας | `αλλαγής των (εργοστασιακών) διαστάσ`, `υφάσματος και διαστάσεων`, `στις διαστάσεις που επιθυμείτε` |
| Αδιάβροχο ύφασμα | `αδιάβροχ` followed within 25 characters by `ύφασμ` |
| Ελληνική κατασκευή | `ελληνικής κατασκευής` |
| Ξύλο δρυς | `από ξύλο δρυς`, `σε συνδυασμό με ξύλο δρυς`, `κατασκευ... από ξύλο δρυς` (wording about oak as a colour option does not qualify) |
| Best Seller | product_type contains `best sellers` |

## 6. Regenerating or adding cards

Requirements: Python 3 with Pillow. The renderer currently points to macOS Arial font paths (`/System/Library/Fonts/Supplemental/Arial*.ttf`). To run on Linux, change `FB` and `F` in `make_cards.py` to an available font with Greek support (e.g. Noto Sans); the look will differ slightly.

```bash
curl -sL -o feed.xml https://jthomedesign.gr/wp-content/uploads/wpwoof-feed/xml/facebook.xml
cd generator
FEED=../feed.xml python3 build_per_item.py      # writes cards_item/<id>.jpg and manifest_items.json
```

`build_per_item.py` skips cards that already exist. To rebuild a product (for example after a new photo or a renamed title), delete its file first. Then copy the new cards to `item/`, copy `manifest_items.json` to the repo root, and push. The next hourly run includes those products.

New products are **not** generated automatically. Until a card and manifest entry exist for them, they keep their original photo in Meta.

## 7. Safety design

- **Supplementary, not replacement.** The primary feed stays the source of every product. The supplementary file only overrides `image_link` and cannot create or delete products.
- **Match check.** A card is used only while the live photo and title equal those recorded in the manifest. Any change on the website automatically returns that product to its original photo.
- **Gradual rollout.** 300 more products per hour. A product whose image changes is temporarily `not_eligible` in Meta until Meta downloads the new image (observed: up to about 6 hours), so batching limits how much of the catalog is waiting at any moment.
- **Hosting.** Cards are served by GitHub Pages. If the repository is deleted or Pages stops serving, Meta cannot download the images and the affected products become ineligible. The repository must stay public and active.

## 8. Rollback

Any one of these returns all products to their original photos at the next Meta fetch:

1. Set `supp_count.txt` to `0` and push. The next run writes an empty supplementary file. Also disable the workflow, or it will increase the count again.
2. Delete the supplementary feed in Commerce Manager (Catalog → Data sources).

## 9. Meta configuration reference

| Item | ID / value |
|---|---|
| Catalog | `274689966805371` (JT Home Design - Official) |
| Primary feed | `1515676969568146` "NO ORION FEED", wpwoof URL, REPLACE every 3 hours |
| Supplementary feed | `993400956467226`, URL `https://ksofronis.github.io/jt-meta-cards/feed/supplementary.csv`, hourly |
| Feed rule: image pilot | `1612174003251775`, value_mapping on `image_link`, 20 pilot products. Can be deleted once the supplementary feed covers them. |
| Feed rule: brand | `1612189143250261`, fallback rule, `brand = "JT Home Design"` when empty. Fixes Meta's "missing brand/GTIN/MPN" error. Keep. |

## 10. Known limitations

- Meta's source prioritisation blocks the supplementary image for some products (warning "Some information in this feed couldn't be applied"; seen on 6 of 20 in the test). Those products keep their original photo.
- Some products share one photo with a different product on the website (e.g. "Καθρέπτης Napoli" uses the bedroom set photo). Each card shows the correct product name, but the photo is the one the website uses.
- Value-mapping feed rules are limited by Meta to about 20 entries, and regex feed rules sent through the API were not applied. That is why the supplementary feed is used.
- Pre-existing catalog diagnostics not related to images: 13 product IDs conflicting with group IDs, 2 products with empty price, products hidden from Shops. These come from the website data.

## 11. Automatic cards for new and changed products (added 10/10/2026)

Every hourly run of `meta-feed` now also runs `auto_cards.py` before `supp_build.py`:

- A product gets a new card when it is not in `manifest_items.json` (new product) or when its live photo or title differs from the one its card was built from (changed product). Maximum 60 per run.
- Cards use the same renderer and rules (`generator/make_cards.py`). On GitHub's Linux runner the font is Liberation Sans, which has the same letter widths as Arial; the visual difference is negligible.
- Each card is saved as `auto/<g:id>-<hash>.jpg` (the hash changes when the photo or title changes, so Meta downloads the new version) and recorded in `auto_manifest.json`.
- `supp_build.py` uses the automatic card only while it matches the live feed, so a later change on the website again falls back to the original photo until the next run makes a new card.
- A product that receives its first card, or a new one, is temporarily not eligible for catalog ads until Meta downloads the image (typically a few hours).
- The workflow now re-triggers itself permanently (about every 56 minutes), because GitHub's scheduled trigger is unreliable on this repository.

## 12. v9: instalments pill, cream backdrop, cards 2/3 and videos (added 19/10/2026)

- **Switch:** `v9.txt` = `on`. Rollback: empty the file. `v7_cards.py` then rebuilds every card back to v7/v8 (60 per run) and `supp_build.py` stops sending extras.
- **Card 1 (all products, `v7/`):** instalment pill on the photo, same split as the site: up to EUR 1,000 `TBI · 6 άτοκες δόσεις` (all products since 28/12/2026, before that `Klarna · 3 άτοκες δόσεις`), up to EUR 10,000 `TBI · Έως 60 δόσεις`, none above. No monthly amount. White-background shots sit on a cream panel. The pill label is part of the file hash, so a card rebuilds when a price crosses EUR 1,000.
- **Extras (top products only, `v9x/`, `v9_extras.py`, `generator/make_v9x.py`):** `v9_top.txt` lists 200 ids (top by catalog-ad impressions, last 28 days to 19/10, plus Meta's top-48 by product views). Per product: card 2 colour range (only with swatches), card 3 dimensions + `Αχαρνές · Πανελλαδικά` + phone, video 9:16 and 1:1 (6 s, 60 fps, H.264 CRF 26). About 1.2 MB per product.
- **Feed:** `supplementary.csv` gains `additional_image_link` (cards 2/3 first, then the product's own site gallery, max 20; every row repeats its site gallery so nothing is blanked), `video[0].url` (9:16) and `video[1].url` (1:1). Extras are sent only while `v9x_manifest.json` matches the live photo, title, crop and price band.
- **Size budget:** GitHub Pages publishes at most 1 GB. Site after v9 is about 0.9 GB. Products dropped from `v9_top.txt` have their extras deleted on the next run. Do not grow the top list without checking the site size.
- **CI cost:** max 3 products' extras per hourly run (`V9X_MAX`); the step is non-blocking.

## 13. Extras for all products on Cloudflare R2 + review sheet (added 20/10/2026)

- **Hosting:** videos and cards 2/3 for every product live in Cloudflare R2 (account Ks.clientele, bucket `jt-meta-media`, public URL in `r2_public.txt`). Free tier 10 GB; about 1.9 GB used. Main cards (`v7/`) stay on GitHub Pages.
- **Switches:** `v9_all.txt` = `on` covers all products (needs the 4 R2 secrets); empty = back to `v9_top.txt`. `v9.txt` empty turns all v9 extras off.
- **Hourly job:** `v9_extras.py` builds up to 10 new or changed products per run, uploads them to R2 and deletes their old objects; nothing large is committed to git (`v9x/` is ignored). `v9x_manifest.json` records each product's files and `r2: true`.
- **Secrets (GitHub → Settings → Secrets → Actions):** `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_ENDPOINT`, `R2_BUCKET`. Token: R2 → Manage API tokens → `jt-meta-cards` (Object Read & Write on `jt-meta-media`). Rotate there; update the secrets.
- **Review sheet:** `review_sheet.py` runs every hour and publishes `review/index.html` and `review/latest.jpg` (new and changed cards, newest first, with flags). Open https://ksofronis.github.io/jt-meta-cards/review/index.html.
- **Card names:** leading model codes are dropped ("M30 Καθρέπτης" becomes "Καθρέπτης"); numbers under 100 are quantities and stay.
- **Chain safety:** the `next` job runs even when a run fails, so one site timeout no longer stops the hourly chain.
- **Note:** `r2.dev` URLs are rate-limited by Cloudflare; a custom domain on the bucket is the production-grade upgrade.

## TBI 6 on every product up to EUR 1,000 (owner 28/12/2026)
Every card and both videos of every product up to EUR 1,000 show "TBI 6 άτοκες δόσεις" (number-led style A20), whatever test list the product is in; new products get it by themselves. Reason (owner): the TBI offer is better than Klarna 3. The site has shown the same rule since 21/12. Changed that day: 813 products (391 control half, 420 direction A, 2 v12).
- The rule is one line in `finance_line` (`generator/make_v7.py`). Undo: `tbi = bool(iid and tbi_on(iid))`, then the cards rebuild (60 per hourly run) and `videos-bulk` rebuilds the videos.
- The TBI test below ended on 28/12/2026 for products up to EUR 1,000: no control half is left there. It goes on only for EUR 1,000-10,000.
- Direction A and v12 tests: both halves changed on 28/12/2026. Read them with that date as a break, as with 27/12.
- `finance_line(..., tbi=False)` must keep returning the Klarna pill: `supp_build.py` uses it to keep an old video live until its new one is uploaded.

## TBI number-led instalments test (owner 21/12/2026, mocks A20 + B21)
Treated half (`tbi_ids.txt`, 662 ids) shows a "TBI" chip + big number: "6 άτοκες δόσεις" up to EUR 1,000, "12 άτοκες | έως 60 δόσεις" for EUR 1,000-10,000. Control half (`tbi_holdout.txt`, 660, record only) keeps Klarna 3 / TBI Έως 60. Split: band x family x 30 d impressions, seed 20263067, excludes direction A and v12 ids (`meta-cards/qc/2026-12-21/tbi-pills/test/split.py`). Analyse only ids in the two lists: treated vs control in the same days, per band (both halves face the same season, budgets and auctions). Do not use Black Friday (to 10/12) as a baseline (owner 21/12). Second view: the 7 days before the push (14-20/12) as each half's own baseline, before vs after per half and the difference between halves.
Rollback: empty `tbi_ids.txt`. Cards revert in ~13 runs; videos of the other arm stay published until each rebuild (supp_build x_ok accepts both arms). V9X_MAX is 40 during the rollover; set back to 10 once all treated videos are rebuilt.

## Bottom-left line (owner 27/12/2026)
The spot left of the phone pill shows one approved fact per product: `bottom_left.json` = {id: {title, icon, l1, l2}}, drawn by `generator/bottom_left.py` on the main card and both videos. 1,089 products: 691 cards that had an empty spot, 398 that showed the size (owner: benefit only, the size line is gone there; it stays in the ad title).
- A line is used only while the live title equals the stored title; otherwise the card falls back to the plain size.
- Every fact is stated on the product's own page. A new line needs the same check (source text + numbers) and a look at the card.
- Nine chairs and stools show the size only until the shop confirms the seat height: 51749, 89439, 59235, 81246, 85593, 81245, 56504, 80492, 80480.
- **Running tests:** the TBI wording test and the extra-facts test (A1) got this change on both halves on 27/12/2026. Read them with that date as a break.
- **Bulk videos:** workflow `videos-bulk` (started by hand) rebuilds every outdated video in 12 parallel parts and publishes them in one commit; old videos stay live until then, and their files stay in the bucket after it (27/12: except 21 products whose old videos the hourly job removed while it helped with the rebuild: 30645, 33060, 44268, 44305, 45307, 47305, 47317, 51749, 52935, 59152, 80324, 85678, 88646, 88872, 89139, 89162, 9017, 90855, 90882, 90987, 9486). `v9x_merge.py --drop` can remove them later, on the owner's yes. The hourly job is untouched.
- **Rollback:** replace `bottom_left.json` with `{}` and run `meta-feed` with a higher `V7_MAX`; videos follow through `videos-bulk`.
