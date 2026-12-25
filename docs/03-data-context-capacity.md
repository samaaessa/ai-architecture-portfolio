# Section C – Data, Context Engineering and Capacity

All traffic, price and speed figures are planning assumptions. A load test must confirm them before launch.

## 1. Preparing the documents

| Topic | Design |
|---|---|
| Parsing and chunking | Docling with its [Hybrid Chunker](https://docling-project.github.io/docling/concepts/chunking/#hybrid-chunker). It splits by document structure first, then splits chunks that are too long and merges small neighbours under the same heading, so each rule stays whole. Maximum 400 tokens. |
| Metadata on every chunk | document ID, version, country, language, section heading, effective date, status |
| Metadata sync | PostgreSQL holds the document registry and is the source of truth. The live index switches only after the Policy Owner approves; replaced versions are marked `retired`. |
| Model pinning | The embedding model, its tokenizer, the reranker, the LLM and the prompts each have a fixed version. Changing the embedding model means building a new index, never mixing two. |
| Search | Hybrid (meaning + keywords) with BGE-M3, filtered by country and version, top 20, then reranked to the best 5 |

## 2. Conversation history

PostgreSQL stores every turn. The model sees only a **sliding window**: the last 4 turns in full, plus a short summary of the older ones.

- **When:** older turns are summarised once the window is full, after the reply is sent, so the customer doesn't wait.
- **Kept outside the summary:** order number, country and refund request status live in their own columns, because a summary can lose or change them.

```sql
conversations(id, customer_id, country, summary, summary_upto_turn, order_id, created_at)
messages(id, conversation_id, turn_no, role, content_masked, sources, model_version, created_at)
refund_requests(id, conversation_id, customer_id, order_id, reason, status, decided_by, decided_at)
documents(id, version, country, language, effective_date, status, approved_by)
```

| Part of the prompt | Token limit |
|---|---|
| Instructions | 500 |
| Summary of older turns | 300 |
| Last 4 turns | 800 |
| 5 policy chunks | 2,000 |
| Order data and current question | 300 |
| **Input total** | **3,900 (limit 4,000)** |
| Answer | 400 maximum |

## 3. Latency budget (P95)

| Step | Time |
|---|---|
| Network | 100 ms |
| Chat API: session and rate limit | 30 ms |
| Safety Guardrail: input | 100 ms |
| PostgreSQL: load history | 20 ms |
| LLM: condense into a full question (skipped on the first message) | 500 ms |
| Embed and search | 80 ms |
| Rerank | 150 ms |
| LLM Gateway and queue | 150 ms |
| LLM: read the prompt, first words | 600 ms |
| Safety Guardrail: output, sentence by sentence | 100 ms |
| **First words** | **1.83 s (target 2 s)** |
| Rest of a typical 250-token answer at 60 tokens/s | 4.17 s |
| **Full answer** | **6.0 s (target 6 s, no margin)** |

Condensing is the first step to optimise, because it is the slowest one before the search. A smaller model could do it.

**Recommendations have their own budget of 100 ms:** network 30, read features 10, transform features 5, score products 30, spare 25. Heavy features are calculated nightly, so only "products just viewed" is transformed while the customer waits.

## 4. When something fails

| Failure | What the customer gets |
|---|---|
| LLM Server or GPUs | Fallback Assistant on CPU, then a human agent |
| Vector Database | Fallback Assistant flows for the common policies |
| Reranker | Search results without reranking |
| Orders System | Policy answers still work; order questions get "try again later" and a human agent |
| PostgreSQL | No refund requests; the current question is answered without history |
| Recommendation Service | Best-sellers |

## 5. Capacity

**From customers to chats.** Opening the app and starting a support chat are different things, and each one sizes a different part of the system. We treat all 2 million customers as monthly active, which is the cautious choice.

| Step | Assumption | Per day | What it sizes |
|---|---|---|---|
| Customers who open the app | 15% of monthly active users (typical e-commerce range: 10–20%) | 300,000 | Recommendation Service |
| Customers who start a chat | 1 in 10 of those visitors (our assumption) | 30,000 | LLM Server |

- **Recommendations:** 300,000 visitors × 10 product views, with 15% in the busiest hour = **125 requests/s**. This is a small model on CPU, so it needs no GPU.
- **Chats:** we size the GPUs for the busiest hour rather than the average.

| Visitors who start a chat | Chats per day | Messages per day | Busiest hour, both countries | Egypt (60%) |
|---|---|---|---|---|
| **1 in 10 (plan)** | 30,000 | 120,000 | 5 messages/s | 3 messages/s |
| 1 in 3 (White Friday) | 100,000 | 400,000 | 16.7 messages/s | 10 messages/s |
| 2 in 3 (stress case) | 200,000 | 800,000 | 33.3 messages/s | 20 messages/s |

*Assumes 4 messages per chat and 15% of the day's messages in the busiest hour.*

**GPU memory**, for a 14B open-source model (Qwen2.5-14B as the reference) on a 48 GB GPU:

- KV cache per token: 2 × 48 layers × 8 heads × 128 × 2 bytes = **192 KiB**
- KV cache per request: 4,400 tokens × 192 KiB = **0.81 GiB**
- Room for KV cache: 43.2 GB usable − 15 GB weights (8-bit) − 2 GB overhead = **26 GB, or about 30 requests at once**
- Needed in Egypt's busiest hour: 3 messages/s × 6 s = **18 at once**

Memory is not the tight spot. **Reading the prompts is:** 3 messages/s × 4,000 tokens = 12,000 tokens/s. We therefore cache the shared instructions and must measure this rate in the load test.

| Per country | Hardware | Why |
|---|---|---|
| LLM Server | 2 × 48 GB GPU | One can fail and the other continues |
| Embedding and Reranker Service | 1 × 24 GB GPU | Kept apart, so it doesn't slow the LLM |
| Everything else, including the Fallback Assistant | CPU nodes | Independent of the GPUs |

**White Friday:** Egypt needs about 60 requests at once, which is all the memory of two GPUs with no spare. We add GPUs for the week, limit requests per customer, and send the overflow to the Fallback Assistant.

**Monthly cost, both countries:** GPUs $7,000 (at $2.00 per hour for 48 GB and $0.80 for 24 GB) + CPU, databases and storage $3,000 = **about $10,000, or $0.011 per chat**. The cost is mostly fixed: with half the chats, each one costs about twice as much.
