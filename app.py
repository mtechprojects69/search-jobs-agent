import streamlit as st
from urllib.parse import urlencode
from datetime import datetime, timezone

from orchestrator import Orchestrator
from storage import init_db, list_jobs
from sources.himalayas_jobs import search_himalayas_jobs


st.set_page_config(page_title="Agente de Vagas", layout="wide")
init_db()
orch = Orchestrator()

st.title("Agente de Prospecção de Vagas")
st.caption("MVP local — busca vagas remotas pela API pública da Himalayas, sem conta ou chave.")

with st.sidebar:
    st.header("Critérios da busca")
    roles_text = st.text_area("Cargos (um por linha)", "Data Project Manager\nTech Project Manager\nData Product Owner")
    roles = [item.strip() for item in roles_text.splitlines() if item.strip()]
    selected_roles = st.multiselect("Cargos incluídos", options=roles, default=roles)

    locations_text = st.text_area("Localizações (uma por linha)", "São Paulo\nRemoto Brasil")
    use_locations = st.checkbox("Incluir localização no texto da busca", value=False)
    keywords_text = st.text_area("Palavras-chave (uma por linha)", "dados\nanalytics\ninteligência artificial")
    use_keywords = st.checkbox("Incluir palavras-chave", value=False)
    keyword_mode = st.radio("Combinação de palavras-chave", ["Qualquer uma (OR)", "Todas (AND)"], disabled=not use_keywords)
    custom_query = st.text_input("Outros termos", placeholder="Ex.: SQL, product analytics")

    countries = {
        "Qualquer país": "",
        "Brasil": "BR",
        "Estados Unidos": "US",
        "Canadá": "CA",
        "Reino Unido": "GB",
        "Portugal": "PT",
        "Alemanha": "DE",
        "Austrália": "AU",
    }
    selected_country = st.selectbox("País de elegibilidade", list(countries), index=1)
    worldwide_only = st.checkbox("Somente vagas abertas mundialmente", value=False)
    seniority = st.multiselect("Senioridade", ["Entry-level", "Mid-level", "Senior", "Manager", "Director", "Executive"])
    employment_types = st.multiselect("Tipo de contrato", ["Full Time", "Part Time", "Contractor", "Temporary", "Intern", "Volunteer", "Other"])
    sort_labels = {
        "Mais recentes": "recent",
        "Mais relevantes": "relevant",
        "Maior salário": "salaryDesc",
        "Menor salário": "salaryAsc",
    }
    sort_label = st.selectbox("Ordenar por", list(sort_labels))
    result_page = st.number_input("Página", min_value=1, max_value=50, value=1, step=1)
    browser_engine = st.radio("Busca alternativa no navegador", ["Google", "Bing"], horizontal=True)

locations = [item.strip() for item in locations_text.splitlines() if item.strip()]
keywords = [item.strip() for item in keywords_text.splitlines() if item.strip()]

tab1, tab2, tab3 = st.tabs(["Pesquisar vagas", "Resultados e cadastro", "Vagas salvas"])

with tab1:
    st.subheader("Vagas remotas na Himalayas")
    st.info("A busca consulta diretamente a API pública da Himalayas. Ela cobre vagas remotas listadas nessa plataforma; não busca em outros sites.")
    if not selected_roles:
        st.info("Adicione ou selecione ao menos um cargo na barra lateral.")
    else:
        for role in selected_roles:
            query_parts = [role]
            if use_locations:
                query_parts.extend(locations)
            if use_keywords and keywords:
                joiner = " OR " if keyword_mode == "Qualquer uma (OR)" else " AND "
                query_parts.append("(" + joiner.join(keywords) + ")")
            if custom_query.strip():
                query_parts.append(custom_query.strip())
            api_query = " ".join(query_parts)
            st.markdown(f"**{role}**")
            st.code(api_query)
            browser_url = (
                "https://www.google.com/search?" if browser_engine == "Google"
                else "https://www.bing.com/search?"
            ) + urlencode({"q": api_query})
            st.link_button(f"Abrir no {browser_engine} — {role}", browser_url)

            if st.button(f"Buscar vagas — {role}", key=f"himalayas_search_{role}_{api_query}"):
                try:
                    with st.spinner("Consultando a API pública da Himalayas..."):
                        data = search_himalayas_jobs(
                            query=api_query,
                            country=countries[selected_country],
                            worldwide_only=worldwide_only,
                            seniority=seniority,
                            employment_type=",".join(employment_types),
                            sort=sort_labels[sort_label],
                            page=int(result_page),
                        )
                    st.session_state.setdefault("himalayas_results", {})[role] = data.get("jobs", [])
                    st.session_state.setdefault("himalayas_totals", {})[role] = data.get("totalCount")
                    st.session_state["himalayas_error"] = ""
                except Exception as exc:
                    st.session_state["himalayas_error"] = str(exc)
                    st.session_state.setdefault("himalayas_results", {}).pop(role, None)

