---
trigger: always_on
---

# Oddly Kept — Design Taste & Editorial Standards

## 1. Visual Thesis & Anti-Slop Rules
- **Kind:** `product` / curated editorial catalog (`site-kind: other`). Every visual decision must feel like an independent physical objects journal and industrial-design shop (think Kinfolk, Aesop, Dieter Rams, DailyObjects, Teenage Engineering) — **never** a SaaS dashboard, developer docs template, or generic AI card grid.
- **Zero Cartoon SVG Placeholders:** Never draw geometric wireframe SVGs inside cards as product stand-ins. Use real photographs (verified product shots or curated studio photography via `photos.mjs` / Nano Banana `image-generator` clearly tracked until replaced by live ASIN photography).
- **Kill Template Chrome:**
  - Do **not** spam tracked-out ALL-CAPS monospace eyebrow labels (`CAT NO. 01 // ...`) above every heading.
  - Do **not** stamp numbered sequence markers (`01`, `02`, `03`) onto items that are not a sequential process.
  - Do **not** chop every item into identical rounded dark boxes with grey borders. Vary composition, scale, whitespace, and contrast (`#F4F1EA` warm paper daylight gallery balanced against deep `#141413` ink & `#1C1B19` slate surfaces, with `#B84A27` burnt terracotta / `#C85A32` restraint).
  - Do **not** use violet/lavender gradients, glassmorphism blur, neon glows, or generic middle-dot (`A · B · C`) tag soup.
- **Typography & Copy:**
  - Use intentional editorial typography (distinct display serif/grotesk voice paired with clean humanist sans — avoid generic Inter/Arial defaults; reserve monospace strictly for genuine technical measurements like `85 × 45 cm · 1.2 L`).
  - Plain, tactile, conversational human copy in sentence case. One sentence that makes you want to hold the object — no marketing fluff ("elevate your setup", "revolutionize", "curated excellence").

## 2. Brand & Affiliate Compliance (Non-Negotiable)
- **Zero `nisha` or Amazon Trademarks:** Never put `nisha`, `amazon`, or `amzn` in handles, titles, domains, or headers.
- **Disclosures:** Upfront `#Ad` disclosure at the top of the page and on every visual Pin/Reel (`0.0s–3.5s`); `(paid link)` beside every outbound Amazon link; `"As an Amazon Associate I earn from qualifying purchases."` in the footer.
- **No Static Prices or Fake Reviews:** Show price brackets (`Under ₹2,000`) and objective material specs only. Never fabricate star ratings or review counts; mark unverified items honestly until live ASIN check.

## 3. Verification Gate
- Before declaring UI work complete, inspect rendered screenshots across desktop (`1440px`) and mobile (`390px`) widths using `design-taste-frontend` scripts (`copy-lint.mjs`, `consistency.mjs`, `check.mjs`, `shoot.mjs`, `gate.mjs`) and visual self-critique.
