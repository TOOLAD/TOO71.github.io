"""Refresh assets/data/citations.json from OpenAlex.

Run daily by .github/workflows/update-citations.yml. Works without a key
(it makes only a few requests a day); if the repository secret
OPENALEX_API_KEY is set, it is used.

Output: for every country, the number of distinct publications citing
Dr. Oladunni's work that have at least one author at an institution in that
country. Self-citations (citing works that list him as an author) are excluded.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ORCID = "0000-0002-2693-5440"
AUTHOR = "A5035151181"  # https://openalex.org/authors/A5035151181 (linked to the ORCID above)
API = "https://api.openalex.org"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "data", "citations.json")
KEY = os.environ.get("OPENALEX_API_KEY", "").strip()


def get(path, params=None):
    params = dict(params or {})
    if KEY:
        params["api_key"] = KEY
    url = API + path + ("?" + urllib.parse.urlencode(params, safe=":|,*") if params else "")
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "timothyoladunni.com citation map"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # retry with backoff on rate limits / transient errors
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def paged(path, params):
    out, cursor = [], "*"
    while cursor:
        j = get(path, {**params, "per-page": 200, "cursor": cursor})
        res = j.get("results") or []
        out.extend(res)
        cursor = (j.get("meta") or {}).get("next_cursor") if res else None
    return out


def short(u):
    return str(u or "").rsplit("/", 1)[-1]


def main():
    author = AUTHOR
    # Works by this author (fits in one page; no cursor paging needed).
    works = get("/works", {"filter": f"author.id:{author}", "select": "id,cited_by_count", "per-page": 200}).get("results") or []
    cited = [short(w["id"]) for w in works if (w.get("cited_by_count") or 0) > 0]
    if not cited:
        print("No cited works found; leaving data unchanged.", file=sys.stderr)
        sys.exit(1)

    counts, total = {}, 0
    for i in range(0, len(cited), 50):
        chunk = "|".join(cited[i:i + 50])
        # Citing works, excluding self-citations, grouped by the countries of the authors' institutions.
        flt = f"cites:{chunk},authorships.author.id:!{author}"
        j = get("/works", {"filter": flt, "group_by": "authorships.countries"})
        for g in j.get("group_by") or []:
            code = short(g.get("key")).upper()
            if len(code) == 2 and code.isalpha():
                counts[code] = counts.get(code, 0) + int(g.get("count") or 0)
        total += int(((get("/works", {"filter": flt, "per-page": 1, "select": "id"}).get("meta") or {}).get("count")) or 0)

    if total == 0 and not counts:
        print("OpenAlex returned no citing works; leaving data unchanged.", file=sys.stderr)
        sys.exit(1)

    data = {
        "author": author,
        "counts": dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "total": total,
        "citedWorks": len(cited),
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "OpenAlex (https://openalex.org)",
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print(f"{author}: {total} citing works (self-citations excluded), {len(counts)} countries")


if __name__ == "__main__":
    main()
