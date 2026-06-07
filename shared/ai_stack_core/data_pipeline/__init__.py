import logging

from .spark_processor import SparkProcessor
from .kafka_stream import KafkaStream
from .dbt_transformer import DbtTransformer
from .snowflake_connector import SnowflakeConnector
from .databricks_connector import DatabricksConnector

logger = logging.getLogger(__name__)

__all__ = [
    "SparkProcessor",
    "KafkaStream",
    "DbtTransformer",
    "SnowflakeConnector",
    "DatabricksConnector",
]

_instances: dict = {}


def get_spark_processor(**kwargs) -> SparkProcessor:
    if "spark_processor" not in _instances:
        _instances["spark_processor"] = SparkProcessor(**kwargs)
    return _instances["spark_processor"]


def get_kafka_stream(**kwargs) -> KafkaStream:
    if "kafka_stream" not in _instances:
        _instances["kafka_stream"] = KafkaStream(**kwargs)
    return _instances["kafka_stream"]


def get_dbt_transformer(**kwargs) -> DbtTransformer:
    if "dbt_transformer" not in _instances:
        _instances["dbt_transformer"] = DbtTransformer(**kwargs)
    return _instances["dbt_transformer"]


def get_snowflake_connector(**kwargs) -> SnowflakeConnector:
    if "snowflake_connector" not in _instances:
        _instances["snowflake_connector"] = SnowflakeConnector(**kwargs)
    return _instances["snowflake_connector"]


def get_databricks_connector(**kwargs) -> DatabricksConnector:
    if "databricks_connector" not in _instances:
        _instances["databricks_connector"] = DatabricksConnector(**kwargs)
    return _instances["databricks_connector"]


def register_all(registry):
    registry.register(
        "spark", "data_pipeline", "3.5.0",
        "Apache Spark: distributed processing, SQL, streaming, ML pipelines",
        get_spark_processor(),
    )
    registry.register(
        "kafka", "data_pipeline", "3.7.0",
        "Apache Kafka: async producer, consumer, stream topology, schema registry",
        get_kafka_stream(),
    )
    registry.register(
        "dbt", "data_pipeline", "1.8.0",
        "dbt: data transformations, testing, documentation, source freshness",
        get_dbt_transformer(),
    )
    registry.register(
        "snowflake", "data_pipeline", "7.x",
        "Snowflake: connection pool, COPY INTO, Snowpark, tasks, streams",
        get_snowflake_connector(),
    )
    registry.register(
        "databricks", "data_pipeline", "15.x",
        "Databricks: clusters, jobs, Unity Catalog, Delta Sharing, MLflow",
        get_databricks_connector(),
    )


def reset_instances():
    _instances.clear()
