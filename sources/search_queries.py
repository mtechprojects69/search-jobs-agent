from urllib.parse import quote_plus
from datetime import datetime, timedelta

def build_search_queries(
    roles,
    locations,
    keywords,
    max_queries=12,
    now=None,
    exact_match=True,
    keyword_mode="Qualquer uma (OR)",
    include_job_terms=False,
    date_window="Sem filtro de data",
    site="",
    excluded_terms=None,
    custom_query="",
):
    now = now or datetime.now().astimezone()
    queries = []
    locations_to_search = locations or [""]
    date_days = {
        "Últimas 24 horas": 1,
        "Últimos 7 dias": 7,
        "Últimos 30 dias": 30,
    }.get(date_window)

    for role in roles:
        for location in locations_to_search:
            terms = [f'"{role}"' if exact_match else role]
            if location:
                terms.append(f'"{location}"' if exact_match else location)
            if keywords:
                joiner = " AND " if keyword_mode == "Todas (AND)" else " OR "
                terms.append("(" + joiner.join(f'"{word}"' for word in keywords) + ")")
            if include_job_terms:
                terms.append("(vaga OR emprego OR oportunidade OR jobs OR careers OR hiring)")
            if site:
                terms.append(f"site:{site}")
            terms.extend(f'-"{term}"' for term in (excluded_terms or []))
            if custom_query.strip():
                terms.append(custom_query.strip())
            if date_days:
                terms.append(f"after:{(now - timedelta(days=date_days)).date().isoformat()}")
            query = " ".join(terms)

            queries.append({
                "label": role + (f" — {location}" if location else ""),
                "query": query,
                "bing_query": query,
                "google_url": (
                    "https://www.google.com/search?q=" + quote_plus(query)
                ),
                "bing_url": (
                    "https://www.bing.com/search?q=" + quote_plus(query)
                ),
            })

            if len(queries) >= max_queries:
                return queries

    return queries

