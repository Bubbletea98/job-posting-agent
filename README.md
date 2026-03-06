# Job Posting Agent

Automated daily job alert system that aggregates postings from multiple sources and delivers them to your inbox via email.

## Features

- **Multi-source job fetching** — Searches Google Jobs (via SerpAPI), Greenhouse ATS, and Ashby ATS
- **Smart filtering** — Filter by keywords, location, and posting date
- **Watched companies** — Highlight jobs from companies you care about most
- **Daily email digest** — Professional HTML email with categorized results
- **GitHub Actions** — Fully automated, runs daily at 9 AM EST
- **Free ATS scraping** — Greenhouse and Ashby APIs don't count against your SerpAPI quota
- **Dry-run mode** — Test locally without sending emails

## Architecture

```
┌─────────────────────────────────────────────────┐
│               GitHub Actions (cron)              │
│                  daily @ 9 AM EST                │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
              ┌────────────────┐
              │   src/main.py  │
              │  (orchestrator)│
              └───────┬────────┘
                      │
        ┌─────────────┼─────────────┐
        ▼             ▼             ▼
  ┌───────────┐ ┌───────────┐ ┌───────────┐
  │  SerpAPI  │ │ Greenhouse│ │   Ashby   │
  │  (Google  │ │  ATS API  │ │  ATS API  │
  │   Jobs)   │ │  (free)   │ │  (free)   │
  └─────┬─────┘ └─────┬─────┘ └─────┬─────┘
        │              │              │
        └──────────────┼──────────────┘
                       ▼
              ┌────────────────┐
              │  Email Sender  │
              │  (Gmail SMTP)  │
              └────────────────┘
```

## Prerequisites

