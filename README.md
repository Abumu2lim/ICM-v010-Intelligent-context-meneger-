# ICM — Intelligent Context Manager

Local-first Python library for context budgeting, conversation history, long-term memory,
semantic retrieval, and a small FastAPI dashboard.

## Quick start

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -e ".[semantic,tokens,dev]"
icm init
icm dashboard
```

Open http://127.0.0.1:8000.

Configure LM Studio:
- Start the local server in LM Studio.
- Set `ICM_LM_STUDIO_BASE_URL` (default `http://localhost:1234/v1`).
- Set `ICM_LM_STUDIO_MODEL` to the model identifier shown by `/v1/models`.

## Use as a library

```python
from icm import ICM

icm = ICM("./data/icm.sqlite3")
icm.add_memory(
    content="The project uses FastAPI and SQLite.",
    category="project_fact",
    importance=0.9,
)

result = icm.build_context(
    query="What database does the project use?",
    messages=[{"role": "user", "content": "Help me continue the project."}],
    token_budget=12_000,
)
print(result.text)
```

## Ask LM Studio

```python
from icm import ICM
from icm.adapters.lm_studio import LMStudioClient

icm = ICM("./data/icm.sqlite3")
context = icm.build_context(
    query="Explain the current architecture",
    messages=[{"role": "user", "content": "Explain the current architecture"}],
    token_budget=12_000,
)

client = LMStudioClient()
answer = client.chat(context.messages)
print(answer)
```

## Important MVP limitations

- Token counts use `tiktoken`'s `o200k_base` when installed, otherwise a conservative
  character-based estimate. For exact accounting, use the model's actual tokenizer/template.
- The initial semantic backend uses local sentence-transformers embeddings and cosine
  similarity. Cross-encoder reranking is an optional next step; the interface is designed
  to add it without changing the public API.
- Compression is extractive in v0.1: old turns are compacted into a structured summary.
  It does not silently discard the source archive.
- `sqlite-vec` is an optional dependency; this MVP stores vectors as JSON and performs
  cosine ranking in Python for portability. A sqlite-vec backend can replace it later.
- Do not treat a token estimate as a guarantee that a prompt fits. Reserve space for
  chat-template overhead, tool schemas, and model output.

## Safety and privacy

All memory is stored locally in the configured SQLite database. Embedding models are
downloaded on first use unless already cached. Do not put secrets, passwords, API keys,
or sensitive personal data into long-term memory.
