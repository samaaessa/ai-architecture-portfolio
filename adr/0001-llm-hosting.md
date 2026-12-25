# ADR-0001: Self-host an open-source LLM

**Status:** Accepted (25 December 2026) · **Principles:** P3, P4 · **Top NFR:** privacy

## Context
The assistant answers customers in Egypt and Saudi Arabia and may read the logged-in customer's own order. That data must stay in the customer's country (P3). We have a platform team that can run its own infrastructure.

## Options
| Option | For | Against |
|---|---|---|
| Managed API | Nothing to operate, strong models, pay per use | Customer data may leave the country; the vendor controls changes and outages |
| **Self-hosted open-source model** | We control privacy, security and model versions; data stays in country | We pay for idle GPUs; outages are ours to fix; Arabic quality must be proven |
| API behind a gateway, self-hosted fallback | Flexible | Two setups to run, and the API path has the same privacy problem |

## Decision
Self-host an open-source model in each country, behind an LLM gateway. We choose control over privacy, security and availability.

## Consequences
- GPU cost is mostly fixed, so the per-request limit (P4) protects capacity rather than a token bill.
- Self-hosting does not give availability by itself. We have to design for it: see ADR-0003.
- The model must pass our Arabic and English evals before release.
- The gateway hides the model from the application, so we can replace it later.

**Revisit if:** the model fails the Arabic evals, or GPUs stay mostly idle.
