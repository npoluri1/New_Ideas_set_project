from __future__ import annotations

import asyncio
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Union

logger = logging.getLogger(__name__)

try:
    import wandb
    from wandb import AlertLevel
    from wandb.apis.public import Run as PublicRun
    _WANDB_AVAILABLE = True
except ImportError:
    _WANDB_AVAILABLE = False
    wandb = None
    AlertLevel = None


try:
    import pandas as pd
    _PANDAS_AVAILABLE = True
except ImportError:
    _PANDAS_AVAILABLE = False


@dataclass
class SweepConfig:
    method: str = "bayes"
    metric: Dict[str, Any] = field(default_factory=lambda: {"name": "val_loss", "goal": "minimize"})
    parameters: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    early_terminate: Optional[Dict[str, Any]] = None
    program: Optional[str] = None
    command: Optional[List[str]] = None
    name: Optional[str] = None
    project: Optional[str] = None
    description: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        config = {
            "method": self.method,
            "metric": self.metric,
            "parameters": self.parameters,
        }
        if self.early_terminate:
            config["early_terminate"] = self.early_terminate
        if self.command:
            config["command"] = self.command
        if self.description:
            config["description"] = self.description
        return config


@dataclass
class WandbAlertConfig:
    title: str = "Run Alert"
    text: str = ""
    level: str = "INFO"
    wait_duration: int = 300


