# Runnable PoC – every component, small

A small working version of each component in the [architecture](../docs/02-architecture.md). All customers, orders and policies are made up.

## Run it
Needs Python 3.10+ and a free Gemini API key from Google AI Studio.

```powershell
cd poc
pip install -r requirements.txt
copy .env.example .env
notepad .env
streamlit run app.py
```

Paste the key after `GEMINI_API_KEY=` in `.env`. That file is ignored by Git and must never be committed. The first start takes longer because Docling prepares the policies.

## Tests
- `python -m pytest -q`: 20 component checks, with no key needed.
- `python run_evals.py`: 10 end-to-end cases with the real model. It writes [eval_report.md](eval_report.md).

## Components

| Component | File | In this demo |
|---|---|---|
| Shop App | `app.py` | Streamlit chat, orders and recommendations |
| Identity Provider (SSO) | `identity.py` | Signed login with a role and country |
| Chat API | `chat_api.py` | Checks the login; 10 messages a minute per customer |
| Safety Guardrail | `guardrail.py` | Pattern rules for attacks, personal data and refund promises, on input and output |
| Assistant Service | `assistant.py` | Completes the question from the history, searches, runs the allowed tools. The customer confirms a refund request before it's sent |
| LLM Gateway | `gateway.py` | One entry point, with token limits per request and per run. If the main model is busy, it tries the next one |
| LLM Server | (external) | Gemini stands in for the self-hosted model |
| Embedding and Reranker Service | `embeddings.py` | Gemini embeddings; the reranker adds a keyword score |
| Vector Database | `vector_db.py` | Qdrant in memory, filtered by country and language |
| PostgreSQL | `store.py` | SQLite: history with a sliding window and summary, refund requests, document registry |
| Orders System, CRM | `systems.py` | Sample data, read-only |
| Fallback Assistant | `fallback.py` | Fixed flows with no language model |
| Recommendation Service | `recommendations.py` | "Bought together" plus recently viewed products |
| Refund Review Console | `app.py` | Needs a Support Agent login to approve or reject |
| Ingestion Pipeline | `ingestion.py` | Docling Hybrid Chunker → candidate version → Policy Owner approval → live, with rollback |
| Eval Pipeline | `eval_pipeline.py` | 8 golden questions, a 95% gate, a check for harmful text, and the LLM judge |
| Monitoring | `monitoring.py` | Speed, fallbacks, drift, feedback, judge samples and cases for review |

`platform_setup.py` connects them.

## What is simpler than the design
- **The model is Gemini, not self-hosted.** Only made-up data is sent, so it doesn't break the rule that real customer data stays in its country.
- **The judge** is a different Gemini model. The design uses a different model family.
- **The guardrail** knows common attack phrases, so a clever one could pass. The stronger protection is permissions: the assistant has no way to approve a refund or open another customer's order.
- **The Fallback Assistant** covers policies, order status and refund status. The design ([ADR-0003](../adr/0003-gpu-outage-fallback.md)) also lets it submit refund requests with a fixed form; here it offers a support agent instead.
- **Offering a support agent** is only a message, because no live chat with a person is connected.
- **One process** runs both countries, separated by a filter. The design runs a separate region for each.
- **The model returns an intent** and the code runs the matching tool; it doesn't call tools itself.
