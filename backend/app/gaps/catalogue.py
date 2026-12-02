"""The checked catalogue of learning resources.

The roadmap may ONLY show resources from this catalogue, and only those whose
link passed the last check. This is how we stop the language model (or anyone)
from showing courses that do not exist.
"""

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx
import yaml

from ..skills.taxonomy import Taxonomy

USER_AGENT = "Mozilla/5.0 (compatible; job-recommender-linkcheck/0.1)"
SOFT_404 = re.compile(r"<title>[^<]*(404|not found|page not found|does not exist)[^<]*</title>", re.I)


@dataclass
class Resource:
    skill_id: str
    skill_name: str
    title: str
    provider: str
    type: str
    url: str


def site(host: str) -> str:
    """Main domain of a host: "docs.python.org" -> "python.org"."""
    parts = (host or "").lower().split(".")
    return ".".join(parts[-2:])


def check_url(client: httpx.Client, url: str) -> dict:
    """Does the link load, without being a "not found" page or a jump to another site?"""
    result = {"url": url, "ok": False, "status": None, "final_url": None, "reason": "",
              "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    try:
        r = client.get(url, follow_redirects=True)
    except httpx.HTTPError as exc:
        result["reason"] = f"request failed: {type(exc).__name__}"
        return result
    result["status"] = r.status_code
    result["final_url"] = str(r.url)
    if r.status_code >= 400:
        result["reason"] = f"HTTP {r.status_code}"
    elif site(urlparse(url).hostname) != site(r.url.host):
        result["reason"] = f"redirected to another site ({r.url.host})"
    elif SOFT_404.search(r.text[:20000]):
        result["reason"] = "page says not found"
    else:
        result["ok"] = True
    return result


def check_links(urls: list[str], timeout: float = 20.0) -> dict[str, dict]:
    with httpx.Client(timeout=timeout, headers={"User-Agent": USER_AGENT}) as client:
        return {u: check_url(client, u) for u in dict.fromkeys(urls)}


class Catalogue:
    def __init__(self, resources: list[Resource], checks: dict[str, dict], problems: list[str]):
        self.resources = resources
        self.checks = checks
        self.problems = problems  # e.g. skill names that are not in the skill list

    @classmethod
    def load(cls, resources_file: Path, checks_file: Path, tax: Taxonomy) -> "Catalogue":
        data = yaml.safe_load(resources_file.read_text()) or {}
        resources, problems = [], []
        for item in data.get("resources", []):
            sid = tax.lookup(item["skill"])
            if sid is None:
                problems.append(f"unknown skill in catalogue: {item['skill']}")
                continue
            resources.append(Resource(sid, item["skill"], item["title"], item.get("provider", ""),
                                      item.get("type", ""), item["url"]))
        checks = json.loads(checks_file.read_text()) if checks_file.exists() else {}
        return cls(resources, checks, problems)

    def is_verified(self, url: str) -> bool:
        return bool(self.checks.get(url, {}).get("ok"))

    def for_skill(self, skill_id: str) -> list[Resource]:
        """Only resources whose link passed the last check."""
        return [r for r in self.resources if r.skill_id == skill_id and self.is_verified(r.url)]

    def stats(self) -> dict:
        urls = {r.url for r in self.resources}
        ok = sum(1 for u in urls if self.is_verified(u))
        return {"resources": len(self.resources), "unique_links": len(urls), "verified_links": ok,
                "unchecked_links": sum(1 for u in urls if u not in self.checks), "problems": self.problems}
