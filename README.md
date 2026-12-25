# AI Architecture Portfolio

My capstone for the **AI Architecture Design** course (MLOps MENA Academy): one scenario, designed end to end.

## Scenario
The course defines the domain: **E-Commerce & Marketing Automation**. The company, goals and numbers below are my own assumptions, so the decisions have something concrete to trade off against.

**The company:** a fictional e-commerce retailer selling online in **Egypt and Saudi Arabia**, with about **2 million customers**.

**The problem:** customers wait for support to answer questions about policies and refunds, and everyone sees the same products whatever they are interested in.

**What the AI does**
- **Policy and refund assistant:** answers questions in Arabic and English from approved policy documents, checks the logged-in customer's own orders, submits a refund request once the customer confirms, and shows its status.
- **Recommendations:** suggests products in real time while the customer browses.

**What stays with people:** a support agent approves or rejects every refund request.

**Planned for Round 2:** agents that draft marketing campaigns, with a marketer approving every message.

## Business goals
| ID | Goal | Target (12 months) |
|----|------|--------------------|
| G1 | **Grow revenue** (top priority) | +15% revenue per customer compared with the holdout group |
| G2 | Resolve policy and refund questions faster | 60% resolved without waiting for a person |
| G3 | Keep customer trust and comply in both countries | Zero privacy incidents |
| G4 | Keep AI cost predictable | Monthly AI cost within 10% of plan |

## Assumptions
- **Hosting:** customer data, the model, the databases and the logs run in each country: Egyptian customer data in Egypt, Saudi customer data in Saudi Arabia.
- **Two privacy laws:** Egypt's Personal Data Protection Law (Law No. 151 of 2020) and Saudi Arabia's PDPL. Both restrict sending personal data abroad.
- **Languages:** Arabic, including Egyptian and Saudi dialects, plus English.
- **Team:** a large platform team that can run its own infrastructure, including self-hosted models.
- All numbers are illustrative course targets, not real company data.

## How to read this repo
| Folder | What's inside |
|--------|---------------|
| [docs/](docs/) | The design, section by section. Start with [01-framing.md](docs/01-framing.md). |
| [adr/](adr/) | Architecture Decision Records, one decision per file. |
| [diagrams/](diagrams/) | Exported images plus the editable `.drawio` sources. |
| [capstone/](capstone/) | [Architecture document](capstone/architecture-document.pdf) and [walkthrough slides](capstone/walkthrough-slides.pdf). |
| [poc/](poc/) | A small working version of [every component](poc/README.md#components), with 10 test cases ([latest results](poc/eval_report.md)). |

**Demo video:** [Walkthrough (4:46)](https://drive.google.com/file/d/1MJlwog6U8Ipqbl71b7VQUaD-kkn4H4Y1/view?usp=sharing) · [Full version (10:43)](https://drive.google.com/file/d/1g1f4bIxksLLU2OT-hJhI1sx1HofleAjo/view?usp=sharing)

**Earlier version:** the original Session 1 work is on the [session-1 branch](https://github.com/samaaessa/ai-architecture-portfolio/tree/session-1).

## Progress
| Section | Status |
|---------|--------|
| A. Framing, governance and ADRs | [Done](docs/01-framing.md) |
| B. Architecture and C4 diagrams | [Done](docs/02-architecture.md) |
| C. Data, context and capacity sizing | [Done](docs/03-data-context-capacity.md) |
| D. Security, evals and feedback loop | [Done](docs/04-security-evals-feedback.md) |
| E. Agentic-ready extension hooks | [Done](docs/05-agentic-hooks.md) |
| Runnable PoC | [100% of the 10 test cases passed](poc/eval_report.md) |
| Demo video | Done |
