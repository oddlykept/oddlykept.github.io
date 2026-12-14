# Oddly Kept (`@oddlykept`) — Vetted Everyday Objects Archive

Static GitHub Pages lookbook and public `/assets/pins/` image host for **Oddly Kept**.

## Structure

- `index.html` — Static lookbook displaying 10 curated Day 1 items across 3 editorial pillars (`Desk & Light`, `Carry & Watch`, `Home Café & Craft`) with upfront `#Ad` disclosures, `(paid link)` labels, and the Amazon Associate footer attribution.
- `styles.css` — 5-token visual system (`#121212`, `#F4F1EA`, `#1E1E1E`, `#C85A32`, `#EAE5DC` / `#7A7670`) with `Space Grotesk` + `JetBrains Mono`.
- `app.js` — Client-side pillar/bracket/text filtering and one-click anchor URL copying (`#desk-mat`, `#wipro-garnet-lamp`, etc.).
- `products.json` — Master 15-item Week 1 Vault manifest ready for the Sunday Pin/Reel automation pipeline.
- `assets/pins/` — Destination folder for `1000×1500` `.png`/`.jpg` Pin images so Pinterest CSV bulk uploads have direct public image URLs.

## Publishing to GitHub Pages (Step 1)

1. Create a **public** repository on GitHub named `<your-github-username>.github.io` (do **not** include `amazon`, `amzn`, or `nisha` in the repo/username).
2. From this folder, push to `main`:
   ```bash
   git remote add origin https://github.com/<your-github-username>/<your-github-username>.github.io.git
   git push -u origin main
   ```
3. In GitHub → **Settings → Pages**, confirm Source is **Deploy from a branch** (`main` / `/ (root)`). Your site will be live at `https://<your-github-username>.github.io/`.

## Next Phases Checklist

- **Phase 2 (Pinterest Business Claim):** Paste your `<meta name="p:domain_verify" content="..."/>` token into `index.html` line 7, push to `main`, and click **Verify** in Pinterest.
- **Phase 4 (Amazon Associates):** Verify every `verify_live` ASIN on `amazon.in` (≥4.2★, ≥100 ratings, ₹499–₹2,500, eligible browse node), generate official SiteStripe links, and replace the search URLs in `index.html` and `products.json`.
