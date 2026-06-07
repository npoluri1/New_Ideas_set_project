from __future__ import annotations

import asyncio
import functools
import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Sequence, Union

logger = logging.getLogger(__name__)

try:
    import langsmith
    from langsmith import Client as LangSmithClient
    from langsmith.run_trees import RunTree
    from langsmith.schemas import (
        Run, Example, Dataset, Feedback, Project,
    )
    from langsmith.evaluation import evaluate, EvaluationResult, RunEvaluator
    from langsmith.utils import LangSmithError
    _LANGSMITH_AVAILABLE = True
except ImportError:
    _LANGSMITH_AVAILABLE = False
    LangSmithClient = None
    RunTree = None
    evaluate = None


class LangSmithMonitor:
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_url: Optional[str] = None,
        project_name: Optional[str] = None,
    ):
        if not _LANGSMITH_AVAILABLE:
            raise ImportError("LangSmith SDK is not installed. Install with: pip install langsmith")

        self._api_key = api_key or os.getenv("LANGSMITH_API_KEY")
        self._api_url = api_url or os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
        self._project_name = project_name or os.getenv("LANGSMITH_PROJECT", "ai-stack")
        self._client: Optional[LangSmithClient] = None

    @property
    def client(self) -> LangSmithClient:
        if self._client is None:
            self._client = LangSmithClient(
                api_url=self._api_url,
                api_key=self._api_key,
            )
        return self._client

    # -- Run tracing -----------------------------------------------------------

    def create_run(
        self,
        name: str,
        inputs: Optional[Dict[str, Any]] = None,
        run_type: str = "chain",
        project_name: Optional[str] = None,
        parent_run_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Any:
        run_tree = RunTree(
            name=name,
            run_type=run_type,
            inputs=inputs or {},
            project_name=project_name or self._project_name,
            parent_run=parent_run_id,
            tags=tags or [],
            extra=extra or {},
            api_key=self._api_key,
            api_url=self._api_url,
        )
        run_tree.post()
        return run_tree

    def end_run(
        self,
        run: Any,
        outputs: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        status: str = "ok",
    ) -> None:
        run.end(
            outputs=outputs or {},
            error=error,
            status=status,
        )
        run.patch()

    def trace(
        self,
        run_type: str = "chain",
        project_name: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Callable:
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs) -> Any:
                run = self.create_run(
                    name=func.__name__,
                    inputs={"args": args, "kwargs": kwargs},
                    run_type=run_type,
                    project_name=project_name or self._project_name,
                    tags=tags or [],
                )
                try:
                    result = func(*args, **kwargs)
                    self.end_run(run, outputs={"result": result})
                    return result
                except Exception as e:
                    self.end_run(run, error=str(e), status="error")
                    raise
            return wrapper
        return decorator

    def trace_async(
        self,
        run_type: str = "chain",
        project_name: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Callable:
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            async def wrapper(*args, **kwargs) -> Any:
                run = self.create_run(
                    name=func.__name__,
                    inputs={"args": str(args), "kwargs": str(kwargs)},
                    run_type=run_type,
                    project_name=project_name or self._project_name,
                    tags=tags or [],
                )
                try:
                    result = await func(*args, **kwargs)
                    self.end_run(run, outputs={"result": str(result)[:500]})
                    return result
                except Exception as e:
                    self.end_run(run, error=str(e), status="error")
                    raise
            return wrapper
        return decorator

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        try:
            run = self.client.read_run(run_id)
            return {
                "id": run.id,
                "name": run.name,
                "run_type": run.run_type,
                "status": run.status,
                "start_time": run.start_time.isoformat() if run.start_time else None,
                "end_time": run.end_time.isoformat() if run.end_time else None,
                "inputs": run.inputs,
                "outputs": run.outputs,
                "error": run.error,
                "tags": run.tags,
                "total_tokens": run.total_tokens,
                "prompt_tokens": run.prompt_tokens,
                "completion_tokens": run.completion_tokens,
            }
        except Exception as e:
            logger.error(f"Failed to get run {run_id}: {e}")
            return None

    def list_runs(
        self,
        project_name: Optional[str] = None,
        run_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        try:
            runs = self.client.list_runs(
                project_name=project_name or self._project_name,
                run_type=run_type,
                execution_order=1,
                status=status,
                limit=limit,
                offset=offset,
            )
            return [
                {
                    "id": r.id,
                    "name": r.name,
                    "run_type": r.run_type,
                    "status": r.status,
                    "start_time": r.start_time.isoformat() if r.start_time else None,
                    "total_tokens": getattr(r, "total_tokens", None),
                }
                for r in runs
            ]
        except Exception as e:
            logger.error(f"Failed to list runs: {e}")
            return []

    # -- Dataset management ----------------------------------------------------

    def create_dataset(
        self,
        name: str,
        description: Optional[str] = None,
        data_type: str = "kv",
        inputs_schema: Optional[Dict[str, Any]] = None,
        outputs_schema: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dataset]:
        try:
            dataset = self.client.create_dataset(
                dataset_name=name,
                description=description or "",
                data_type=data_type,
                inputs_schema=inputs_schema,
                outputs_schema=outputs_schema,
            )
            logger.info(f"Dataset '{name}' created")
            return dataset
        except Exception as e:
            logger.error(f"Failed to create dataset: {e}")
            return None

    def create_examples(
        self,
        dataset_id: str,
        examples: List[Dict[str, Any]],
    ) -> List[str]:
        try:
            ids = []
            for example in examples:
                ex = self.client.create_example(
                    dataset_id=dataset_id,
                    inputs=example.get("inputs", {}),
                    outputs=example.get("outputs", {}),
                    metadata=example.get("metadata"),
                )
                ids.append(ex.id)
            logger.info(f"Created {len(ids)} examples in dataset {dataset_id}")
            return ids
        except Exception as e:
            logger.error(f"Failed to create examples: {e}")
            return []

    def list_datasets(self) -> List[Dict[str, Any]]:
        try:
            datasets = self.client.list_datasets()
            return [
                {
                    "id": d.id,
                    "name": d.name,
                    "description": d.description,
                    "created_at": d.created_at.isoformat() if d.created_at else None,
                    "example_count": d.example_count,
                }
                for d in datasets
            ]
        except Exception as e:
            logger.error(f"Failed to list datasets: {e}")
            return []

    def get_dataset(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        try:
            ds = self.client.read_dataset(dataset_id=dataset_id)
            examples = self.client.list_examples(dataset_id=dataset_id)
            return {
                "id": ds.id,
                "name": ds.name,
                "description": ds.description,
                "created_at": ds.created_at.isoformat() if ds.created_at else None,
                "example_count": len(list(examples)),
            }
        except Exception as e:
            logger.error(f"Failed to get dataset {dataset_id}: {e}")
            return None

    # -- Evaluation runs -------------------------------------------------------

    def evaluate_run(
        self,
        run_id: str,
        evaluator: Callable[[Dict[str, Any]], Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        try:
            run = self.client.read_run(run_id)
            result = evaluator(run.outputs)
            self.client.create_feedback(
                run_id=run_id,
                key=result.get("key", "score"),
                score=result.get("score"),
                value=result.get("value"),
                comment=result.get("comment"),
            )
            return result
        except Exception as e:
            logger.error(f"Evaluation failed for run {run_id}: {e}")
            return None

    def evaluate_run_against_example(
        self,
        run_id: str,
        example_id: str,
        evaluation_fn: Callable[[Dict, Dict], Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        try:
            run = self.client.read_run(run_id)
            example = self.client.read_example(example_id=example_id)
            result = evaluation_fn(example.inputs, run.outputs)
            self.client.create_feedback(
                run_id=run_id,
                key=result.get("key", "score"),
                score=result.get("score"),
                value=result.get("value"),
                comment=result.get("comment"),
                correction=result.get("correction"),
            )
            return result
        except Exception as e:
            logger.error(f"Evaluation against example failed: {e}")
            return None

    def run_evaluation(
        self,
        dataset_name: str,
        target_func: Callable,
        evaluators: List[Any],
        experiment_prefix: Optional[str] = None,
        num_repetitions: int = 1,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        try:
            results = evaluate(
                target_func,
                data=dataset_name,
                evaluators=evaluators,
                experiment_prefix=experiment_prefix or f"eval-{int(time.time())}",
                num_repetitions=num_repetitions,
                metadata=metadata or {},
                client=self.client,
            )
            return {
                "experiment_name": results.experiment_name,
                "results": list(results._results) if hasattr(results, "_results") else [],
            }
        except Exception as e:
            logger.error(f"Evaluation run failed: {e}")
            return {"error": str(e)}

    # -- Project management ----------------------------------------------------

    def list_projects(self) -> List[Dict[str, Any]]:
        try:
            projects = self.client.list_projects()
            return [
                {
                    "id": p.id,
                    "name": p.name,
                    "description": p.description,
                    "created_at": p.created_at.isoformat() if p.created_at else None,
                    "run_count": getattr(p, "run_count", None),
                }
                for p in projects
            ]
        except Exception as e:
            logger.error(f"Failed to list projects: {e}")
            return []

    def create_project(
        self,
        name: str,
        description: Optional[str] = None,
    ) -> Optional[Project]:
        try:
            project = self.client.create_project(
                project_name=name,
                description=description or "",
            )
            logger.info(f"Project '{name}' created")
            return project
        except Exception as e:
            logger.error(f"Failed to create project: {e}")
            return None

    # -- Feedback tracking -----------------------------------------------------

    def create_feedback(
        self,
        run_id: str,
        key: str,
        score: Optional[float] = None,
        value: Optional[Any] = None,
        comment: Optional[str] = None,
        correction: Optional[Dict[str, Any]] = None,
        feedback_source_type: str = "model",
    ) -> Optional[str]:
        try:
            feedback = self.client.create_feedback(
                run_id=run_id,
                key=key,
                score=score,
                value=value,
                comment=comment,
                correction=correction,
                feedback_source_type=feedback_source_type,
            )
            return feedback.id
        except Exception as e:
            logger.error(f"Failed to create feedback: {e}")
            return None

    def list_feedback(
        self,
        run_id: Optional[str] = None,
        key: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        try:
            feedbacks = self.client.list_feedback(
                run_ids=[run_id] if run_id else None,
                feedback_key=key,
                limit=limit,
            )
            return [
                {
                    "id": f.id,
                    "run_id": f.run_id,
                    "key": f.key,
                    "score": f.score,
                    "value": f.value,
                    "comment": f.comment,
                    "created_at": f.created_at.isoformat() if f.created_at else None,
                }
                for f in feedbacks
            ]
        except Exception as e:
            logger.error(f"Failed to list feedback: {e}")
            return []

    # -- Async tracing ---------------------------------------------------------

    async def async_trace(
        self,
        func: Callable,
        run_type: str = "chain",
        project_name: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Any:
        project = project_name or self._project_name
        run = self.create_run(
            name=func.__name__,
            inputs={},
            run_type=run_type,
            project_name=project,
            tags=tags or [],
        )
        try:
            if asyncio.iscoroutinefunction(func):
                result = await func()
            else:
                result = func()
            self.end_run(run, outputs={"result": str(result)[:500]})
            return result
        except Exception as e:
            self.end_run(run, error=str(e), status="error")
            raise

    # -- LLM-specific tracking -------------------------------------------------

    def track_llm_call(
        self,
        model_name: str,
        prompt: str,
        response: str,
        tokens_used: int,
        latency_ms: float,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        run = self.create_run(
            name=f"llm_call_{model_name}",
            inputs={"prompt": prompt},
            run_type="llm",
            tags=tags or [],
            extra=metadata or {},
        )
        self.end_run(
            run,
            outputs={"response": response},
        )
        self.create_feedback(
            run_id=run.id,
            key="tokens_used",
            score=tokens_used,
        )
        self.create_feedback(
            run_id=run.id,
            key="latency_ms",
            score=latency_ms,
        )
        return run.id

    def __repr__(self) -> str:
        return f"LangSmithMonitor(project='{self._project_name}')"


class EvaluationRunner:
    def __init__(self, monitor: LangSmithMonitor):
        self._monitor = monitor

    def run(self, dataset_name: str, target: Callable, evaluators: List[Any]) -> Dict[str, Any]:
        return self._monitor.run_evaluation(dataset_name, target, evaluators)


class FeedbackCollector:
    def __init__(self, monitor: LangSmithMonitor):
        self._monitor = monitor

    def thumbs_up(self, run_id: str) -> Optional[str]:
        return self._monitor.create_feedback(run_id, key="thumbs_up", score=1.0)

    def thumbs_down(self, run_id: str, comment: Optional[str] = None) -> Optional[str]:
        return self._monitor.create_feedback(run_id, key="thumbs_down", score=0.0, comment=comment)

    def correctness(self, run_id: str, score: float, comment: Optional[str] = None) -> Optional[str]:
        return self._monitor.create_feedback(run_id, key="correctness", score=score, comment=comment)
