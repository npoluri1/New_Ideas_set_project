import pytest


def test_distributed_init_structure():
    from shared.ai_stack_core.distributed import available_tools
    tools = available_tools()
    assert isinstance(tools, dict)
    assert "ray" in tools
    assert tools["ray"] is False


def test_ray_config():
    from shared.ai_stack_core.distributed.ray_cluster import RayConfig
    config = RayConfig()
    assert config.address is None
    assert config.num_cpus is None
    assert config.num_gpus is None
    assert config.include_dashboard is True
    assert config.namespace == "ai-stack"


def test_ray_cluster_default_config():
    from shared.ai_stack_core.distributed.ray_cluster import RayCluster
    cluster = RayCluster()
    assert isinstance(cluster.config, object)
    assert cluster._initialized is False


def test_ray_cluster_with_config():
    from shared.ai_stack_core.distributed.ray_cluster import RayCluster, RayConfig
    config = RayConfig(num_cpus=4, num_gpus=1)
    assert config.num_cpus == 4
    assert config.num_gpus == 1
    cluster = RayCluster(config=config)
    assert cluster.config.num_cpus == 4


def test_ray_tune_config():
    from shared.ai_stack_core.distributed.ray_cluster import RayTuneJob, RayTuneConfig
    config = RayTuneConfig(num_samples=10)
    assert config.num_samples == 10
    assert config.mode == "min"
    assert config.resources_per_trial == {"cpu": 1, "gpu": 0.5}
    job = RayTuneJob(config=config)
    assert job.config.num_samples == 10


def test_ray_serve_config():
    from shared.ai_stack_core.distributed.ray_cluster import RayServeDeployment, RayServeConfig
    config = RayServeConfig()
    assert config.num_replicas == 1
    assert config.max_concurrent_queries == 100
    assert config.autoscaling_config is None
    dep = RayServeDeployment(config=config)
    assert dep.config.num_replicas == 1
