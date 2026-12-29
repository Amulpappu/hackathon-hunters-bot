<p align="center"><img src=".github/readme/banner.webp" width="100%" alt="Hackathon Hunters Bot: Tamil Nadu and online hackathons, posted straight to Discord"></p>

Hackathon Hunters Bot is a scheduled Python bot that runs on GitHub Actions three times a day, checks four hackathon platforms for open registrations, filters for Tamil Nadu and online events, and posts formatted embeds directly to Discord through webhooks.

<p align="center"><picture><source media="(max-width: 600px)" srcset=".github/readme/short-phone.webp"><img src=".github/readme/short.webp" width="100%" alt="In short: Students miss Tamil Nadu and online hackathons scattered across different sites. Checks Unstop, Devpost, Devfolio and Knowafest 3 times a day. Routes Tamil Nadu and online events to separate Discord channels. Skips duplicates and closed deadlines, running free on GitHub Actions."></picture></p>

<h3><picture><source media="(max-width: 600px)" srcset=".github/readme/title-1-phone.webp"><img src=".github/readme/title-1.webp" width="100%" alt="Features &amp; Commands"></picture></h3>

#### Features

* **Scheduled serverless runs:** Runs on GitHub Actions (`ubuntu-latest`, Python 3.12) at `30 2,8,14 * * *` UTC (8:00 AM, 2:00 PM, and 8:00 PM IST) with a 10-minute timeout and a concurrency group (`hackathon-bot`) so runs never overlap (`.github/workflows/hackathons.yml`).
* **Tamil Nadu & online filtering:** Matches 47 Tamil Nadu location keywords (`TN_WORDS`) via `is_tn()`, keeps Tamil Nadu and online events, and skips registrations whose deadline has passed (`bot.py`).
* **Duplicate prevention:** Saves posted event IDs and normalized titles in `posted.json` (kept for 150 days) and commits updates back to the repo after each scheduled run (`bot.py`, `.github/workflows/hackathons.yml`).
* **Per-channel flood control:** Caps each run at `MAX_TN_PER_RUN` (default `10`) Tamil Nadu posts and `MAX_ONLINE_PER_RUN` (default `10`) online posts separately; overflow posts in later runs (`bot.py`).
* **Rich Discord embeds:** Posts with source color accents, organizer, mode/location, IST-formatted deadline and dates, prize pool, up to 3 themes, direct registration link, thumbnail, and fetched OpenGraph/Twitter event poster (`og_image()`). Batches up to 10 embeds per message with optional role mentions and HTTP `429` retry handling (`bot.py`).
* **Admin failure alerts & secret redaction:** Alerts `WEBHOOK_ALERTS` at most once per IST day per problem if a source fails, returns 0 events, or Discord posting fails, while stripping any Discord webhook URLs from logs and alerts via `redact()` (`bot.py`).

#### Commands & triggers

This is a **webhook-only scheduled bot**. It does not hold an open Discord gateway connection and has **no Discord slash or prefix commands**.

* **Run locally:** `python bot.py` (`bot.py`)
* **Dry-run test (no Discord post, does not modify `posted.json`):** `DRY_RUN=1 python bot.py` (`bot.py`)
* **Run manually on GitHub:** **Actions → Post new hackathons → Run workflow** (`workflow_dispatch` in `.github/workflows/hackathons.yml`)

<h3><picture><source media="(max-width: 600px)" srcset=".github/readme/title-2-phone.webp"><img src=".github/readme/title-2.webp" width="100%" alt="Sources &amp; Channels"></picture></h3>

| Source | How it is fetched |
|---|---|
| **Unstop** | Public opportunity search API (`from_unstop`) — up to 6 pages × 15 open hackathons; sums cash prizes and skips passed deadlines |
| **Devpost** | Public hackathons API (`from_devpost`) — up to 3 pages of upcoming and open hackathons |
| **Devfolio** | Search API for `application_open` (`from_devfolio`) — up to 40 results; unofficial endpoint that may change |
| **Knowafest** | Scrapes Tamil Nadu events page with BeautifulSoup (`from_knowafest`) — keeps hackathon-type keywords (`HACK_WORDS`) |

