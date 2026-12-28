# Hackathon Hunters Bot — Setup Guide

This bot wakes up **3 times a day (8 AM, 2 PM, 8 PM IST)**, collects hackathons from
**Unstop, Devpost, Devfolio and Knowafest**, keeps **Tamil Nadu + online** ones, and posts
new ones (with poster, deadline, prize and link) to your Discord server. Then it turns off.
It runs free on GitHub Actions. No server, no card, no renewals.

You only need to do the parts that need your own accounts. Total time: about 20 minutes.

---

## Part 1 — Discord server (about 10 min)

### 1. Create the channels
| Channel | Who can see it | What goes there |
|---|---|---|
| `#tn-hackathons` | Everyone (read-only) | Hackathons in Tamil Nadu |
| `#online-hackathons` | Everyone (read-only) | Online hackathons |
| `#submit-hackathon` | Everyone | Members post hackathons they find on Instagram/WhatsApp |
| `#bot-alerts` | Only you / admins | The bot tells you here if a website stops working |

To make a channel read-only: **Edit Channel → Permissions → @everyone → Send Messages ✗**.

### 2. Create the ping roles
**Server Settings → Roles → Create Role**, make two roles:
- `TN Hackathons`
- `Online Hackathons`

For **each** role, turn ON **"Allow anyone to @mention this role"**. Without this, the bot's
ping won't notify anyone.

### 3. Copy the role IDs
1. **User Settings → Advanced → Developer Mode → ON**.
2. **Server Settings → Roles**, right-click `TN Hackathons` → **Copy Role ID**. Save it somewhere.
3. Do the same for `Online Hackathons`.

### 4. Create the webhooks (this is the "bot")
Do this **3 times**: in `#tn-hackathons`, `#online-hackathons` and `#bot-alerts`.
1. **Edit Channel → Integrations → Webhooks → New Webhook**.
2. Name: `Hackathon Hunters`
3. Click the picture and upload **assets/HH_bot_avatar.png**.
4. **Copy Webhook URL** and save it.

> 🔐 A webhook URL works like a password: anyone who has it can post in that channel.
> Never share it, never put it in code or in a chat. If one leaks, delete that webhook and make a new one.

### 5. Let members pick their roles (optional, with Carl-bot)
On the Carl-bot dashboard (carl.gg) → your server → **Reaction Roles** → make a message in
`#roles` with:
- 📍 → `TN Hackathons`
- 🌐 → `Online Hackathons`

Then only people who want alerts get pinged.

### 6. Server banner (optional)
**Server Settings → Server Profile → Banner** → upload **assets/HH_server_banner.png**.
(Discord only allows a server banner after **Boost Level 2**. Without boosts, post the banner
as the first message in `#tn-hackathons` or use it in your welcome channel.)

---

## Part 2 — GitHub (about 10 min)

### 1. Create the repo
1. github.com → **New repository**
2. Name: `hackathon-hunters-bot`
3. **Private** is fine (the free plan's Actions minutes are more than enough for this bot).
4. Create it **without** a README.

### 2. Upload the files
**Easy way (browser):** on the new repo page → **uploading an existing file** → drag in
everything from the `hackathon-hunters-bot` folder, **including the `.github` folder** →
**Commit changes**.

Check that `.github/workflows/hackathons.yml` is there. If the `.github` folder didn't
upload (some computers hide folders starting with a dot), use the terminal way below.

**Terminal way:** see "Terminal commands, explained" at the end.

### 3. Add the secrets
Repo → **Settings → Secrets and variables → Actions → New repository secret**. Add these 5:

| Name | Value |
|---|---|
| `WEBHOOK_TN` | webhook URL of `#tn-hackathons` |
| `WEBHOOK_ONLINE` | webhook URL of `#online-hackathons` |
| `WEBHOOK_ALERTS` | webhook URL of `#bot-alerts` |
| `ROLE_TN` | role ID of `TN Hackathons` (just the number) |
| `ROLE_ONLINE` | role ID of `Online Hackathons` (just the number) |

Secrets are hidden: nobody can read them back, not even you, and they never show in logs.

### 4. First run (test)
1. Repo → **Actions** tab → if asked, click **"I understand my workflows, go ahead and enable them"**.
2. Click **Post new hackathons** → **Run workflow** → **Run workflow**.
3. Wait about 1–2 minutes. A green ✓ means it worked. Check your Discord channels.
4. Click the run → **Collect and post hackathons** to see the log, for example:
   ```
   [bot] Unstop: 72 events
   [bot] Devpost: 27 events
   [bot] Knowafest: 4 events
   [bot] new to post: 15
   ```

From now on it runs by itself 3 times a day.

---

## How it behaves
- **Max 10 Tamil Nadu + 10 online posts per run**, so the first run doesn't flood the channels. The rest come in the next runs.
- **No duplicates:** `posted.json` remembers what was posted. The bot updates it itself after every run.
- **Closed registrations are skipped.**
- **If a website changes** and stops working, the bot posts **once a day** in `#bot-alerts` saying
  which site failed. The other sites keep working.
- **Devfolio** uses an unofficial feed. If you see "Devfolio failed" in alerts, that source is
  blocked for now. Everything else still runs.

## Changing things
| Want to… | Change |
|---|---|
| Different times | `cron` line in `.github/workflows/hackathons.yml` (UTC = IST − 5:30) |
| More/fewer posts per run | `MAX_TN_PER_RUN` and `MAX_ONLINE_PER_RUN` in `bot.py` |
| Add a city or college | `TN_WORDS` list in `bot.py` |

> GitHub pauses scheduled workflows in repos with **no activity for 60 days**. The bot's own
> `posted.json` updates count as activity, so normally it keeps running. If you ever see
> "workflow disabled" in the Actions tab, just click **Enable workflow**.

---

## Terminal commands, explained

Run these in the folder that contains `bot.py`.

```bash
git init
```
Turns this folder into a git repository (creates a hidden `.git` folder that tracks changes).
Output: `Initialized empty Git repository in .../.git/`

```bash
git add .
```
Stages **all** files in this folder (the `.` means "everything here") for the next commit.
No output means it worked.

```bash
git commit -m "Hackathon Hunters bot"
```
Saves a snapshot of the staged files with the message in quotes.
Output lists the files, e.g. `6 files changed, 520 insertions(+)`.

```bash
git branch -M main
```
Names your branch `main` (`-M` renames it even if it was called `master`). No output.

```bash
git remote add origin https://github.com/Amulpappu/hackathon-hunters-bot.git
```
Tells git where your GitHub repo is. `origin` is just the nickname for that address. No output.

```bash
git push -u origin main
```
Uploads your commits to GitHub. `-u` remembers `origin main`, so next time you can just type
`git push`. Output ends with `branch 'main' set up to track 'origin/main'`.
(If it asks for a password, use a **GitHub personal access token**, not your account password.)

### Before you start working on it again (every time)
```bash
git pull --ff-only origin main
```
Downloads the newest version from GitHub, including the `posted.json` the bot updates after
every run. `--ff-only` means "only update if it's a clean step forward". If your copy has
changes that clash, git stops and tells you, instead of mixing things up.
Output: `Already up to date.` or a list of updated files.

### Test without posting to Discord
```bash
pip install -r requirements.txt
DRY_RUN=1 python bot.py
```
`pip install -r requirements.txt` installs the two libraries the bot needs (`requests` to
download pages, `beautifulsoup4` to read HTML). `DRY_RUN=1` tells the bot to **print** the
messages instead of posting them. On Windows PowerShell use: `$env:DRY_RUN=1; python bot.py`
