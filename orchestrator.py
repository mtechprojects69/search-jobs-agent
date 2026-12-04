from urllib.parse import urlsplit, urlunsplit
from storage import save_job, job_exists
from datetime import datetime, timedelta, timezone

WINDOW_HOURS = 48

def normalize_url(url: str) -> str:
    """Remove fragmentos e parâmetros de tracking comuns; mantém o destino da vaga."""
    url = (url or "").strip()
    if not url:
        return ""
    parts = urlsplit(url)
    query_items = []
    for item in parts.query.split("&") if parts.query else []:
        key = item.split("=", 1)[0].lower()
        if key.startswith("utm_") or key in {"trk", "trackingid", "ref", "refid", "lipi"}:
            continue
        query_items.append(item)
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), "&".join(query_items), ""))

def norm_text(value: str) -> str:
    return " ".join((value or "").casefold().split())
def parse_verified_timestamp(value: str):
    value = (value or "").strip()

    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError:
        return None

    # Exige fuso horário explícito.
    if parsed.tzinfo is None:
        return None

    return parsed.astimezone(timezone.utc)

class Orchestrator:
    """Coordena a entrada de resultados, normalização e deduplicação."""
    def ingest(self, records, now=None):
        now_utc = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        cutoff = now_utc - timedelta(hours=WINDOW_HOURS)

        inserted = 0
        duplicates = 0
        rejected_date = 0
        rejected_old = 0
        rejected_fields = 0

        for raw in records or []:
            if not hasattr(raw, "get"):
                rejected_fields += 1
                continue

            record = {
                "url": normalize_url(raw.get("url", "")),
                "title": (raw.get("title") or "").strip(),
                "company": (raw.get("company") or "").strip(),
                "location": (raw.get("location") or "").strip(),
                "source": (raw.get("source") or "").strip(),
                "description": (raw.get("description") or "").strip(),
                "publication_evidence": (
                    raw.get("publication_evidence") or ""
                ).strip(),
            }

            # Exige URL e título.
            if not record["url"] or not record["title"]:
                rejected_fields += 1
                continue

            # Exige data/hora ISO 8601 com fuso e evidência da publicação.
            published = parse_verified_timestamp(raw.get("published_at", ""))
            if published is None or not record["publication_evidence"]:
                rejected_date += 1
                continue

            # Aceita somente publicações dentro das últimas 48 horas.
            if published < cutoff or published > now_utc:
                rejected_old += 1
                continue

            record["published_at"] = published.isoformat()

            if job_exists(
                record["url"],
                norm_text(record["title"]),
                norm_text(record["company"]),
            ):
                duplicates += 1
                continue

            save_job(record)
            inserted += 1

        return {
            "inserted": inserted,
            "duplicates": duplicates,
            "rejected_date": rejected_date,
            "rejected_old": rejected_old,
            "rejected_fields": rejected_fields,
        }
       
