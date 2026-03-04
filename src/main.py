"""Job Posting Agent - Main orchestrator."""

import argparse
import logging
import sys
from pathlib import Path

import yaml

from src.fetchers import serpapi_fetcher, greenhouse_fetcher, ashby_fetcher
from src.email_sender import send
from src.models import Job

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"


def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def fetch_all_jobs(config: dict) -> list[Job]:
    """Fetch jobs from all configured sources."""
    search = config.get("search", {})
    keywords = search.get("keywords", [])
    locations = search.get("locations", ["Canada"])
    date_posted = search.get("date_posted", "today")
    watched_companies = config.get("watched_companies", [])
    serpapi_config = config.get("serpapi", {})
    ats = config.get("ats_companies", {})

    all_jobs: list[Job] = []

    # Map date_posted config to max age in days for ATS fetchers
    max_age_days_map = {"today": 1, "3days": 3, "week": 7, "month": 30}
    max_age_days = max_age_days_map.get(date_posted, 1)

    # 1. SerpAPI (Google Jobs) - broad search
    serpapi_jobs = serpapi_fetcher.fetch(
        keywords=keywords,
        locations=locations,
        watched_companies=watched_companies,
        date_posted=date_posted,
        max_results=serpapi_config.get("max_results", 20),
    )
    all_jobs.extend(serpapi_jobs)

    # 2. Greenhouse ATS API - direct, real-time
    greenhouse_companies = ats.get("greenhouse", [])
    if greenhouse_companies:
        gh_jobs = greenhouse_fetcher.fetch(
            companies=greenhouse_companies,
            locations=locations,
            keywords=keywords,
            max_age_days=max_age_days,
        )
        all_jobs.extend(gh_jobs)

    # 3. Ashby ATS API - direct, real-time
    ashby_companies = ats.get("ashby", [])
    if ashby_companies:
        ab_jobs = ashby_fetcher.fetch(
            companies=ashby_companies,
            locations=locations,
            keywords=keywords,
            max_age_days=max_age_days,
        )
        all_jobs.extend(ab_jobs)

    return all_jobs


def main():
    parser = argparse.ArgumentParser(description="Job Posting Agent")
    parser.add_argument("--config", type=str, help="Path to config.yaml")
    parser.add_argument("--dry-run", action="store_true", help="Fetch jobs but don't send email")
    args = parser.parse_args()

    config_path = Path(args.config) if args.config else CONFIG_PATH
    config = load_config(config_path)
    logger.info("Config loaded")

    # Fetch jobs from all sources
    all_jobs = fetch_all_jobs(config)
    logger.info(f"Total jobs fetched: {len(all_jobs)}")

    if not all_jobs:
        logger.info("No jobs found, exiting")
        return

    # Send email
    email_config = config.get("email", {})

    if args.dry_run:
        logger.info("Dry run mode - printing jobs instead of emailing")
        watched = [j for j in all_jobs if j.is_watched_company]
        other = [j for j in all_jobs if not j.is_watched_company]
        print(f"\n{'='*60}")
        print(f"WATCHED COMPANIES ({len(watched)} jobs)")
        print(f"{'='*60}")
        for j in watched:
            print(f"  [{j.company}] {j.title} - {j.location}")
            print(f"    {j.url}")
        print(f"\n{'='*60}")
        print(f"OTHER COMPANIES ({len(other)} jobs)")
        print(f"{'='*60}")
        for j in other:
            print(f"  [{j.company}] {j.title} - {j.location}")
            print(f"    {j.url}")
    else:
        success = send(
            jobs=all_jobs,
            sender=email_config.get("sender", ""),
            recipient=email_config.get("recipient", ""),
            subject_prefix=email_config.get("subject_prefix", "Daily Job Alert"),
        )
        if not success:
            logger.error("Failed to send email")
            sys.exit(1)

    logger.info("Done!")


if __name__ == "__main__":
    main()
