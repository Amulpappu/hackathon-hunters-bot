<p align="center"><img src=".github/readme/banner.webp" width="100%" alt="Hackathon Hunters Bot: Tamil Nadu and online hackathons, posted straight to Discord"></p>

Hackathon Hunters Bot checks four hackathon platforms three times a day, picks out Tamil Nadu and online events that are still open, and posts them straight to Discord.

<p align="center"><picture><source media="(max-width: 600px)" srcset=".github/readme/short-phone.webp"><img src=".github/readme/short.webp" width="100%" alt="In short: Students miss Tamil Nadu and online hackathons scattered across different sites. Checks Unstop, Devpost, Devfolio and Knowafest 3 times a day. Routes Tamil Nadu and online events to separate Discord channels. Skips duplicates and closed deadlines, running free on GitHub Actions."></picture></p>

<h3><picture><source media="(max-width: 600px)" srcset=".github/readme/title-1-phone.webp"><img src=".github/readme/title-1.webp" width="100%" alt="Features &amp; Commands"></picture></h3>

#### Features

* **Runs automatically three times a day:** Checks for new hackathons at 8:00 AM, 2:00 PM, and 8:00 PM IST without needing a computer left on.
* **Focuses on Tamil Nadu and online events:** Keeps hackathons happening across Tamil Nadu or online, and skips any where registration has already closed.
* **No repeat posts:** Remembers hackathons it already shared so the same event is not posted twice.
* **Keeps channels tidy:** Posts up to 10 Tamil Nadu hackathons and 10 online hackathons per run, saving any extras for the next run.
* **Clear event cards in Discord:** Each post shows the organiser, location or online mode, registration deadline, dates, prize pool, themes, event poster, and a direct registration link, with optional role pings.
* **Admin problem alerts:** Sends a daily alert to a private channel if a hackathon site stops responding or a post fails, without ever exposing secret webhook links.

#### Commands & triggers

This bot posts automatically through Discord webhooks, so there are **no Discord slash or prefix commands** to type in chat.

* **Run from GitHub:** Open the **Actions** tab, pick **Post new hackathons**, and click **Run workflow**.
* **Run on your computer:** Run `python bot.py` (or try a dry run in **For developers** below to preview without posting to Discord).

<h3><picture><source media="(max-width: 600px)" srcset=".github/readme/title-2-phone.webp"><img src=".github/readme/title-2.webp" width="100%" alt="Sources &amp; Channels"></picture></h3>

| Source | What it checks |
|---|---|
| **Unstop** | Open hackathons (up to 6 pages), including total cash prizes and registration deadlines. |
| **Devpost** | Upcoming and open hackathons (up to 3 pages). |
| **Devfolio** | Hackathons currently open for applications (up to 40 listings). |
| **Knowafest** | Tamil Nadu college events filtered for hackathons, ideathons, and similar competitions. |

#### Discord channels

* **Tamil Nadu hackathons channel:** Gets in-person and regional Tamil Nadu events, with an optional role ping.
* **Online hackathons channel:** Gets online events (or falls back to the Tamil Nadu channel if only one channel is set), with an optional role ping.
* **Private alerts channel:** Gets notified if a site stops working or posting fails.

<h3><picture><source media="(max-width: 600px)" srcset=".github/readme/title-3-phone.webp"><img src=".github/readme/title-3.webp" width="100%" alt="For developers"></picture></h3>

<details>
<summary><b>Dry run &amp; running locally</b></summary>

Install dependencies (`requests==2.32.3`, `beautifulsoup4==4.12.3`):

```bash
pip install -r requirements.txt
```

Run a dry run to print embed payloads in your terminal without posting to Discord or modifying `posted.json`:

* **Windows PowerShell:**
  ```powershell
  $env:DRY_RUN="1"; python bot.py
  ```
  On Windows, closing the terminal or running `Remove-Item Env:DRY_RUN` turns it off.

* **Linux or Mac:**
  ```bash
  DRY_RUN=1 python bot.py
  ```

To post live to Discord, set your webhook URLs as environment variables and run `python bot.py` without `DRY_RUN`.

</details>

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
<summary><b>How it works under the hood</b></summary>

* **Workflow (`.github/workflows/hackathons.yml`):** Runs on `ubuntu-latest` with Python `3.12` at cron `30 2,8,14 * * *` UTC, with a 10-minute timeout, concurrency group `hackathon-bot` (`cancel-in-progress: false`), and manual `workflow_dispatch`.
* **Sources (`bot.py`):** `from_unstop` (public opportunity search API, up to 6 pages × 15 items), `from_devpost` (public API, up to 3 pages), `from_devfolio` (unofficial search API for `application_open`, up to 40 results), and `from_knowafest` (BeautifulSoup scrape of the Tamil Nadu events page filtered by 9 `HACK_WORDS`). HTTP `GET` requests pause 1.0 s between calls with a 25 s timeout.
* **Filtering & state:** `is_tn()` checks 47 Tamil Nadu location keywords (`TN_WORDS`), and `deadline_passed()` skips closed registrations. `posted.json` stores posted event IDs and normalized titles for `KEEP_DAYS = 150` days and is auto-committed back to the repo by the workflow.
* **Discord delivery & safety:** Batches up to 10 embeds per webhook message with 1.2 s spacing and a single retry on HTTP `429` rate limits. Fetches event posters via `og_image()`, formats times in IST, caps runs at `MAX_TN_PER_RUN` (`10`) and `MAX_ONLINE_PER_RUN` (`10`), deduplicates daily alerts per IST date (`_alert:<date>:...`), and strips Discord webhook URLs from logs and alerts with `redact()`.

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
