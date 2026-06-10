from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from evals.runner import run_offline_eval

router = APIRouter(prefix="/api/evaluations", tags=["evaluations"])


class EvaluationRunRequest(BaseModel):
    dataset: str = Field(default="evals/datasets/golden.jsonl")


@router.get("/datasets")
async def list_evaluation_datasets() -> dict[str, Any]:
    dataset_dir = Path("evals/datasets")
    datasets = [
        {"id": path.stem, "path": str(path), "name": path.name}
        for path in sorted(dataset_dir.glob("*.jsonl"))
    ]
    return {"datasets": datasets}


@router.post("/run")
async def run_evaluation(request: EvaluationRunRequest) -> dict[str, Any]:
    return run_offline_eval(request.dataset)
