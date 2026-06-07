from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class HFConfig:
    token: Optional[str] = None
    cache_dir: Optional[str] = None
    endpoint: str = "https://huggingface.co"


class HuggingFaceHub:
    def __init__(self, config: Optional[HFConfig] = None, **kwargs: Any):
        self.config = config or HFConfig()
        for k, v in kwargs.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        self._api = None

    def _import(self):
        try:
            from huggingface_hub import HfApi, snapshot_download, hf_hub_download
            from huggingface_hub import create_repo, upload_folder, delete_repo
            from huggingface_hub import InferenceClient
            return HfApi, snapshot_download, hf_hub_download, InferenceClient, create_repo, upload_folder
        except ImportError as e:
            raise ImportError("huggingface_hub not installed") from e

    @property
    def api(self):
        if self._api is None:
            HfApi, _, _, _, _, _ = self._import()
            kwargs = {"endpoint": self.config.endpoint}
            if self.config.token:
                kwargs["token"] = self.config.token
            self._api = HfApi(**kwargs)
        return self._api

    def whoami(self) -> Dict[str, Any]:
        return self.api.whoami()

    def list_models(self, search: Optional[str] = None, task: Optional[str] = None,
                    library: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        models = self.api.list_models(search=search, task=task, library=library, limit=limit)
        return [{"id": m.modelId, "private": m.private, "downloads": m.downloads,
                 "likes": m.likes, "pipeline_tag": m.pipeline_tag} for m in models]

    def model_info(self, repo_id: str) -> Dict[str, Any]:
        info = self.api.model_info(repo_id)
        return {"id": info.modelId, "sha": info.sha, "downloads": info.downloads,
                "likes": info.likes, "tags": getattr(info, "tags", []),
                "pipeline_tag": info.pipeline_tag, "card_data": info.cardData or {}}

    def download_model(self, repo_id: str, revision: Optional[str] = None,
                       allow_patterns: Optional[List[str]] = None,
                       ignore_patterns: Optional[List[str]] = None) -> str:
        _, snapshot_download, _, _, _, _ = self._import()
        kwargs = {"repo_id": repo_id, "cache_dir": self.config.cache_dir,
                  "token": self.config.token, "revision": revision or "main"}
        if allow_patterns:
            kwargs["allow_patterns"] = allow_patterns
        if ignore_patterns:
            kwargs["ignore_patterns"] = ignore_patterns
        path = snapshot_download(**kwargs)
        logger.info("Model downloaded: %s -> %s", repo_id, path)
        return path

    def download_file(self, repo_id: str, filename: str, revision: str = "main") -> str:
        _, _, hf_hub_download, _, _, _ = self._import()
        path = hf_hub_download(repo_id=repo_id, filename=filename, revision=revision,
                               cache_dir=self.config.cache_dir, token=self.config.token)
        return path

    def upload_model(self, folder_path: str, repo_id: str, commit_message: str = "Upload model",
                     private: bool = False) -> str:
        _, _, _, _, create_repo, upload_folder = self._import()
        create_repo(repo_id, private=private, exist_ok=True, token=self.config.token)
        upload_folder(repo_id=repo_id, folder_path=folder_path, commit_message=commit_message,
                      token=self.config.token)
        logger.info("Model uploaded: %s -> huggingface.co/%s", folder_path, repo_id)
        return repo_id

    def create_repo(self, repo_id: str, private: bool = False, repo_type: Optional[str] = None) -> str:
        _, _, _, _, create_repo_fn, _ = self._import()
        create_repo_fn(repo_id, private=private, repo_type=repo_type, token=self.config.token)
        logger.info("Repo created: %s", repo_id)
        return repo_id

    def delete_repo(self, repo_id: str) -> None:
        _, _, _, _, _, _ = self._import()
        from huggingface_hub import delete_repo as dr
        dr(repo_id, token=self.config.token)

    def list_datasets(self, search: Optional[str] = None, limit: int = 20) -> List[Dict[str, Any]]:
        ds = self.api.list_datasets(search=search, limit=limit)
        return [{"id": d.id, "downloads": d.downloads} for d in ds]

    def inference(self, model_id: str, inputs: Any, task: Optional[str] = None) -> Any:
        _, _, _, InferenceClient, _, _ = self._import()
        client = InferenceClient(model_id, token=self.config.token)
        if task == "text-generation":
            return client.text_generation(inputs)
        return client.post(json={"inputs": inputs}, model=model_id)

    def create_space(self, repo_id: str, title: Optional[str] = None,
                     template: str = "gradio", private: bool = False) -> str:
        _, _, _, _, create_repo_fn, _ = self._import()
        kwargs = {"repo_id": repo_id, "private": private, "repo_type": "space",
                  "space_sdk": template, "token": self.config.token}
        if title:
            kwargs["title"] = title
        create_repo_fn(**kwargs)
        logger.info("Space created: %s", repo_id)
        return repo_id
