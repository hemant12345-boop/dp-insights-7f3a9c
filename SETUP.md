# Bailey dashboard — setup

A static dashboard on GitHub Pages. Stats refresh themselves twice a day.
Zero cost: GitHub Pages + GitHub Actions + Google Apps Script, all free tier.

---

## Step 1 — Put it on GitHub (5 min)

1. New repo on github.com. **Public** (free Pages needs public).
   Give it a random-ish name so the URL isn't guessable, e.g. `dp-insights-7f3a9c`.
2. Upload everything in this folder, keeping the structure:

   ```
   index.html
   data.json
   accounts.json
   SETUP.md
   scripts/fetch_stats.py
   .github/workflows/refresh.yml
   apps-script/notes.gs
   ```

3. **Settings → Pages** → Source: `Deploy from a branch` → Branch `main`, folder `/ (root)` → Save.
4. **Settings → Actions → General** → scroll to *Workflow permissions* → pick
   **Read and write permissions** → Save. (Without this the bot can't commit `data.json`.)

Your link: `https://<username>.github.io/<repo-name>/`

The site works right now — the cards just say "not connected yet" until you do Step 2.

---

## Step 2 — YouTube stats (10 min)

1. console.cloud.google.com → new project → **APIs & Services → Library** →
   enable **YouTube Data API v3**.
2. **Credentials → Create credentials → API key.** Copy it.
3. In your repo: **Settings → Secrets and variables → Actions → New repository secret**
   - Name: `YT_API_KEY`
   - Value: the key
4. Get each channel's ID: log into that channel → youtube.com/account_advanced → copy the `UC…` id.
5. Paste them into `accounts.json` under `youtube`.

Free quota is 10,000 units/day. This uses about 40. You will never hit it.

---

## Step 3 — Instagram stats (30 min, do once)

Your pages are already Professional accounts, which is all that's needed —
**no Facebook Page required.** You're using *Instagram API with Instagram Login*.

1. developers.facebook.com → **My Apps → Create App** → type **Business**.
2. In the app, add the **Instagram** product → **API setup with Instagram login**.
3. Under *Business login settings*, add an OAuth redirect URI (your Pages URL is fine).
4. Add each of the 5 Instagram accounts as an **Instagram Tester**
   (app → Roles), then accept the invite inside each IG account
   (Settings → Apps and websites → Tester invites).
5. For each account, run the login flow and exchange for a **long-lived token**
   (the app's *Generate token* button gives you one directly).
6. Add each token as a repo secret, matching `token_secret` in `accounts.json`:

   | Page | Secret name |
   |---|---|
   | @baileyvann.ai | `IG_TOKEN_AI` |
   | @baileyvann.income | `IG_TOKEN_INCOME` |
   | @baileyvann.tips | `IG_TOKEN_TIPS` |
   | @bailey.sellwithai | `IG_TOKEN_SELLWITHAI` |
   | @learnwithbaileyvann | `IG_TOKEN_LEARN` |

**Tokens last 60 days.** The dashboard warns you at `?h=1` when one has under
10 days left — regenerate it and update the secret. About 6 times a year.

Until a token exists, that card shows `manual_followers` from `accounts.json`,
so you can still type numbers in by hand.

---

## Step 4 — The notes box (10 min)

1. Go to **sheets.new**, name it `Bailey dashboard notes`.
2. Row 1 headers, exactly: `ts` `author` `text` `done`
3. Copy the sheet id from the URL (the part between `/d/` and `/edit`).
4. **Extensions → Apps Script.** Delete what's there, paste in `apps-script/notes.gs`,
   put your sheet id in `SHEET_ID`, Save.
5. **Deploy → New deployment → Web app**
   - Execute as: **Me**
   - Who has access: **Anyone**
   - Deploy, authorise, copy the `/exec` URL.
6. Paste that URL into `index.html` at the top of the script block (`NOTES_URL`).

Notes clear themselves after 12 hours, so it stays a short list, not an inbox.

> Edited the script later? **Deploy → Manage deployments → edit → New version.**
> A new deployment makes a new URL.

---

## Day-to-day

- **Your admin view:** add `?h=1` to the URL. That's the only way to post in the
  "From Hemant" box and to see token warnings. Send Bailey the plain URL.
- **Refresh now instead of waiting:** repo → Actions → *Refresh stats* → Run workflow.
- **Change the schedule:** the cron in `.github/workflows/refresh.yml`.
  Currently `0 */12 * * *` = 5:30 AM and 5:30 PM IST.
- **Add or rename a page:** edit `accounts.json`. Nothing else to touch.

## Worth knowing

- The repo is public, so `data.json` is readable by anyone with the link.
  Follower counts are public anyway; views and reach are not. If that ever
  matters, tell me and I'll add a passphrase gate.
- Actions pauses the cron on repos with no commits for 60 days. The bot's own
  commits count, so this won't happen while stats are flowing.
