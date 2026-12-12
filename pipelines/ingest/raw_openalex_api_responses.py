import re
import time
from datetime import datetime, timezone
from difflib import SequenceMatcher
import requests
from google.cloud import bigquery

PROJECT_ID = "acep-devops-2022"
DATASET = "acep_arctic"
LOCATION = "us-west1"
TARGET_TABLE = f"{PROJECT_ID}.{DATASET}.publications_openalex_metrics"
DOI_RE = re.compile(r"(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)")
HEADERS = {"User-Agent": "ACEP-ARCTIC-Portal/1.0 (mailto:acep@alaska.edu)"}


def extract_doi(raw: str | None) -> str | None:
    if not raw:
        return None
    m = DOI_RE.search(raw)
    return m.group(1).rstrip(".,;)]") if m else None


def normalize_title(t: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def format_record(pub_id: str, work: dict, match_method: str, now_iso: str) -> dict:
    primary_loc = work.get("primary_location") or {}
    topic = (work.get("primary_topic") or {}).get("display_name")
    return {
        "pub_id": str(pub_id),
        "doi": work.get("doi"),
        "openalex_id": work.get("id"),
        "oa_publication_year": work.get("publication_year"),
        "cited_by_count": work.get("cited_by_count", 0),
        "fwci": work.get("fwci"),
        "primary_topic": topic,
        "oa_is_published": bool(primary_loc.get("is_published", False)),
        "oa_version": primary_loc.get("version"),
        "match_method": match_method,
        "last_synced_at": now_iso,
    }


def search_by_title(session: requests.Session, title: str) -> dict | None:
    if not title or len(title.strip()) < 12:
        return None
    resp = session.get(
        "https://api.openalex.org/works",
        params={"search.title": title.strip(), "per-page": 3},
        timeout=15,
    )
    if resp.status_code != 200:
        return None
    target = normalize_title(title)
    for candidate in resp.json().get("results", []):
        cand_title = normalize_title(candidate.get("title") or candidate.get("display_name"))
        if cand_title and SequenceMatcher(None, target, cand_title).ratio() >= 0.90:
            return candidate
    return None


def main() -> None:
    bq = bigquery.Client(project=PROJECT_ID, location=LOCATION)
    rows = list(bq.query(f"""
        SELECT
          COALESCE(CAST(identifier AS STRING), TO_HEX(MD5(COALESCE(title, '')))) AS pub_id,
          title,
          doi_or_link
        FROM `{PROJECT_ID}.{DATASET}.publications_clean`
        WHERE title IS NOT NULL
    """).result())

    doi_to_pubs: dict[str, list[str]] = {}
    unmatched_rows: list[tuple[str, str]] = []

    for r in rows:
        doi = extract_doi(r.doi_or_link)
        if doi:
            doi_to_pubs.setdefault(doi.lower(), []).append(str(r.pub_id))
        else:
            unmatched_rows.append((str(r.pub_id), r.title))

    dois = list(doi_to_pubs.keys())
    print(f"Found {len(dois)} unique DOIs and {len(unmatched_rows)} records without DOIs.")

    results: list[dict] = []
    matched_pub_ids: set[str] = set()
    now_iso = datetime.now(timezone.utc).isoformat()

    session = requests.Session()
    session.headers.update(HEADERS)

    # 1. Batch 50 DOIs per request
    for i in range(0, len(dois), 50):
        batch = dois[i : i + 50]
        filter_str = "|".join(f"https://doi.org/{d}" for d in batch)
        resp = session.get(
            "https://api.openalex.org/works",
            params={"filter": f"doi:{filter_str}", "per-page": 50},
            timeout=30,
        )
        resp.raise_for_status()
        for work in resp.json().get("results", []):
            work_doi = (work.get("doi") or "").replace("https://doi.org/", "").lower()
            for pub_id in doi_to_pubs.get(work_doi, []):
                results.append(format_record(pub_id, work, "doi", now_iso))
                matched_pub_ids.add(pub_id)

    # Queue any DOI rows that didn't resolve in OpenAlex for title fallback too
    for r in rows:
        pid = str(r.pub_id)
        if pid not in matched_pub_ids and extract_doi(r.doi_or_link):
            unmatched_rows.append((pid, r.title))

    # 2. Title-search fallback for rows without DOIs
    title_matches = 0
    for pub_id, title in unmatched_rows:
        work = search_by_title(session, title)
        if work:
            results.append(format_record(pub_id, work, "title_match", now_iso))
            title_matches += 1
        time.sleep(0.12)  # Stay well within OpenAlex's 10 req/s polite pool

    print(f"Matched {len(results) - title_matches} via DOI and {title_matches} via title fallback.")

    if results:
        schema = [
            bigquery.SchemaField("pub_id", "STRING"),
            bigquery.SchemaField("doi", "STRING"),
            bigquery.SchemaField("openalex_id", "STRING"),
            bigquery.SchemaField("oa_publication_year", "INT64"),
            bigquery.SchemaField("cited_by_count", "INT64"),
            bigquery.SchemaField("fwci", "FLOAT64"),
            bigquery.SchemaField("primary_topic", "STRING"),
            bigquery.SchemaField("oa_is_published", "BOOL"),
            bigquery.SchemaField("oa_version", "STRING"),
            bigquery.SchemaField("match_method", "STRING"),
            bigquery.SchemaField("last_synced_at", "STRING"),
        ]
        job_config = bigquery.LoadJobConfig(
            write_disposition="WRITE_TRUNCATE",
            schema=schema,
        )
        bq.load_table_from_json(results, TARGET_TABLE, job_config=job_config).result()
        print(f"Loaded {len(results)} OpenAlex citation records into {TARGET_TABLE}.")
    else:
        print("No OpenAlex matches found.")


if __name__ == "__main__":
    main()
