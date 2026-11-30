# 📚 askdocs-rag

[![CI](https://github.com/rajumuke-dev/askdocs-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/rajumuke-dev/askdocs-rag/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/rajumuke-dev/askdocs-rag?style=social)](https://github.com/rajumuke-dev/askdocs-rag/stargazers)

A small, dependency-light **RAG (Retrieval-Augmented Generation)** service: upload your documents, ask questions, and get answers that **cite the passages they came from**. Works with any OpenAI-compatible LLM (Large Language Model) endpoint such as OpenAI, Ollama, vLLM or LM Studio. With no LLM configured, it still works in extractive mode, returning the best-matching passage.

It is the retrieval component of the upcoming **IncidentPilot** project (runbook search for on-call agents).

![askdocs-rag answering a question from an uploaded runbook with a cited source](docs/demo.gif)

<sub>Real run of the Docker image in extractive mode (no LLM configured) against <a href="examples/runbook.md">examples/runbook.md</a>.</sub>

## ✨ Features

- **BM25 (Best Matching 25) retrieval** implemented in ~40 lines, no vector database or ML (Machine Learning) libraries needed
- Overlapping chunking, so answers spanning a chunk boundary are not lost
- **Cited answers**: numbered passages are sent to the LLM, which cites them as `[1]`, `[2]`
- **Prompt-injection aware**: passages are labelled untrusted data and the model is told never to follow instructions inside them
- Never calls the LLM when nothing relevant was retrieved, so the model has nothing to hallucinate from
- Input limits: 1 MB UTF-8 documents, safe document names, 1–10 passages per question
- Fully tested without an API key; the LLM is injected and faked in tests

## 🚀 Quick start

```sh
pip install -r requirements.txt
uvicorn app.main:app                        # extractive mode

# or generative mode with a local model
ollama pull qwen2.5:0.5b
LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=qwen2.5:0.5b uvicorn app.main:app
```

```sh
curl -T runbook.md http://localhost:8000/documents/runbook.md
curl -s http://localhost:8000/ask -H 'content-type: application/json' \
  -d '{"question": "How do I rotate the TLS certificate?"}'
```

Real run against [`examples/runbook.md`](examples/runbook.md) with a local `qwen2.5:0.5b` model through Ollama (passage text shortened):

```json
{
  "answer": "6",
  "mode": "generative",
  "sources": [
    {"id": 1, "source": "runbook.md", "text": "# Payments service runbook ## TLS certificate rotation The p..."}
  ]
}
```

Asking about something not in the documents returns `"I don't know: no relevant passages were found."` without calling the LLM.

## 🐳 Docker

```sh
docker build -t askdocs-rag . && docker run -p 8000:8000 askdocs-rag
```

## ⚙️ Configuration

| Variable | Default | Purpose |
|---|---|---|
| `LLM_BASE_URL` | unset (extractive mode) | OpenAI-compatible base URL, for example `http://localhost:11434/v1` |
| `LLM_MODEL` | `llama3.2` | Model name |
| `LLM_API_KEY` | unset | Sent as a Bearer token when set; read from the environment only |

## 🔌 API

| Method | Path | Description |
|---|---|---|
| `PUT` | `/documents/{name}` | Upload or replace a UTF-8 text/Markdown document |
| `POST` | `/ask` | `{"question": "...", "k": 4}` returns `{answer, mode, sources[]}` |
| `GET` | `/health` | Status, number of indexed passages, whether an LLM is configured |

Interactive docs: `http://localhost:8000/docs`.

## 🧭 Design notes

- The index is in memory: simple and fast for a few thousand documents. Persistence and hybrid (keyword + embedding) search are planned.
- BM25 parameters `k1=1.5`, `b=0.75` follow the standard Okapi BM25 defaults.
- `temperature=0` keeps answers repeatable.

## 🛠️ Development

```sh
pip install -r requirements-dev.txt
ruff check . && ruff format --check . && pytest -q
```

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=rajumuke-dev/askdocs-rag&type=Date)](https://star-history.com/#rajumuke-dev/askdocs-rag&Date)

## 📄 License

[MIT](LICENSE)
