"""Simple in-memory rate limits, so a public link cannot be flooded.

Limits are per client IP and per kind of request (sliding window). Behind a
Cloudflare tunnel every request reaches us from 127.0.0.1, so the real address
is taken from CF-Connecting-IP / X-Forwarded-For, but only when the request
comes from this machine (the tunnel); a remote client cannot fake it.
One process only: with several workers each keeps its own counts.
"""

import time
from collections import defaultdict, deque

# (method, path prefix) -> (group, max requests, window seconds). First match wins.
RULES: list[tuple[str, str, str, int, int]] = [
    ("POST", "/api/auth/", "auth", 10, 60),          # log in / sign up
    ("POST", "/api/resumes", "upload", 20, 3600),    # resume uploads (parsing + OCR)
    ("GET", "/api/resumes/", "explain", 30, 3600),   # only for .../explain/... (see group_of)
    ("", "/api/", "api", 300, 60),                    # everything else
]
LOCAL = {"127.0.0.1", "::1", "localhost"}


def client_ip(request, trust_forwarded_for: bool = False) -> str:
    host = request.client.host if request.client else "?"
    if trust_forwarded_for:  # behind a platform proxy (Vercel): its header has the visitor's address
        fwd = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        return fwd or host
    if host in LOCAL:
        fwd = request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        if fwd:
            return fwd
    return host


def group_of(method: str, path: str) -> tuple[str, int, int] | None:
    for m, prefix, group, limit, window in RULES:
        if m and m != method:
            continue
        if not path.startswith(prefix):
            continue
        if group == "explain" and "/explain/" not in path:
            continue
        return group, limit, window
    return None


class RateLimiter:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.hits: dict[tuple[str, str], deque] = defaultdict(deque)

    def check(self, ip: str, method: str, path: str) -> int | None:
        """None if allowed, else the seconds to wait. Requests made on this machine itself
        (no tunnel header) are not limited; public visitors always arrive with one."""
        if not self.enabled or ip in LOCAL:
            return None
        rule = group_of(method, path)
        if rule is None:
            return None
        group, limit, window = rule
        now = time.monotonic()
        q = self.hits[(ip, group)]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            return max(1, int(window - (now - q[0])) + 1)
        q.append(now)
        if len(self.hits) > 50_000:  # forget idle clients so memory stays small
            for key in [k for k, v in self.hits.items() if not v or now - v[-1] > 3600]:
                del self.hits[key]
        return None
