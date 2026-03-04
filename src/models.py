from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Job:
    """Unified job posting model across all data sources."""
    id: str
    title: str
    company: str
    location: str
    url: str
    posted_date: str = ""
    source: str = ""           # "google_jobs", "greenhouse", "ashby"
    is_watched_company: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "url": self.url,
            "posted_date": self.posted_date,
            "source": self.source,
        }