class WandbTracker:
    def __init__(
        self,
        project: Optional[str] = None,
        entity: Optional[str] = None,
        api_key: Optional[str] = None,
        notes: Optional[str] = None,
        tags: Optional[List[str]] = None,
        config: Optional[Dict[str, Any]] = None,
        save_code: bool = True,
        reinit: bool = True,
    ):
        if not _WANDB_AVAILABLE:
            raise ImportError("W&B is not installed. Install with: pip install wandb")

        self.project = project or os.getenv("WANDB_PROJECT", "ai-stack-project")
        self.entity = entity or os.getenv("WANDB_ENTITY")
        self._api_key = api_key or os.getenv("WANDB_API_KEY")
        self._run: Optional[Any] = None
        self._sweep_id: Optional[str] = None
        self._notes = notes
        self._tags = tags or []
        self._config = config
        self._save_code = save_code
        self._reinit = reinit

    # -- Run initialization ----------------------------------------------------

    def init_run(
        self,
        name: Optional[str] = None,
        group: Optional[str] = None,
        job_type: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None,
        notes: Optional[str] = None,
        tags: Optional[List[str]] = None,
        resume: Optional[Union[str, bool]] = None,
    ) -> Any:
        if self._run is not None:
            self.finish_run()

        init_kwargs = {
            "project": self.project,
            "entity": self.entity,
            "reinit": self._reinit,
            "settings": wandb.Settings(_disable_meta=True),
        }
        if name:
            init_kwargs["name"] = name
        if group:
            init_kwargs["group"] = group
        if job_type:
            init_kwargs["job_type"] = job_type
        if config:
            init_kwargs["config"] = {**(self._config or {}), **config}
        elif self._config:
            init_kwargs["config"] = self._config
        if notes or self._notes:
            init_kwargs["notes"] = notes or self._notes
        if tags or self._tags:
            init_kwargs["tags"] = tags or self._tags
        if resume:
            init_kwargs["resume"] = resume
        if self._save_code:
            init_kwargs["save_code"] = True

        self._run = wandb.init(**init_kwargs)
        logger.info(f"W&B run initialized: {self._run.id}")
        return self._run

    def finish_run(self, exit_code: Optional[int] = None) -> None:
        if self._run:
            if exit_code is not None:
                wandb.finish(exit_code=exit_code)
            else:
                wandb.finish()
            self._run = None
            logger.info("W&B run finished")

    @property
    def run(self) -> Any:
        if self._run is None:
            self.init_run()
        return self._run

    @property
    def run_id(self) -> Optional[str]:
        return self._run.id if self._run else None

    @property
    def run_url(self) -> Optional[str]:
        return self._run.url if self._run else None

    # -- Log metrics, params ---------------------------------------------------

    def log(
        self,
        data: Dict[str, Any],
        step: Optional[int] = None,
        commit: Optional[bool] = None,
    ) -> None:
        self.run.log(data, step=step, commit=commit)

    def log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None) -> None:
        self.log(metrics, step=step)

    def log_metric(self, key: str, value: float, step: Optional[int] = None) -> None:
        self.log({key: value}, step=step)

    def log_params(self, params: Dict[str, Any]) -> None:
        self.run.config.update(params)

    def log_param(self, key: str, value: Any) -> None:
        self.run.config[key] = value

    def log_code(self, root: str = ".", include_fn: Optional[Callable] = None) -> None:
        if include_fn:
            wandb.run.log_code(root=root, include_fn=include_fn)
        else:
            wandb.run.log_code(root=root)

    def log_config(self, config: Dict[str, Any]) -> None:
        self.run.config.update(config)

    def watch_model(
        self,
        model: Any,
        criterion: Optional[Any] = None,
        log_freq: int = 100,
        log: str = "gradients",
        idx: Optional[int] = None,
    ) -> None:
        wandb.watch(
            models=model,
            criterion=criterion,
            log_freq=log_freq,
            log=log,
            idx=idx,
        )

    def unwatch_model(self, model: Optional[Any] = None) -> None:
        wandb.unwatch(model)

    # -- Artifact logging ------------------------------------------------------

    def log_artifact(
        self,
        name: str,
        artifact_type: str,
        paths: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        aliases: Optional[List[str]] = None,
        description: Optional[str] = None,
    ) -> Any:
        artifact = wandb.Artifact(
            name=name,
            type=artifact_type,
            metadata=metadata or {},
            description=description,
        )
        if paths:
            for artifact_path, local_path in paths.items():
                artifact.add_file(local_path, name=artifact_path)

        aliases = aliases or ["latest"]
        self.run.log_artifact(artifact, aliases=aliases)
        logger.info(f"Artifact '{name}' logged")
        return artifact

    def log_dataset(
        self,
        name: str,
        data: Union[str, Path, Any],
        dataset_type: str = "dataset",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Any:
        artifact = wandb.Artifact(name=name, type=dataset_type, metadata=metadata)
        if isinstance(data, (str, Path)):
            artifact.add_file(str(data))
        elif _PANDAS_AVAILABLE and isinstance(data, pd.DataFrame):
            with artifact.new_file("dataset.parquet", "wb") as f:
                data.to_parquet(f)
        return artifact

    def use_artifact(self, artifact_name: str, aliases: Optional[List[str]] = None) -> Any:
        aliases = aliases or ["latest"]
        name = f"{self.project}/{artifact_name}:{aliases[0]}"
        return self.run.use_artifact(name)

    def download_artifact(self, artifact_name: str, version: Optional[str] = None, root: Optional[str] = None) -> str:
        name = f"{artifact_name}:{version}" if version else artifact_name
        artifact = self.run.use_artifact(name)
        return artifact.download(root=root)

    # -- Table logging ---------------------------------------------------------

    def log_table(
        self,
        table_name: str,
        columns: Optional[List[str]] = None,
        data: Optional[List[List[Any]]] = None,
        dataframe: Optional[Any] = None,
    ) -> None:
        if _PANDAS_AVAILABLE and dataframe is not None:
            table = wandb.Table(dataframe=dataframe)
        elif columns and data:
            table = wandb.Table(columns=columns, data=data)
        else:
            logger.error("Either dataframe or columns+data required")
            return
        self.log({table_name: table})

    def log_image(self, key: str, images: Union[Any, List[Any]], caption: Optional[str] = None) -> None:
        self.log({key: [wandb.Image(img, caption=caption) for img in images]})

    def log_plot(self, key: str, figure: Any) -> None:
        self.log({key: figure})

    def log_histogram(self, key: str, values: List[float], bins: int = 64) -> None:
        self.log({key: wandb.Histogram(values, num_bins=bins)})

    # -- Media logging ---------------------------------------------------------

    def log_video(self, key: str, video: Union[str, Any], fps: int = 4, format: str = "gif") -> None:
        self.log({key: wandb.Video(video, fps=fps, format=format)})

    def log_audio(self, key: str, audio: Union[str, Any], sample_rate: int = 44100) -> None:
        self.log({key: wandb.Audio(audio, sample_rate=sample_rate)})

    def log_text(self, key: str, texts: List[str], metadata: Optional[List[Dict]] = None) -> None:
        columns = ["text"] + (list(metadata[0].keys()) if metadata else [])
        data = [[t] + (list(m.values()) if m else []) for t, m in zip(texts, metadata or [])]
        self.log_table(key, columns=columns, data=data)

    def log_markdown(self, key: str, markdown: str) -> None:
        self.log({key: wandb.Html(markdown)})

    # -- Sweep configuration ---------------------------------------------------

    def configure_sweep(
        self,
        config: SweepConfig,
        function: Optional[Callable] = None,
    ) -> Optional[str]:
        sweep_config = config.to_dict()
        sweep_config["project"] = config.project or self.project
        sweep_config["name"] = config.name or f"sweep-{int(time.time())}"

        if function:
            self._sweep_id = wandb.sweep(sweep_config, project=sweep_config["project"])
            wandb.agent(self._sweep_id, function=function)
        else:
            self._sweep_id = wandb.sweep(sweep_config, project=sweep_config["project"])

        logger.info(f"Sweep configured: {self._sweep_id}")
        return self._sweep_id

    def run_agent(self, sweep_id: str, function: Callable, count: Optional[int] = None) -> None:
        wandb.agent(sweep_id, function=function, count=count)

    def sweep_from_config(self, config_path: str) -> Optional[str]:
        sweep_id = wandb.sweep(config_path)
        logger.info(f"Sweep created from config: {sweep_id}")
        return sweep_id

    # -- Alert configuration ---------------------------------------------------

    def alert(
        self,
        title: Optional[str] = None,
        text: Optional[str] = None,
        level: Optional[str] = None,
        wait_duration: Optional[int] = None,
    ) -> None:
        alert_config = WandbAlertConfig(
            title=title or "Run Alert",
            text=text or "Alert from run",
            level=level or "INFO",
            wait_duration=wait_duration or 300,
        )
        wandb.alert(
            title=alert_config.title,
            text=alert_config.text,
            level=getattr(AlertLevel, alert_config.level.upper(), AlertLevel.INFO) if AlertLevel else None,
            wait_duration=alert_config.wait_duration,
        )

    def alert_on_crash(
        self,
        title: str = "Run crashed",
        text: str = "The run encountered an error",
    ) -> None:
        self.alert(title=title, text=text, level="ERROR")

    def alert_on_complete(
        self,
        title: str = "Run complete",
        text: str = "The run finished successfully",
    ) -> None:
        self.alert(title=title, text=text, level="INFO")

    # -- Summary & status ------------------------------------------------------

    def update_summary(self, metrics: Dict[str, Any]) -> None:
        for key, value in metrics.items():
            self.run.summary[key] = value

    def mark_preempting(self) -> None:
        self.run.mark_preempting()

    # -- Async logging ---------------------------------------------------------

    async def async_log(self, data: Dict[str, Any], step: Optional[int] = None) -> None:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self.log, data, step)

    async def async_log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None) -> None:
        await self.async_log(metrics, step=step)

    # -- Run querying ----------------------------------------------------------

    def query_runs(
        self,
        filters: Optional[Dict[str, Any]] = None,
        order: str = "-created_at",
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        api = wandb.Api()
        runs = api.runs(
            f"{self.entity or 'anonymous'}/{self.project}",
            filters=filters or {},
            order=order,
            per_page=limit,
        )
        return [
            {
                "id": r.id,
                "name": r.name,
                "state": r.state,
                "config": r.config,
                "summary": r.summary._json_dict if hasattr(r.summary, "_json_dict") else {},
                "tags": r.tags,
                "url": r.url,
                "created_at": r.created_at,
            }
            for r in runs
        ]

    # -- Context manager ------------------------------------------------------

    def __enter__(self) -> WandbTracker:
        self.init_run()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type is not None:
            self.alert_on_crash(text=str(exc_val))
        self.finish_run()

    def __repr__(self) -> str:
        return f"WandbTracker(project='{self.project}', entity='{self.entity}')"