with tab2:
    st.subheader("Resultados da Himalayas")
    st.markdown("Fonte dos anúncios: [Himalayas](https://himalayas.app). As candidaturas devem usar o link da vaga fornecido pela Himalayas.")
    if st.session_state.get("himalayas_error"):
        st.warning(f"Não foi possível consultar a API: {st.session_state['himalayas_error']}")

    results_by_role = st.session_state.get("himalayas_results", {})
    if not results_by_role:
        st.info("Ainda sem resultados. Na aba Pesquisar vagas, clique em ‘Buscar vagas’ para um ou mais cargos.")
    else:
        totals = st.session_state.get("himalayas_totals", {})
        for role, jobs in results_by_role.items():
            with st.expander(f"{role} — {len(jobs)} nesta página; {totals.get(role, 'total desconhecido')} no total estimado", expanded=True):
                if not jobs:
                    st.info("Nenhuma vaga correspondeu aos filtros. Tente retirar palavras-chave ou filtros.")
                for index, job in enumerate(jobs):
                    title = job.get("title") or "Sem título"
                    company = job.get("companyName") or "Empresa não informada"
                    st.markdown(f"**{title}** — {company}")
                    seniority_values = job.get("seniority") or []
                    location_values = job.get("locationRestrictions") or []
                    details = [
                        job.get("employmentType", ""),
                        ", ".join(seniority_values) if isinstance(seniority_values, list) else str(seniority_values),
                        (", ".join(location_values) if isinstance(location_values, list) else str(location_values)) or "Worldwide",
                    ]
                    st.caption(" · ".join(value for value in details if value) or "Worldwide")
                    if job.get("excerpt"):
                        st.write(job["excerpt"])
                    minimum, maximum = job.get("minSalary"), job.get("maxSalary")
                    if minimum is not None and maximum is not None:
                        st.caption(f"Salário: {job.get('currency', '')} {minimum:,.0f}–{maximum:,.0f} / {job.get('salaryPeriod', 'annual')}")

                    apply_link = job.get("applicationLink", "")
                    if apply_link:
                        st.link_button("Ver vaga / candidatar-se via Himalayas", apply_link, key=f"himalayas_link_{role}_{index}")

                    if st.button("Preparar cadastro", key=f"himalayas_prepare_{role}_{index}"):
                        published = job.get("pubDate")
                        published_iso = datetime.fromtimestamp(published, timezone.utc).isoformat() if published else ""
                        st.session_state["job_title"] = title
                        st.session_state["job_company"] = company
                        st.session_state["job_location"] = ", ".join(location_values) if isinstance(location_values, list) else str(location_values)
                        st.session_state["job_url"] = apply_link
                        st.session_state["job_description"] = job.get("excerpt", "")
                        st.session_state["job_published"] = published_iso
                        st.session_state["job_evidence"] = "pubDate fornecida pela API pública da Himalayas" if published_iso else ""
                        st.session_state["job_source"] = "Himalayas"
                        st.rerun()

    with st.form("manual_job_form", clear_on_submit=True):
        title = st.text_input("Cargo *", key="job_title")
        company = st.text_input("Empresa", key="job_company")
        location = st.text_input("Localização / modalidade", key="job_location")
        url = st.text_input("URL direta da vaga *", key="job_url")
        published = st.text_input("Data/hora de publicação/atualização (ISO 8601 com fuso) *", placeholder="2026-12-02T10:30:00-03:00", key="job_published")
        evidence = st.text_input("Evidência da data *", placeholder="Trecho ou URL da página que mostra a data", key="job_evidence")
        description = st.text_area("Descrição", key="job_description")
        save_manual = st.form_submit_button("Inserir no banco")
    if save_manual:
        result = orch.ingest([{
            "title": title,
            "company": company,
            "location": location,
            "url": url,
            "published_at": published,
            "publication_evidence": evidence,
            "source": st.session_state.get("job_source", "Himalayas"),
            "description": description,
        }])
        if result["inserted"]:
            st.success("Registro inserido.")
        elif result["duplicates"]:
            st.warning("Este resultado já existe na base.")
        elif result["rejected_date"]:
            st.error("Informe uma data ISO 8601 com fuso e evidência da data da vaga.")
        elif result["rejected_old"]:
            st.error("A vaga precisa ter sido publicada ou atualizada nas últimas 48 horas para entrar na base.")
        else:
            st.error("Preencha Cargo e URL.")

with tab3:
    st.subheader("Base local de oportunidades")
    jobs = list_jobs()
    if not jobs:
        st.info("Nenhuma vaga registrada ainda. Você pode testar com dados sintéticos abaixo.")
        if st.button("Carregar exemplo sintético"):
            sample_time = datetime.now(timezone.utc).isoformat()
            examples = [
                {"title": "Data Project Manager", "company": "Empresa Fictícia Alfa", "location": "São Paulo / Híbrido", "url": "https://example.com/vaga-data-pm-001", "published_at": sample_time, "publication_evidence": "Registro sintético para demonstração", "source": "Exemplo sintético", "description": "Gestão de projetos de dados, stakeholders, SQL e BI."},
                {"title": "Tech Project Manager", "company": "Empresa Fictícia Beta", "location": "Remoto Brasil", "url": "https://example.com/vaga-tech-pm-002", "published_at": sample_time, "publication_evidence": "Registro sintético para demonstração", "source": "Exemplo sintético", "description": "Gestão de projetos de tecnologia, cloud, riscos e orçamento."},
            ]
            for example in examples:
                orch.ingest([example])
            st.rerun()
    else:
        st.dataframe(jobs, use_container_width=True, hide_index=True)
        st.caption("Os dados ficam em SQLite local (vagas.db). URLs example.com são exemplos fictícios, não vagas reais.")
