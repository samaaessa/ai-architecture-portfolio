# ADR-0002: Separate vector database, chat history in PostgreSQL

**Status:** Accepted (25 December 2026) · **Principles:** P3 · **Top NFR:** correct answers

## Context
Policy documents need semantic and keyword search. Chat history needs reliable, ordered records per conversation. These are different workloads.

## Options
| Option | For | Against |
|---|---|---|
| pgvector in PostgreSQL | One system to run, back up and secure | Search load and index rebuilds share resources with live chats |
| **Separate vector database (Qdrant, self-hosted)** | Search scales and is rebuilt without touching chats; built-in metadata filters and hybrid search | A second system to run, and it must be kept in sync with the source documents |
| Managed vector database | Nothing to operate | Another vendor, and another data-location review |

## Decision
Qdrant stores the policy chunks. PostgreSQL stores chat history, refund requests and the document registry.

## Consequences
- PostgreSQL is the source of truth for document versions. Qdrant can always be rebuilt from it.
- Each chunk carries its document ID, version, country, language and effective date, so an old policy is never served.
- Customer data is never written to Qdrant.

**Revisit if:** the document set stays small and running a second system costs more than it gives. pgvector would then be enough.
