# Universal AI RAG & Analytics Assistant — Testing Report

## 1. Scope and methodology

This report summarizes development-stage testing through Phase 9.6, using synthetic documents and structured datasets. Results are based on developer-reported local application tests and previously reported offline checks. They are not an independently reproduced final release certification. Historical test runs overlap and must not be added together to calculate an overall pass rate.

## 2. Test environment

- Windows, Python, Streamlit, Ollama, Qwen3.5 4B, nomic-embed-text, ChromaDB and SQLite.
- Synthetic HR handbook, retail report, IT FAQ, retail sales and employee expenses datasets.
- Manual functional testing, expected-result comparisons, SQL safety checks and offline deterministic compiler tests.

## 3. Functional coverage

| Component | Coverage | Reported outcome |
|---|---|---|
| Document ingestion | PDF, DOCX, TXT, website ingestion | Development tests passed; arbitrary websites and scanned PDFs not guaranteed |
| Retrieval and RAG | Semantic retrieval, source citations, unsupported questions | Functional; citation integrity does not establish factual correctness |
| Conversational AI | Contextual follow-up questions | Functional; final comprehensive regression not recorded |
| Structured analytics | CSV/XLSX, SQL generation, results, charts and exports | Functional; earlier semantic SQL failures addressed iteratively |
| SQL safety | Read-only restrictions, invalid SQL and destructive statements | DELETE rejection confirmed in Phase 9.2; complete final security regression not recorded |
| Hybrid analytics | Policy evidence, scope, rate, quantity and deterministic SQL | Seven operations reported successful in Phase 9.5 |
| Evaluation | Citation checks, retrieval metrics and audit exports | Functional; semantic relevance requires human judgment |

## 4. Hybrid analytics reference cases

Policy: domestic hotel reimbursement capped at INR 4,000 per night. Expected outputs for the synthetic employee expenses dataset:

| ID | Operation | Expected result | Phase 9.5 reported outcome |
|---|---|---|---|
| B1 | violations | Ravi: INR 3,000; Kabir: INR 2,000 | Pass |
| B2 | total_excess | INR 5,000 | Pass |
| B3 | distinct_violators | 2 | Pass |
| B4 | excess_by_group | Sales: INR 5,000 | Pass |
| B5 | violation_rate | 40% of eligible domestic expense records | Pass |
| B6 | compliant | Asha, Meera, Isha | Pass |
| B7 | allowed_total | INR 36,000 | Pass |

These outcomes were reported after selecting and verifying the appropriate parameters and operation. They do not establish fully autonomous policy interpretation.

## 5. Phase 9.6 usability regression

| Test | Behavior | Reported result |
|---|---|---|
| T1 | Initial automatic mapping | Pass |
| T2 | Reuse verified mapping | Pass |
| T3 | Automatic operation detection | Pass |
| T4 | Change grouping from employee to department | Partial: parameter window reset |

Three of four targeted usability tests passed; one was partial. The grouping reset root cause remains unverified. Manual correction remains available. No complete post-9.6 end-to-end regression is claimed.

## 6. Reliability improvements

- Earlier LLM-generated SQL sometimes omitted scope or positive-excess filters. A deterministic compiler was introduced for supported rate-times-quantity policies.
- Strict evidence matching blocked valid policy answers in live testing. Human verification was introduced as a fallback rather than bypassing evidence checks silently.
- Repeated manual parameter entry reduced usability. Phase 9.6 introduced automatic suggestions and session-scoped verified mapping reuse.
- SQL review, schema checks and read-only execution controls reduce execution risk but do not guarantee semantic correctness.

## 7. Known limitations

- Local small-model outputs may be incorrect, truncated or ambiguous.
- Human confirmation is required for policy parameters; operation and grouping suggestions can require correction.
- Parameter cache is session-scoped. Grouping changes can reset the verification window.
- Deterministic policy compilation supports rate-times-quantity rules, not arbitrary policy logic.
- Retrieval similarity and citation integrity are not proof of factual accuracy.
- Scanned PDFs require OCR, which is not implemented. Website ingestion has limited safeguards and is not production-hardened against SSRF or DNS rebinding.
- SQL security controls are defense-in-depth, not a formal security certification.
- Performance depends on hardware, model, context size and dataset. No generalized latency or scalability benchmark is claimed.
- Fresh-environment installation, unseen schema coverage and full final regression remain to be independently verified.

## 8. Release assessment

Suitable as a local portfolio prototype demonstrating document intelligence, structured analytics and human-assisted hybrid policy analysis. Not represented as a production-ready or fully autonomous decision system. Future work should prioritize automated regression fixtures, unseen-schema testing, grouping-state handling and stronger ingestion security.