HTTP `GET` requests pause 1.0 second between calls with a 25-second timeout (`bot.py`).

#### Discord webhook routes

* **Tamil Nadu events:** Posted to `WEBHOOK_TN` (optional `ROLE_TN` ping)
* **Online events:** Posted to `WEBHOOK_ONLINE`, falling back to `WEBHOOK_TN` if unset (optional `ROLE_ONLINE` ping)
* **Failure alerts:** Posted to `WEBHOOK_ALERTS`

<h3><picture><source media="(max-width: 600px)" srcset=".github/readme/title-3-phone.webp"><img src=".github/readme/title-3.webp" width="100%" alt="For developers"></picture></h3>

<details>
<summary><b>Setup &amp; environment variables</b></summary>

Set these secrets under **Settings → Secrets and variables → Actions** in GitHub (see [`SETUP.md`](SETUP.md) for the full step-by-step Discord and GitHub guide):

| Variable | Purpose | Required |
|---|---|---|
| `WEBHOOK_TN` | Discord webhook URL for Tamil Nadu hackathons | Yes |
| `WEBHOOK_ONLINE` | Discord webhook URL for online hackathons (falls back to `WEBHOOK_TN`) | Optional |
| `WEBHOOK_ALERTS` | Discord webhook URL for failure alerts | Optional |
| `ROLE_TN` | Discord role ID to mention for Tamil Nadu posts | Optional |
| `ROLE_ONLINE` | Discord role ID to mention for online posts | Optional |
| `DRY_RUN` | Set to `1` to print payloads instead of posting or updating `posted.json` | Optional |
| `MAX_TN_PER_RUN` | Max Tamil Nadu posts per run (default `10`) | Optional |
| `MAX_ONLINE_PER_RUN` | Max online posts per run (default `10`) | Optional |

</details>

<details>
<summary><b>Run locally &amp; dry-run test</b></summary>

Install dependencies (`requests==2.32.3`, `beautifulsoup4==4.12.3`) and run a dry-run test:

```bash
pip install -r requirements.txt
DRY_RUN=1 python bot.py
```

On Windows PowerShell:

```powershell
pip install -r requirements.txt
$env:DRY_RUN="1"; python bot.py
```

To actually post to Discord, provide your webhook URLs as environment variables and run `python bot.py` without `DRY_RUN=1`.

</details>

<details>
<summary><b>Repository files</b></summary>

* `bot.py` — Fetches sources, filters events, deduplicates, builds embeds, posts via webhooks, and sends alerts.
* `.github/workflows/hackathons.yml` — Scheduled (`30 2,8,14 * * *` UTC) and manual GitHub Actions workflow that runs `bot.py` and commits `posted.json`.
* `posted.json` — Stored IDs and normalized titles of already-posted events (150-day retention).
* `requirements.txt` — Python dependencies (`requests==2.32.3`, `beautifulsoup4==4.12.3`).
* `SETUP.md` — Step-by-step guide to creating Discord webhooks, adding GitHub secrets, and running the bot.
* `assets/` — Community server artwork (`HH_bot_avatar.png`, `HH_server_banner.png`).

</details>

---

<p align="center">
  <a href="https://github.com/Amulpappu"><img src=".github/readme/more.webp" width="290" alt="More projects by Lohith"></a>
  <a href="https://lohith-portfolio-ten.vercel.app"><img src=".github/readme/portfolio.webp" width="290" alt="See my portfolio"></a>
</p>

<p align="center">Built by <b>Lohith K</b>, B.E. CSE (Cyber Security) student at Rathinam Technical Campus. <a href="https://www.linkedin.com/in/lohith-k-b1331a3a8">LinkedIn</a></p>
