"""Fetch jobs from companies using Greenhouse ATS (free public API)."""

import logging
from datetime import datetime, timedelta, timezone
from typing import List

import requests

from src.models import Job

logger = logging.getLogger(__name__)

API_BASE = "https://boards-api.greenhouse.io/v1/boards/{company}/jobs"


def _is_recent(updated_at: str, max_age_days: int = 1) -> bool:
    """Check if a job was updated within the last N days."""
    if not updated_at:
        return True  # If no date, include it to be safe
    try:
        dt = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
        cutoff = datetime.now(timezone.utc) - timedelta(days=max_age_days)
        return dt >= cutoff
    except (ValueError, TypeError):
        return True


def _matches_location(job_location: str, target_locations: List[str]) -> bool:
    """Check if a job location matches Canada. Must explicitly mention Canada."""
    if not job_location:
        return False
    loc_lower = job_location.lower()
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
    Fetch recent jobs from Greenhouse company boards.

    Args:
        companies: List of Greenhouse board tokens (e.g., ["stripe", "discord"])
        locations: Target locations to filter by
        keywords: Job title keywords to filter by
        max_age_days: Only include jobs updated within this many days
    """
    jobs: List[Job] = []
    kw_lower = [kw.lower() for kw in keywords]

    for company in companies:
        url = API_BASE.format(company=company)
        logger.info(f"Greenhouse: fetching jobs from {company}")

        try:
            resp = requests.get(url, params={"content": "true"}, timeout=15)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as e:
            logger.error(f"Greenhouse: failed to fetch {company}: {e}")
            continue

        for item in data.get("jobs", []):
            title = item.get("title", "")
            updated_at = item.get("updated_at", "")

            # Filter by recency
            if not _is_recent(updated_at, max_age_days):
                continue

            # Extract location
            location_data = item.get("location", {})
            location = location_data.get("name", "") if isinstance(location_data, dict) else str(location_data)

            # Filter by location (Canada-related)
            if not _matches_location(location, locations):
                continue

            # Filter by keywords in title
            title_lower = title.lower()
            if kw_lower and not any(kw in title_lower for kw in kw_lower):
                continue

            job_url = item.get("absolute_url", "")

            jobs.append(Job(
                id=f"gh_{company}_{item.get('id', '')}",
                title=title,
                company=company.replace("-", " ").title(),
                location=location,
                url=job_url,
                posted_date=updated_at[:10] if updated_at else "",
                source="greenhouse",
                is_watched_company=True,
            ))

    logger.info(f"Greenhouse: found {len(jobs)} jobs")
    return jobs
