# Universal AI RAG & Analytics Assistant

A local-first AI application that combines retrieval-augmented generation (RAG), document intelligence, natural language-to-SQL analytics, and human-assisted policy analysis in a single Streamlit interface.

**Python · Streamlit · Ollama · Qwen · ChromaDB · SQLite · Pandas · SQLGlot · Plotly**

## Business problem

Business information often lives across policy documents, reports, spreadsheets, and other disconnected sources. Finding relevant information and translating it into reliable numerical analysis can require significant manual effort. This project brings document retrieval and structured analytics together while separating AI-generated suggestions from deterministic calculations.

## Key features

- **Document ingestion:** PDF, DOCX, TXT and supported public HTML websites.
- **Knowledge base:** text chunking, source metadata, persistent vector storage and source management.
- **Semantic retrieval:** local embeddings, similarity search and source filtering.
- **Document Q&A:** grounded answers with source citations and conversational context.
- **Structured analytics:** CSV and XLSX ingestion, dataset profiling, natural language-to-SQL, query review, charts and CSV export.
- **Hybrid analytics:** combine retrieved policy information with structured data to calculate policy compliance and excess expenditure.
- **Assisted automation:** automatic operation detection, AI-suggested column mappings, cited rate suggestions, session-level reuse of verified mappings and manual overrides.
- **Evaluation and safeguards:** retrieval and citation checks, SQL validation, read-only execution controls and audit exports.

## Architecture

```mermaid
flowchart TD
    A[Documents and public HTML] --> B[Extract text and metadata]
    B --> C[Chunk text]
    C --> D[Local embeddings]
    D --> E[(ChromaDB)]
    Q[User question] --> R[Route selection]
    R --> F[Semantic retrieval]
    E --> F
    F --> G[Local LLM: grounded answer and citations]
    S[CSV or XLSX] --> T[Dataset and schema profiling]
    R --> U[SQL planning]
    T --> U
    G --> H[Hybrid policy mapping]
    T --> H
    H --> I[User verifies parameters]
    I --> J[Deterministic policy SQL compiler]
    U --> K[SQL validation and review]
    J --> K
    K --> L[(Read-only SQLite execution)]
    L --> M[Results, charts and exports]
    G --> N[Document answer]
```

## Technology stack

| Layer | Technology |
|---|---|
| Interface | Streamlit |
| Local language model | Ollama, Qwen 3.5 4B via custom `rag-assistant` model |
| Embeddings | `nomic-embed-text` |
| Vector storage | ChromaDB |
| Document processing | PyMuPDF, python-docx, Requests, BeautifulSoup |
| Structured data | Pandas, NumPy, openpyxl |
| SQL analytics | SQLite, SQLGlot |
| Visualization | Plotly |

## Getting started

### Prerequisites

