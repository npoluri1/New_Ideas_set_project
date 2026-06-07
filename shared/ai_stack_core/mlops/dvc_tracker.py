from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Union

logger = logging.getLogger(__name__)

try:
    import dvc
    from dvc.repo import Repo
    from dvc.main import DVC
    _DVC_AVAILABLE = True
except ImportError:
    _DVC_AVAILABLE = False
    Repo = None


try:
    import yaml
    _YAML_AVAILABLE = True
except ImportError:
    _YAML_AVAILABLE = False


@dataclass
class PipelineStage:
    name: str
    cmd: str
    deps: List[str] = field(default_factory=list)
    outs: List[str] = field(default_factory=list)
    metrics: List[str] = field(default_factory=list)
    plots: List[str] = field(default_factory=list)
    params: List[str] = field(default_factory=list)
    wdir: Optional[str] = None
    always_changed: bool = False
    frozen: bool = False
    meta: Dict[str, Any] = field(default_factory=dict)


class DVCTracker:
    def __init__(self, repo_dir: Optional[str] = None):
        if not _DVC_AVAILABLE:
            raise ImportError("DVC is not installed. Install with: pip install dvc")

        self.repo_dir = repo_dir or os.getcwd()
        self._repo: Optional[Repo] = None

    @property
    def repo(self) -> Repo:
        if self._repo is None:
            self._repo = Repo(self.repo_dir)
        return self._repo

    def init(self, subdir: bool = False, no_scm: bool = False, force: bool = False) -> bool:
        try:
            dvc_init = ["dvc", "init"]
            if subdir:
                dvc_init.append("--subdir")
            if no_scm:
                dvc_init.append("--no-scm")
            if force:
                dvc_init.append("--force")
            result = subprocess.run(dvc_init, cwd=self.repo_dir, capture_output=True, text=True)
            if result.returncode == 0:
                logger.info(f"DVC initialized in {self.repo_dir}")
                return True
            else:
                logger.error(f"DVC init failed: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"DVC init failed: {e}")
            return False

    # -- Data versioning -------------------------------------------------------

    def add(
        self,
        targets: Union[str, List[str]],
        recursive: bool = False,
        no_commit: bool = False,
        type_spec: Optional[str] = None,
    ) -> Dict[str, Any]:
        if isinstance(targets, str):
            targets = [targets]
        results = {}
        for target in targets:
            try:
                self.repo.add(targets=[target], recursive=recursive, no_commit=no_commit, type=type_spec)
                logger.info(f"DVC add: {target}")
                results[target] = "added"
            except Exception as e:
                logger.error(f"DVC add failed for {target}: {e}")
                results[target] = f"error: {e}"
        return results

    def push(
        self,
        targets: Optional[Union[str, List[str]]] = None,
        remote: Optional[str] = None,
        jobs: Optional[int] = None,
    ) -> bool:
        try:
            self.repo.push(
                targets=[targets] if isinstance(targets, str) else targets,
                remote=remote,
                jobs=jobs,
            )
            logger.info("DVC push completed")
            return True
        except Exception as e:
            logger.error(f"DVC push failed: {e}")
            return False

    def pull(
        self,
        targets: Optional[Union[str, List[str]]] = None,
        remote: Optional[str] = None,
        jobs: Optional[int] = None,
    ) -> bool:
        try:
            self.repo.pull(
                targets=[targets] if isinstance(targets, str) else targets,
                remote=remote,
                jobs=jobs,
            )
            logger.info("DVC pull completed")
            return True
        except Exception as e:
            logger.error(f"DVC pull failed: {e}")
            return False

    def checkout(self, targets: Optional[Union[str, List[str]]] = None, force: bool = False) -> bool:
        try:
            self.repo.checkout(targets=[targets] if isinstance(targets, str) else targets, force=force)
            logger.info("DVC checkout completed")
            return True
        except Exception as e:
            logger.error(f"DVC checkout failed: {e}")
            return False

    def get_url(self, path: str, remote: Optional[str] = None) -> Optional[str]:
        try:
            return self.repo.get_url(path, remote=remote)
        except Exception as e:
            logger.error(f"Failed to get URL for {path}: {e}")
            return None

    # -- Pipeline management ---------------------------------------------------

    def add_stage(
        self,
        stage: PipelineStage,
        force: bool = False,
    ) -> bool:
        try:
            outs = [f"-o {o}" for o in stage.outs] if stage.outs else []
            deps = [f"-d {d}" for d in stage.deps] if stage.deps else []
            metrics = [f"-m {m}" for m in stage.metrics] if stage.metrics else []
            plots = [f"-p {p}" for p in stage.plots] if stage.plots else []
            params = [f"--param {p}" for p in stage.params] if stage.params else []

            cmd_parts = ["dvc", "stage", "add", "-n", stage.name]
            cmd_parts.extend(outs + deps + metrics + plots + params)
            cmd_parts.append(stage.cmd)

            env = os.environ.copy()
            result = subprocess.run(cmd_parts, cwd=self.repo_dir, capture_output=True, text=True, env=env)
            if result.returncode == 0:
                logger.info(f"Stage '{stage.name}' added")
                return True
            else:
                logger.error(f"Failed to add stage '{stage.name}': {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Failed to add stage '{stage.name}': {e}")
            return False

    def reproduce(self, target: Optional[str] = None, force: bool = False, single_item: bool = False) -> bool:
        try:
            self.repo.reproduce(targets=[target] if target else None, force=force, single_item=single_item)
            logger.info(f"DVC reproduce completed for {target or 'all'}")
            return True
        except Exception as e:
            logger.error(f"DVC reproduce failed: {e}")
            return False

    def run_pipeline(self, stages: List[PipelineStage], force: bool = False) -> bool:
        success = True
        for stage in stages:
            if not self.add_stage(stage, force=force):
                success = False
        return success

    def freeze_stage(self, name: str) -> bool:
        try:
            self.repo.freeze(name, set_freeze=True)
            logger.info(f"Stage '{name}' frozen")
            return True
        except Exception as e:
            logger.error(f"Failed to freeze stage '{name}': {e}")
            return False

    def unfreeze_stage(self, name: str) -> bool:
        try:
            self.repo.freeze(name, set_freeze=False)
            logger.info(f"Stage '{name}' unfrozen")
            return True
        except Exception as e:
            logger.error(f"Failed to unfreeze stage '{name}': {e}")
            return False

    # -- Metrics tracking ------------------------------------------------------

    def metrics_show(self, target: Optional[str] = None, all_branches: bool = False) -> Dict[str, Any]:
        try:
            metrics = self.repo.metrics.show(target=target, all_branches=all_branches)
            return metrics
        except Exception as e:
            logger.error(f"Failed to show metrics: {e}")
            return {}

    def metrics_diff(
        self,
        a_rev: Optional[str] = None,
        b_rev: Optional[str] = None,
        target: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            diff = self.repo.metrics.diff(a_rev=a_rev, b_rev=b_rev, target=target)
            return diff
        except Exception as e:
            logger.error(f"Failed to diff metrics: {e}")
            return {}

    def log_metric(self, key: str, value: Union[float, int], path: Optional[str] = None) -> None:
        metrics_file = path or "metrics.json"
        metrics_path = Path(self.repo_dir) / metrics_file

        if metrics_path.exists():
            with open(metrics_path) as f:
                metrics = json.load(f)
        else:
            metrics = {}

        # Support nested keys with dot notation
        keys = key.split(".")
        current = metrics
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        current[keys[-1]] = value

        with open(metrics_path, "w") as f:
            json.dump(metrics, f, indent=2)

        logger.info(f"Metric '{key}' = {value} written to {metrics_file}")

    def log_metrics(self, metrics: Dict[str, Union[float, int]], path: Optional[str] = None) -> None:
        for key, value in metrics.items():
            self.log_metric(key, value, path=path)

    # -- Experiment management -------------------------------------------------

    def exp_run(
        self,
        target: Optional[str] = None,
        queue: bool = False,
        params: Optional[List[str]] = None,
        name: Optional[str] = None,
    ) -> Optional[str]:
        try:
            from dvc.repo.experiments import Experiments
            exp = Experiments(self.repo)
            exp.run(targets=[target] if target else None, params=params, queue=queue, name=name)
            logger.info(f"Experiment '{name or target}' started")
            return name
        except Exception as e:
            logger.error(f"Experiment run failed: {e}")
            return None

    def exp_show(self, all_branches: bool = False) -> List[Dict[str, Any]]:
        try:
            from dvc.repo.experiments import Experiments
            exp = Experiments(self.repo)
            results = exp.show(all_branches=all_branches)
            formatted = []
            for rev, data in results.items():
                formatted.append({
                    "revision": rev,
                    "timestamp": data.get("timestamp"),
                    "params": data.get("params", {}),
                    "metrics": data.get("metrics", {}),
                })
            return formatted
        except Exception as e:
            logger.error(f"Failed to show experiments: {e}")
            return []

    def exp_apply(self, experiment: str) -> bool:
        try:
            self.repo.experiments.apply(experiment)
            logger.info(f"Experiment '{experiment}' applied")
            return True
        except Exception as e:
            logger.error(f"Failed to apply experiment '{experiment}': {e}")
            return False

    def exp_remove(self, experiment: str) -> bool:
        try:
            self.repo.experiments.remove(experiment)
            logger.info(f"Experiment '{experiment}' removed")
            return True
        except Exception as e:
            logger.error(f"Failed to remove experiment '{experiment}': {e}")
            return False

    # -- DVC remote management -------------------------------------------------

    def add_remote(self, name: str, url: str, default: bool = False) -> bool:
        try:
            self.repo.config.set(f'remote "{name}"', "url", url, level="repo")
            if default:
                self.repo.config.set("core", "remote", name, level="repo")
            logger.info(f"Remote '{name}' added (url={url})")
            return True
        except Exception as e:
            logger.error(f"Failed to add remote '{name}': {e}")
            return False

    def list_remotes(self) -> List[Dict[str, str]]:
        try:
            remotes = self.repo.config.get("remote", {})
            if isinstance(remotes, dict):
                return [{"name": k, "url": v.get("url", "")} for k, v in remotes.items()]
            return []
        except Exception as e:
            logger.error(f"Failed to list remotes: {e}")
            return []

    # -- Pipeline YAML management ----------------------------------------------

    def generate_pipeline_yaml(self, stages: List[PipelineStage], output: Optional[str] = None) -> str:
        if not _YAML_AVAILABLE:
            logger.error("PyYAML not installed — cannot generate YAML")
            return ""

        pipeline = {"stages": {}}
        for stage in stages:
            stage_dict = {"cmd": stage.cmd}
            if stage.deps:
                stage_dict["deps"] = stage.deps
            if stage.outs:
                stage_dict["outs"] = stage.outs
            if stage.metrics:
                stage_dict["metrics"] = stage.metrics
            if stage.plots:
                stage_dict["plots"] = stage.plots
            if stage.params:
                stage_dict["params"] = stage.params
            if stage.wdir:
                stage_dict["wdir"] = stage.wdir
            if stage.always_changed:
                stage_dict["always_changed"] = True
            if stage.frozen:
                stage_dict["frozen"] = True
            if stage.meta:
                stage_dict["meta"] = stage.meta
            pipeline["stages"][stage.name] = stage_dict

        yaml_str = yaml.dump(pipeline, default_flow_style=False, sort_keys=False)

        if output:
            output_path = Path(self.repo_dir) / output
            with open(output_path, "w") as f:
                f.write(yaml_str)
            logger.info(f"Pipeline YAML written to {output_path}")

        return yaml_str

    def import_data(self, url: str, out: str, rev: Optional[str] = None) -> bool:
        try:
            self.repo.imp(url=url, out=out, rev=rev)
            logger.info(f"Data imported from {url} to {out}")
            return True
        except Exception as e:
            logger.error(f"Data import failed: {e}")
            return False

    def gc(self, all_branches: bool = False, cloud: bool = False, force: bool = False) -> bool:
        try:
            self.repo.gc(all_branches=all_branches, cloud=cloud, force=force)
            logger.info("DVC garbage collection completed")
            return True
        except Exception as e:
            logger.error(f"DVC gc failed: {e}")
            return False

    def destroy(self) -> bool:
        try:
            self.repo.destroy()
            logger.info(f"DVC destroyed in {self.repo_dir}")
            return True
        except Exception as e:
            logger.error(f"DVC destroy failed: {e}")
            return False

    def __repr__(self) -> str:
        return f"DVCTracker(repo_dir='{self.repo_dir}')"


class DVCMetricsTracker:
    def __init__(self, dvc_tracker: DVCTracker):
        self._dvc = dvc_tracker

    def log_accuracy(self, value: float, step: Optional[int] = None) -> None:
        self._dvc.log_metric("accuracy", value)

    def log_loss(self, value: float, step: Optional[int] = None) -> None:
        self._dvc.log_metric("loss", value)

    def log_val_accuracy(self, value: float) -> None:
        self._dvc.log_metric("val_accuracy", value)

    def log_val_loss(self, value: float) -> None:
        self._dvc.log_metric("val_loss", value)

    def log_epoch_metrics(self, epoch: int, metrics: Dict[str, float]) -> None:
        prefixed = {f"epoch_{epoch}/{k}": v for k, v in metrics.items()}
        self._dvc.log_metrics(prefixed)
