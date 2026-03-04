"""Fetch jobs from Google Jobs via SerpAPI."""

import hashlib
import logging
import os
from typing import List

from serpapi import GoogleSearch

from src.models import Job

logger = logging.getLogger(__name__)

# Map config date_posted values to SerpAPI chips parameter
DATE_POSTED_MAP = {
    "today": "date_posted:today",
    "3days": "date_posted:3days",
    "week": "date_posted:week",
    "month": "date_posted:month",
}


def _make_job_id(title: str, company: str, location: str) -> str:
    raw = f"{title}|{company}|{location}".lower().strip()
    return hashlib.md5(raw.encode()).hexdigest()


CANADA_KEYWORDS = ["canada", "toronto", "vancouver", "montreal", "ottawa",
                   "calgary", "waterloo", "kitchener", "edmonton"]


def _matches_location(job_location: str) -> bool:
    """Check if a job location is in Canada. Must explicitly mention Canada."""
    if not job_location:
        return False
    loc_lower = job_location.lower()
    return any(kw in loc_lower for kw in CANADA_KEYWORDS)


def _get_apply_link(result: dict) -> str:
    """Extract the best available apply link from a Google Jobs result."""
    # Try share_link first
    if result.get("share_link"):
        return result["share_link"]
    # Try apply_options
    apply_options = result.get("apply_options", [])
    if apply_options and apply_options[0].get("link"):
        return apply_options[0]["link"]
    # Try related_links
    related = result.get("related_links", [])
    if related and related[0].get("link"):
        return related[0]["link"]
    return ""


def fetch(
    keywords: List[str],
    locations: List[str],
    watched_companies: List[str],
    date_posted: str = "today",
    max_results: int = 20,
) -> List[Job]:
    """
    Fetch jobs from Google Jobs via SerpAPI.

    Combines all keywords into one query to minimize API calls.
    """
    api_key = os.environ.get("SERPAPI_KEY")
    if not api_key:
        logger.warning("SERPAPI_KEY not set, skipping Google Jobs search")
        return []

    watched_lower = [c.lower() for c in watched_companies]
    chips = DATE_POSTED_MAP.get(date_posted, "date_posted:today")
    jobs: List[Job] = []
    seen_ids = set()

    # Combine keywords: "software engineer" OR "backend developer"
    query = " OR ".join(f'"{kw}"' for kw in keywords)

    for location in locations:
        logger.info(f"SerpAPI: searching '{query}' in {location}")

        params = {
            "engine": "google_jobs",
            "q": query,
            "location": location,
            "chips": chips,
            "num": str(max_results),
            "api_key": api_key,
        }

        try:
            search = GoogleSearch(params)
            results = search.get_dict()
        except Exception as e:
            logger.error(f"SerpAPI request failed: {e}")
            continue

        if "error" in results:
            logger.error(f"SerpAPI error: {results['error']}")
            continue

        for item in results.get("jobs_results", [])[:max_results]:
            company = item.get("company_name", "Unknown")
            title = item.get("title", "")
            loc = item.get("location", "")

            # Filter out non-Canada locations
            if not _matches_location(loc):
                continue

            job_id = _make_job_id(title, company, loc)
            if job_id in seen_ids:
                continue
            seen_ids.add(job_id)

            is_watched = any(w in company.lower() for w in watched_lower)

            jobs.append(Job(
                id=f"gj_{job_id}",
                title=title,
                company=company,
                location=loc,
                url=_get_apply_link(item),
                posted_date=item.get("detected_extensions", {}).get("posted_at", ""),
                source="google_jobs",
                is_watched_company=is_watched,
            ))

    logger.info(f"SerpAPI: found {len(jobs)} jobs")
    return jobs
