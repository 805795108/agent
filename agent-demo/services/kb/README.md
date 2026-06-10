# AgentDemo defect-kb Service

This directory vendors the defect-kb engine as AgentDemo's external knowledge-base service.

## Layout

- `engine/`: defect-kb core engine, including prompts, seeds, schema, search, and governance logic.
- `server/`: HTTP API wrapper used by AgentDemo's knowledge bridge.
- `defect-kb.yaml`: service-local config.
- `defect-kb-data/`: JSONL knowledge store and generated index artifacts.

## Local Setup

```bash
make kb-setup
bash services/kb/start.sh
```

The service listens on `http://localhost:8765/api/v1` by default. AgentDemo's Gateway and agent tools call this URL through the knowledge bridge.

## Runtime Boundaries

AgentDemo keeps this service out-of-process and uses HTTP to call it. The heavy RAG dependencies (`chromadb`, `sentence-transformers`) stay in `services/kb/.venv`, separate from the main backend environment.
