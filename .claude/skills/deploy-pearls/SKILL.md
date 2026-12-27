---
name: deploy-pearls
description: Deploy the latest endourology-pearls-gh-pages.zip to the Endourology Pearls GitHub Pages site. Use when Abdullah says "deploy latest pearls zip" or gives a new endourology-pearls-gh-pages.zip.
---

# Deploy latest Endourology Pearls zip

Repo: `Aimohz/endourology-pearls`. Pages publishes from branch `main`, folder `/` (root).
Live URL: https://aimohz.github.io/endourology-pearls/

## 1. Get the newest zip
Check both sources and use whichever copy of `endourology-pearls-gh-pages.zip` is newest:
- Google Drive folder `1S18AuMIx9LGIvwXdGn6Q-7BmIY8oN4nK` — search
  `parentId = '1S18AuMIx9LGIvwXdGn6Q-7BmIY8oN4nK' and title contains 'endourology-pearls-gh-pages'`,
  `orderBy: modifiedTime desc`; download the first result. (Older copies share the same name — always take the newest.)
- `Downloads` on Abdullah's Windows PC (if a device folder is connected) — stage the file.
Tell him which copy (source + date) you used. Copy it into a fresh empty folder before use.

**Also check for loose day files.** New lessons are sometimes uploaded to the same Drive folder as single
`dayNN.html` files with no new zip. Search the folder for `title contains 'day' and mimeType = 'text/html'`
and compare with the highest day in the zip. For any newer `dayNN.html`: deploy the zip first, then copy
those files into the repo root and add a PEARLS entry for each at the top of `index.html`'s list
(id, badge, date, category, readTime, figures, url, title, summary). Take the date, title, read time and
figure count from the **Endourology Pearls Index** sheet in that folder; take the summary from the page's
own subtitle and headings; reuse an existing category name. Update the hardcoded counts
(`count-label`, `0 / N Read`), check that every entry's file exists, and commit
`Update Endourology Pearls through Day NN`.

## 2. Make sure the repo is current
Clone or reuse the checkout, then the script runs `git pull --ff-only` itself.

## 3. Dry run, then commit
```bash
python3 -I scripts/deploy_pearls.py /path/to/endourology-pearls-gh-pages.zip            # dry run
python3 -I scripts/deploy_pearls.py /path/to/endourology-pearls-gh-pages.zip --commit   # commit
```
The script: detects the Pages source (stops if a `gh-pages` branch or `docs/` folder makes it ambiguous),
pulls, rejects zips that aren't flat or contain unexpected files, extracts over the root, verifies every
`dayXX.html` referenced in `index.html` exists and `.nojekyll` is present, checks `git status` holds only
expected files, and commits `Update Endourology Pearls through Day XX`.
If it stops with an ERROR, report the message and do not work around it.

## 4. Push
`git push origin main` (with `-c push.negotiate=true` from a shallow clone). Saying "deploy latest pearls zip"
is approval to push.

## 5. Reply with
- Commit hash (short + full)
- Newly added `dayXX.html` files, and updated ones
- Live URL https://aimohz.github.io/endourology-pearls/ (note the Pages rebuild takes ~1–2 min; optionally
  WebFetch it to confirm the newest day appears)