- Python 3.12+
- A [SerpAPI](https://serpapi.com/) account (free tier: 100 searches/month)
- A Gmail account with an [App Password](https://support.google.com/accounts/answer/185833)

## Setup

### 1. Fork & Clone

Fork this repository, then clone your fork:

```bash
git clone https://github.com/YOUR_USERNAME/job-posting-agent.git
cd job-posting-agent
```

### 2. Configure

Copy the example config and customize it:

```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml` to set your:
- Search keywords and locations
- Companies to track via Greenhouse/Ashby
- Watched companies for priority highlighting
- Email sender/recipient addresses

### 3. Get a SerpAPI Key

1. Sign up at [serpapi.com](https://serpapi.com/)
2. Go to [your dashboard](https://serpapi.com/manage-api-key) to find your API key
3. Free tier gives you 100 searches/month — enough for daily runs

### 4. Set Up Gmail App Password

1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Enable **2-Step Verification** if not already enabled
3. Go to [App Passwords](https://myaccount.google.com/apppasswords)
4. Select **Mail** and your device, then click **Generate**
5. Copy the 16-character password (you'll need it for GitHub Secrets)

### 5. Configure GitHub Secrets

In your forked repository, go to **Settings > Secrets and variables > Actions** and add:

| Secret | Description |
|---|---|
| `SERPAPI_KEY` | Your SerpAPI API key |
| `GMAIL_ADDRESS` | Your Gmail address (e.g. `you@gmail.com`) |
| `GMAIL_APP_PASSWORD` | The 16-character App Password from step 4 |

### 6. Enable GitHub Actions

1. Go to the **Actions** tab in your forked repo
2. Click **"I understand my workflows, go ahead and enable them"**
3. The job will run daily at 9:00 AM EST automatically
4. You can also trigger it manually via **"Run workflow"**

## Local Development

Install dependencies and do a dry run (prints jobs to console, no email sent):

```bash
pip install -r requirements.txt
export SERPAPI_KEY="your_key_here"
python -m src.main --dry-run
```

To send a real email locally:

```bash
export SERPAPI_KEY="your_key_here"
export GMAIL_ADDRESS="you@gmail.com"
export GMAIL_APP_PASSWORD="your_app_password"
python -m src.main
```

## Example Output

### Dry Run (Terminal)

```
$ python -m src.main --dry-run

2026-03-05 09:00:01 [INFO] src.main: Config loaded
2026-03-05 09:00:01 [INFO] src.fetchers.serpapi_fetcher: SerpAPI: searching '"agent" OR "ai agent" OR "data scientist"' in Canada
2026-03-05 09:00:03 [INFO] src.fetchers.serpapi_fetcher: SerpAPI: found 18 jobs
2026-03-05 09:00:03 [INFO] src.fetchers.greenhouse_fetcher: Greenhouse: fetching jobs from stripe
2026-03-05 09:00:04 [INFO] src.fetchers.greenhouse_fetcher: Greenhouse: fetching jobs from discord
...
2026-03-05 09:00:08 [INFO] src.fetchers.ashby_fetcher: Ashby: found 2 jobs
2026-03-05 09:00:08 [INFO] src.main: Total jobs fetched: 12

============================================================
WATCHED COMPANIES (5 jobs)
============================================================
  [Amazon] Machine Learning Engineer, ProServe - Vancouver, BC, Canada
    https://amazon.jobs/en/jobs/12345
  [Gitlab] Director of Product Management, AI Agents - Remote, Canada
    https://boards.greenhouse.io/gitlab/jobs/67890
  [Cohere] Forward Deployed Engineer, Agentic Platform - Toronto
    https://jobs.ashbyhq.com/cohere/abcdef
  ...

============================================================
OTHER COMPANIES (7 jobs)
============================================================
  [American Express] AI Engineer III - Agentic AI - Canada
    https://example.com/jobs/11111
  [Loblaw] Data Scientist - Brampton, ON, Canada
    https://example.com/jobs/22222
  ...

2026-03-05 09:00:08 [INFO] src.main: Done!
```

### Email Digest

The agent sends a styled HTML email with jobs split into two sections:

**Watched Companies** — jobs from your priority companies, highlighted with a blue accent bar:

![Watched Companies](docs/email_watched.png)

**Other Companies** — all other matching jobs, shown with a green accent bar:

![Other Companies](docs/email_other.png)

## Configuration Reference

| Option | Description | Default |
|---|---|---|
| `search.keywords` | List of job search terms | — |
| `search.locations` | Locations to filter by | `["Canada"]` |
| `search.date_posted` | Recency filter: `today`, `3days`, `week`, `month` | `today` |
| `ats_companies.greenhouse` | Company slugs to scrape from Greenhouse | `[]` |
| `ats_companies.ashby` | Company slugs to scrape from Ashby | `[]` |
| `watched_companies` | Companies to highlight in email | `[]` |
| `email.sender` | Gmail address to send from | — |
| `email.recipient` | Email address to receive alerts | — |
| `email.subject_prefix` | Email subject line prefix | `"Daily Job Alert"` |
| `serpapi.max_results` | Max results per SerpAPI query | `100` |

## Adding More Companies

### Greenhouse

Find the company's Greenhouse slug from their job board URL. For example, if their jobs page is `https://boards.greenhouse.io/stripe`, the slug is `stripe`.

```yaml
ats_companies:
  greenhouse:
    - stripe
    - your-new-company
```

### Ashby

Find the company's Ashby slug from their job board URL. For example, if their jobs page is `https://jobs.ashbyhq.com/notion`, the slug is `notion`.

```yaml
ats_companies:
  ashby:
    - notion
    - your-new-company
```

## Customizing the Schedule

Edit `.github/workflows/daily_jobs.yml` to change the cron schedule:

```yaml
on:
  schedule:
    - cron: '0 14 * * *'  # 9 AM EST (14:00 UTC)
```

Some examples:
- `'0 14 * * 1-5'` — Weekdays only at 9 AM EST
- `'0 12 * * *'` — Every day at 7 AM EST
- `'0 14 * * 1,4'` — Monday and Thursday at 9 AM EST

Use [crontab.guru](https://crontab.guru/) to build your cron expression.

## License

MIT
