# MVP — Agente local de prospecção de vagas

## Objetivo desta primeira entrega
- Gerar consultas direcionadas para Google e Bing.
- Buscar e mostrar vagas remotas dentro do app pela API pública da Himalayas.
- Permitir registrar vagas selecionadas em SQLite local.
- Normalizar URLs e reduzir duplicidades.
- Guardar oportunidades em SQLite local.
- Exibir a base em uma interface Streamlit.

Esta versão **não faz scraping de páginas de resultados**. Ela consulta a API pública de vagas da Himalayas, que não exige cadastro, pagamento ou chave de API. A API cobre vagas remotas publicadas na Himalayas, aplica limites compartilhados a chamadas sem chave e exige atribuição visível à Himalayas. Consulte os [termos e a documentação da API](https://himalayas.app/docs/remote-jobs-api).

## Requisitos
- Python 3.11 ou superior (Python 3.13 deve funcionar).
- Mac com terminal.

## Execução no macOS
```bash
cd mvp_vagas_orquestrador
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

O Streamlit abrirá o app no navegador, normalmente em http://localhost:8501.

## Resultados dentro do app
Configure os cargos e filtros na barra lateral e clique em **Buscar vagas**. Os anúncios aparecem na aba **Resultados e cadastro**, com a opção de abrir a vaga pela Himalayas e preparar seu cadastro local. A busca alternativa do Google/Bing abre somente no navegador.

## Dados e privacidade
- `vagas.db` é criado localmente ao iniciar a aplicação.
- A base local não é enviada para nuvem. As consultas de busca são enviadas à API da Himalayas.
- As vagas de exemplo usam `example.com` e são inteiramente fictícias.
- Não insira dados pessoais de terceiros nesta fase.

## Próximas etapas
1. Validar geração de consultas e deduplicação.
2. Adicionar critérios de relevância por perfil.
3. Avaliar métodos permitidos de coleta automatizada por fonte.
4. Só então considerar integração opcional com modelo de IA.
