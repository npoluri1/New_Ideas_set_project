from __future__ import annotations

import json
import logging
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class WandbConfig:
    api_key: Optional[str] = None
    project: str = "ai-stack"
    entity: Optional[str] = None


class WandbArtifacts:
    def __init__(self, config: Optional[WandbConfig] = None, **kwargs: Any):
        self.config = config or WandbConfig()
        for k, v in kwargs.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        self._api = None
        self._run = None

    def _import(self):
        try:
            import wandb
            return wandb
        except ImportError as e:
            raise ImportError("wandb not installed") from e

    def login(self, api_key: Optional[str] = None) -> None:
        wandb = self._import()
        wandb.login(key=api_key or self.config.api_key)

    def init_run(self, run_name: Optional[str] = None, project: Optional[str] = None,
                 config: Optional[Dict[str, Any]] = None, tags: Optional[List[str]] = None,
                 group: Optional[str] = None, job_type: Optional[str] = None) -> Any:
        wandb = self._import()
        self._run = wandb.init(
            project=project or self.config.project, entity=self.config.entity,
            name=run_name, config=config, tags=tags, group=group, job_type=job_type,
        )
        return self._run

    def finish(self) -> None:
        if self._run:
            self._run.finish()
            self._run = None

    def log(self, data: Dict[str, Any], step: Optional[int] = None) -> None:
        if self._run:
            self._run.log(data, step=step)

    def log_artifact(self, name: str, local_path: str, artifact_type: str = "model",
                     description: Optional[str] = None, aliases: Optional[List[str]] = None,
                     metadata: Optional[Dict[str, Any]] = None) -> str:
        wandb = self._import()
        if self._run is None:
            self.init_run()
        artifact = wandb.Artifact(name=name, type=artifact_type, description=description, metadata=metadata)
        if os.path.isdir(local_path):
            artifact.add_dir(local_path)
        elif os.path.isfile(local_path):
            artifact.add_file(local_path)
        else:
            raise ValueError(f"Path not found: {local_path}")
        self._run.log_artifact(artifact, aliases=aliases or ["latest"])
        logger.info("Artifact logged: %s (%s)", name, artifact_type)
        return name

    def log_model(self, name: str, model: Any, model_format: str = "pytorch",
                  aliases: Optional[List[str]] = None,
                  metadata: Optional[Dict[str, Any]] = None) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, name)
            if model_format == "pytorch":
                import torch
                torch.save(model.state_dict() if hasattr(model, "state_dict") else model, path)
            elif model_format == "transformers":
                model.save_pretrained(tmp)
                path = tmp
            else:
                import pickle
                with open(path, "wb") as f:
                    pickle.dump(model, f)
            return self.log_artifact(name, path, artifact_type="model", aliases=aliases, metadata=metadata)

    def get_artifact(self, name: str, alias: str = "latest") -> Any:
        api = self._get_api()
        artifact = api.artifact(f"{name}:{alias}", project=self.config.project)
        artifact.download()
        return artifact

    def list_versions(self, name: str) -> List[Dict[str, Any]]:
        vs = self._get_api().artifact_versions("model", name, project=self.config.project)
        return [{"version": v.version, "aliases": v.aliases, "size": v.size, "state": v.state} for v in vs]

    def log_dataset(self, name: str, path: str, description: Optional[str] = None,
                    metadata: Optional[Dict[str, Any]] = None) -> str:
        return self.log_artifact(name, path, artifact_type="dataset", description=description, metadata=metadata)

    def log_code(self, root: Optional[str] = None, name: str = "source") -> str:
        wandb = self._import()
        if self._run is None:
            self.init_run()
        artifact = wandb.Artifact(name, type="code")
        artifact.add_dir(root or os.getcwd())
        self._run.log_artifact(artifact)
        return name

    def _get_api(self):
        if self._api is None:
            self._api = self._import().Api(api_key=self.config.api_key)
        return self._api

    def get_run_info(self) -> Dict[str, Any]:
        if self._run is None:
            return {}
        return {"id": self._run.id, "name": self._run.name, "project": self._run.project,
                "url": self._run.url, "state": "running"}

    def close(self) -> None:
        self.finish()
