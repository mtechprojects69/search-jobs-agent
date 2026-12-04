"""Client for the public Himalayas Remote Jobs API."""

import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API_URL = "https://himalayas.app/jobs/api/search"


def search_himalayas_jobs(
    query="",
    country="",
    worldwide_only=False,
    seniority=None,
    employment_type="",
    sort="recent",
    page=1,
):
    """Fetch one page of job results using the public, unauthenticated API."""
    params = {"sort": sort, "page": page}
    if query.strip():
        params["q"] = query.strip()
    if country:
        params["country"] = country
    if worldwide_only:
        params["worldwide"] = "true"
    if seniority:
        params["seniority"] = ",".join(seniority)
    if employment_type:
        params["employment_type"] = employment_type

    request = Request(
        f"{API_URL}?{urlencode(params)}",
        headers={"Accept": "application/json", "User-Agent": "GetJobAgent/1.0"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        if exc.code == 429:
            raise RuntimeError("Himalayas' shared public API limit was reached. Wait a while and try again.") from exc
        raise RuntimeError(f"Himalayas API error ({exc.code}): {detail[:500]}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not connect to the Himalayas API: {exc.reason}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RuntimeError("Himalayas returned an unreadable response.") from exc

    return data
