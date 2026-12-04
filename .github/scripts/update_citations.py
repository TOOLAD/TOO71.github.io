"""Refresh assets/data/citations.json from OpenAlex.

Run daily by .github/workflows/update-citations.yml. Needs the repository
secret OPENALEX_API_KEY (a free key from https://openalex.org/settings/api).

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
    if not KEY:
        print("OPENALEX_API_KEY is not set; aborting without changing data.", file=sys.stderr)
        sys.exit(1)
    author = AUTHOR
    works = paged("/works", {"filter": f"author.id:{author}", "select": "id,cited_by_count"})
    cited = [short(w["id"]) for w in works if (w.get("cited_by_count") or 0) > 0]

    citing = {}
    for i in range(0, len(cited), 50):
        chunk = "|".join(cited[i:i + 50])
        for w in paged("/works", {"filter": f"cites:{chunk}", "select": "id,authorships"}):
            citing.setdefault(short(w["id"]), w)

    counts, total, self_cites, with_country = {}, 0, 0, 0
    for w in citing.values():
        auths = w.get("authorships") or []
        if any(short((a.get("author") or {}).get("id")) == author for a in auths):
            self_cites += 1
            continue
        total += 1
        cs = set()
        for a in auths:
            cs.update(c.upper() for c in (a.get("countries") or []) if c)
            cs.update((inst.get("country_code") or "").upper() for inst in (a.get("institutions") or []) if inst.get("country_code"))
        if cs:
            with_country += 1
        for c in cs:
            counts[c] = counts.get(c, 0) + 1

    data = {
        "author": author,
        "counts": dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "total": total,
        "withCountry": with_country,
        "self": self_cites,
        "citedWorks": len(cited),
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "OpenAlex (https://openalex.org)",
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print(f"{author}: {total} citing works, {len(counts)} countries, {self_cites} self-citations excluded")


if __name__ == "__main__":
    main()
