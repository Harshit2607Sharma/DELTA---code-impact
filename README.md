# DELTA — Graph-Driven Code Impact Analysis Engine

DELTA is a static analysis engine that builds a function-level dependency graph
across multi-language repositories and enables automated impact analysis when
source code changes. Ask what breaks, trace blast radius, and surface downstream
dependencies — in plain English.

---

## Features

- **Two analysis modes**
  - **Full Analysis** — builds the complete dependency graph of an entire repository
  - **Impact Analysis** — builds only the subgraph affected by a set of changed files,
    marking nodes as `MODIFIED`, `ADDED`, or `DELETED` and surfacing downstream breakage
- **Multi-language** — Python, JavaScript, TypeScript, Go, Ruby, C#, C++ (via Tree-sitter + multilspy)
- **LSP-based cross-reference resolution** — real Language Server Protocol servers resolve
  `CALLS`, `IMPORTS`, `INHERITS`, `INSTANTIATES` relationships across files
- **LLM-powered queries** — Llama 3.3 70B (Azure) turns plain English into Cypher,
  with a two-stage pipeline: direct Cypher generation first, vector search fallback if needed
- **Semantic similarity search** — Sentence Transformers embed every node;
  cosine similarity surfaces the best matching node when exact names are unknown
- **FastAPI backend** with async graph building and real-time status polling
- **Next.js frontend** with mode toggle, changed-file input, and impact-aware chat interface
- **CI/CD** via GitHub Actions — test, lint, deploy on every push and pull request

---

## Technologies

| Layer | Stack |
|---|---|
| Backend | Python, FastAPI |
| Parsing | Tree-sitter, multilspy (LSP) |
| Graph DB | Neo4j with APOC |
| AI / NLP | LangChain, Sentence Transformers, Llama 3.3 70B (Azure AI) |
| Frontend | Next.js 15, TypeScript, Tailwind CSS |
| CI/CD | GitHub Actions |

---

## Setup

### Prerequisites
- Neo4j instance (local or cloud) with APOC plugin enabled
- Azure AI / GitHub Models token for Llama 3.3 70B
- Python 3.12+, Node.js 18+

### Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Create `backend/codebase/.env`:
```
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password
AZURE_OPENAI_API_KEY=your_azure_token
```

### Frontend
```bash
cd frontend_new
npm install
```

---

## Running

```bash
# Terminal 1 — Backend
cd backend
source venv/bin/activate
python3 -m api

# Terminal 2 — Frontend
cd frontend_new
npm run dev
```

Open http://localhost:3000.

---

## Usage

### Full Analysis
1. Select **Full Analysis** (default)
2. Paste a GitHub URL or local path
3. Click **Run Full Analysis**
4. Once complete, ask questions like:
   - *"Which functions call authenticate()?"*
   - *"Show all classes that inherit from BaseModel."*
   - *"What does the process_request function do?"*

### Impact Analysis
1. Select **Impact Analysis**
2. Paste the repository URL
3. Paste the paths of changed files (one per line)
4. Click **Run Impact Analysis**
5. Once complete, ask questions like:
   - *"What functions are affected by the changed files?"*
   - *"Show the blast radius of these changes."*
   - *"Which classes break if I modify this file?"*

---

## Languages Supported

Python · JavaScript · TypeScript · Go · Ruby · C# · JSX · TSX

(via Microsoft multilspy Language Server Protocol integration)

---

## Architecture

```
GitHub URL / local path
        │
   graph_builder.py
   ├── Full mode  → ProjectGraphCreator
   │               ├── TreeSitterHelper (AST parse, 8 languages)
   │               └── LspQueryHelper  (cross-file references)
   └── Diff mode  → ProjectGraphDiffCreator
                    ├── TreeSitterHelper (changed files only)
                    ├── LspQueryHelper  (downstream references)
                    └── MODIFIED / ADDED / DELETED node tagging
                            │
                     Neo4jManager (APOC batch insert + embeddings)
                            │
                    FastAPI /query endpoint
                            │
                    ai2.py  (mode-aware dual prompt pipeline)
                    ├── Full prompt   → general Cypher generation
                    ├── Impact prompt → blast-radius Cypher generation
                    └── Vector fallback (cosine similarity → retry)
```