- Python 3.10 or newer recommended (use a version compatible with the installed dependencies).
- [Ollama](https://ollama.com/) installed and running.
- Sufficient RAM and storage for the local models. GPU acceleration is optional and hardware-dependent.

### Installation

Clone or download this repository, then open a terminal in the project directory.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On macOS/Linux, activate with `source venv/bin/activate` instead.

### Configure local models

```bash
ollama pull qwen3.5:4b
ollama pull nomic-embed-text
ollama create rag-assistant -f Modelfile
```

### Run the application

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit (typically `http://localhost:8501`). No paid LLM API key is required. Model downloads and website ingestion require internet access.

## Application walkthrough

| Page | Purpose |
|---|---|
| Knowledge Base | Ingest documents, inspect chunks and manage indexed sources |
| Semantic Search | Retrieve relevant passages using embedding similarity |
| Question Answering | Generate document-grounded answers with citations |
| AI Chat | Ask follow-up questions using conversational context |
| Analytics & Hybrid | Upload tabular data, generate and review SQL, combine policy evidence with data |
| Evaluation | Inspect retrieval, citation and analytics audit information |

## Example business use case: travel expense compliance

The included synthetic HR handbook specifies a domestic hotel reimbursement limit of INR 4,000 per night. The employee expenses dataset contains travel scope, nights and actual hotel expenses.

1. Index `sample_data/HR_Handbook.pdf` in the Knowledge Base.
2. Upload `sample_data/employee_expenses.csv` in Analytics & Hybrid.
3. Select Hybrid and ask: **Which employees exceeded the domestic hotel reimbursement limit, and by how much?**
4. Enter the policy question: **What is the domestic hotel reimbursement limit per night?**
5. Prepare the analysis, verify suggested rate, columns, scope and operation, then compile and execute the reviewed SQL.

The deterministic compiler calculates allowable expenditure as nights multiplied by the verified rate, and identifies positive excess only within the selected policy scope.

| Analysis | Expected result on synthetic sample |
|---|---|
| Employees exceeding limit | Ravi: INR 3,000; Kabir: INR 2,000 |
| Total excess | INR 5,000 |
| Distinct violators | 2 |
| Department with highest excess | Sales: INR 5,000 |
| Violation rate (eligible records) | 40% |
| Compliant employees | Asha, Meera, Isha |
| Total allowable reimbursement | INR 36,000 |

These are demonstration results, not findings about a real organization. The policy compiler supports seven operations for rate-times-quantity policies. Verified mappings can be reused within a session; users must review new question scope and grouping.

## Sample data

| File | Demonstration |
|---|---|
| `HR_Handbook.pdf` | HR and travel policy Q&A |
| `Retail_Report.docx` | Business report retrieval |
| `IT_Support_FAQ.txt` | Knowledge-base Q&A |
| `retail_sales.csv` | Revenue and regional SQL analytics |
| `employee_expenses.csv` | Hybrid policy compliance |
| `business_data.xlsx` | Multi-sheet spreadsheet analytics |

All listed sample data is synthetic. Keep private uploads and local vector database files outside version control.

## Project structure

```text
Universal-AI-RAG-Assistant/
├── app.py
├── requirements.txt
├── Modelfile
├── README.md
├── .gitignore
├── modules/
│   ├── __init__.py
│   ├── document_loader.py
│   ├── text_chunker.py
│   ├── vector_store.py
│   ├── retrieval.py
│   ├── rag_pipeline.py
│   ├── conversation.py
│   ├── analytics.py
│   ├── evaluation.py
│   ├── policy_sql.py
│   └── policy_auto.py
├── sample_data/
├── docs/
└── screenshots/
```

## Testing and reliability

Development included document ingestion, retrieval, citation checks, SQL security tests, unsupported-question handling and hybrid calculation regression tests.

- Seven policy calculation operations passed the user's Phase 9.5 manual regression checks.
- Phase 9.6 live usability checks passed automatic mapping, cached mapping reuse and automatic operation selection (3 of 4 targeted checks). The grouping-change check was partial because the parameter form reset.
- Offline calculation tests and simulated mappings are not equivalent to end-to-end live LLM validation.

The design uses deterministic SQL for supported policy calculations rather than relying on an LLM to perform arithmetic. SQL validation and execution restrictions reduce risk but do not guarantee semantic correctness or production-grade security.

## Known limitations

- Local LLM answers and SQL suggestions can be inaccurate; citations and query results require review.
- Hybrid policy analysis requires human confirmation and currently supports rate-times-quantity rules, not arbitrary policy logic.
- Mapping reuse is session-scoped. A new dataset or policy may require fresh mapping; grouping changes can reset the parameter form.
- Automatic operation detection uses common question patterns; unfamiliar phrasing may require manual selection.
- Scanned PDFs without extractable text require external OCR. Website ingestion is limited to supported public HTML pages.
- Website safety checks, prompt-injection mitigations and SQL restrictions are prototype safeguards, not a comprehensive production security boundary.
- Local inference performance varies with hardware, model and context size. The application is not a hosted multi-user service.

## Learning outcomes

This project demonstrates practical experience with RAG architecture, local LLM integration, semantic retrieval, schema-aware SQL generation, business KPI analysis, deterministic calculation design, human-in-the-loop AI, evaluation, caching and iterative reliability debugging.

## Application Screenshots

### 1. Knowledge Base
![Knowledge Base](screenshots/01_knowledge_base.png)

### 2. Semantic Search
![Semantic Search](screenshots/02_semantic_search.png)

### 3. RAG Question Answering
![RAG Question Answering](screenshots/03_rag_question_answering.png)

### 4. Conversational AI
![Conversational AI](screenshots/04_conversational_ai.png)

### 5. Structured Analytics
![Structured Analytics](screenshots/05_structured_analytics.png)

### 6. Automated Policy Mapping
![Policy Mapping](screenshots/06_hybrid_policy_mapping.png)

### 7. Hybrid Analytics Results
![Hybrid Analytics](screenshots/07_hybrid_analytics_results.png)

### 8. Evaluation and Security
![Evaluation and Security](screenshots/08_evaluation_security.png)

---

## Testing Report

Detailed documentation of functional testing, regression
testing, reliability improvements, security controls,
and known limitations.

[View Complete Testing Report](docs/TESTING_REPORT.md)

---

## Author

**Pranay Gaur** — Data Analytics and Business Intelligence portfolio project.

[GitHub profile](https://github.com/thepranaygaur)
