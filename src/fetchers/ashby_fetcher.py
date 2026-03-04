"""Fetch jobs from companies using Ashby ATS (free public API)."""

import logging
from datetime import datetime, timedelta, timezone
from typing import List

import requests

from src.models import Job

logger = logging.getLogger(__name__)

API_BASE = "https://api.ashbyhq.com/posting-api/job-board/{company}"


def _is_recent(published_at: str, max_age_days: int = 1) -> bool:
    """Check if a job was published within the last N days."""
    if not published_at:
        return True  # If no date, include it to be safe
    try:
        dt = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
        cutoff = datetime.now(timezone.utc) - timedelta(days=max_age_days)
        return dt >= cutoff
    except (ValueError, TypeError):
        return True


def _matches_location(location: str) -> bool:
    """Check if a job location is relevant. Must explicitly mention Canada."""
    if not location:
        return False
    loc_lower = location.lower()
    canada_keywords = ["canada", "toronto", "vancouver", "montreal", "ottawa",
                       "calgary", "waterloo", "kitchener", "edmonton"]
    return any(kw in loc_lower for kw in canada_keywords)


def fetch(
    companies: List[str],
    locations: List[str],
    keywords: List[str],
    max_age_days: int = 1,
) -> List[Job]:
    """
    Fetch jobs from Ashby company boards.

    Args:
        companies: List of Ashby org identifiers (e.g., ["cohere"])
        locations: Target locations (used for context, filtering is keyword-based)
        keywords: Job title keywords to filter by
        max_age_days: Only include jobs published within this many days
    """
    jobs: List[Job] = []
    kw_lower = [kw.lower() for kw in keywords]

    for company in companies:
        url = API_BASE.format(company=company)
        logger.info(f"Ashby: fetching jobs from {company}")

        try:
            resp = requests.get(url, timeout=15)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as e:
            logger.error(f"Ashby: failed to fetch {company}: {e}")
            continue

        for item in data.get("jobs", []):
            title = item.get("title", "")
            location = item.get("location", "")
            published_at = item.get("publishedAt", "")

            # Filter by recency
            if not _is_recent(published_at, max_age_days):
                continue

            # Filter by location
            if not _matches_location(location):
                continue

            # Filter by keywords in title
            title_lower = title.lower()
            if kw_lower and not any(kw in title_lower for kw in kw_lower):
                continue

            job_id = item.get("id", "")
            posting_url = item.get("jobUrl", "")

            jobs.append(Job(
                id=f"ab_{company}_{job_id}",
                title=title,
                company=company.title(),
                location=location,
                url=posting_url,
                posted_date=published_at[:10] if published_at else "",
                source="ashby",
                is_watched_company=True,
            ))

    logger.info(f"Ashby: found {len(jobs)} jobs")
    return jobs
