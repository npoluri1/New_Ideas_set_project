import logging
import time
import asyncio
from typing import Any, Callable, Dict, List, Optional, Union
from functools import wraps
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger(__name__)

try:
    from pyspark.sql import SparkSession, DataFrame, Row
    from pyspark.sql import functions as F
    from pyspark.sql.types import StructType, StructField, StringType, IntegerType, LongType, DoubleType, BooleanType, TimestampType, ArrayType, MapType
    from pyspark.sql.streaming import DataStreamReader, DataStreamWriter, StreamingQuery
    from pyspark.ml import Pipeline, PipelineModel
    from pyspark.ml.feature import VectorAssembler, StringIndexer, StandardScaler, OneHotEncoder
    from pyspark.ml.classification import RandomForestClassifier, LogisticRegression
    from pyspark.ml.regression import LinearRegression, GBTRegressor
    from pyspark.ml.evaluation import MulticlassClassificationEvaluator, RegressionEvaluator
    from pyspark.ml.tuning import CrossValidator, ParamGridBuilder
    from pyspark.sql.window import Window

    _spark_available = True
except ImportError:
    _spark_available = False
    SparkSession = None
    DataFrame = None
    F = None
    Pipeline = None
    Window = None

try:
    from delta import DeltaTable
    _delta_available = True
except ImportError:
    _delta_available = False
    DeltaTable = None


@dataclass
class SparkConfig:
    master: str = "local[*]"
    app_name: str = "AIStackSparkApp"
    executor_memory: str = "4g"
    driver_memory: str = "2g"
    executor_cores: int = 2
    shuffle_partitions: int = 200
    dynamic_allocation: bool = True
    adaptive_query: bool = True
    delta_enabled: bool = True
    warehouse_dir: Optional[str] = None
    extra_configs: Dict[str, str] = None


def _check_spark(fn):
    @wraps(fn)
    def wrapper(self, *args, **kwargs):
        if not _spark_available:
            raise RuntimeError("PySpark is not installed. Run: pip install pyspark")
        return fn(self, *args, **kwargs)
    return wrapper


class SparkProcessor:
    def __init__(self, config: Optional[SparkConfig] = None):
        self.config = config or SparkConfig()
        self._spark: Optional[SparkSession] = None
        self._udfs: Dict[str, Any] = {}
        self._active_queries: Dict[str, Any] = {}

    @property
    def spark(self) -> SparkSession:
        if self._spark is None:
            self._spark = self._create_session()
        return self._spark

    @_check_spark
    def _create_session(self) -> SparkSession:
        builder = SparkSession.builder \
            .appName(self.config.app_name) \
            .master(self.config.master)

        builder = builder.config("spark.executor.memory", self.config.executor_memory)
        builder = builder.config("spark.driver.memory", self.config.driver_memory)
        builder = builder.config("spark.executor.cores", self.config.executor_cores)
        builder = builder.config("spark.sql.shuffle.partitions", self.config.shuffle_partitions)
        builder = builder.config("spark.sql.adaptive.enabled", str(self.config.adaptive_query).lower())

        if self.config.dynamic_allocation:
            builder = builder.config("spark.dynamicAllocation.enabled", "true")
            builder = builder.config("spark.dynamicAllocation.minExecutors", "1")
            builder = builder.config("spark.dynamicAllocation.maxExecutors", "10")

        if self.config.delta_enabled and _delta_available:
            builder = builder.config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
            builder = builder.config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")

        if self.config.warehouse_dir:
            builder = builder.config("spark.sql.warehouse.dir", self.config.warehouse_dir)

        if self.config.extra_configs:
            for k, v in self.config.extra_configs.items():
                builder = builder.config(k, v)

        session = builder.getOrCreate()
        session.sparkContext.setLogLevel("WARN")
        logger.info(f"SparkSession created: {self.config.app_name} @ {self.config.master}")
        return session

    def stop(self):
        if self._spark:
            self._spark.stop()
            self._spark = None
            logger.info("SparkSession stopped")

    @property
    def is_active(self) -> bool:
        return self._spark is not None and not self._spark._jsc.sc().isStopped()

    def restart(self):
        self.stop()
        return self._create_session()

    def read_csv(self, path: str, header: bool = True, infer_schema: bool = True, **options) -> DataFrame:
        reader = self.spark.read.csv(path, header=header, inferSchema=infer_schema)
        for k, v in options.items():
            reader = reader.option(k, v)
        return reader

    def read_json(self, path: str, multi_line: bool = False, **options) -> DataFrame:
        reader = self.spark.read.json(path, multiLine=multi_line)
        for k, v in options.items():
            reader = reader.option(k, v)
        return reader

    def read_parquet(self, path: str, **options) -> DataFrame:
        reader = self.spark.read.parquet(path)
        for k, v in options.items():
            reader = reader.option(k, v)
        return reader

    def read_delta(self, path: str, version: Optional[int] = None) -> DataFrame:
        if not _delta_available:
            raise RuntimeError("Delta Lake not installed. Run: pip install delta-spark")
        reader = self.spark.read.format("delta")
        if version is not None:
            reader = reader.option("versionAsOf", version)
        return reader.load(path)

    def read_table(self, table_name: str) -> DataFrame:
        return self.spark.read.table(table_name)

    def read_jdbc(self, url: str, table: str, properties: Dict[str, str], **options) -> DataFrame:
        reader = self.spark.read.jdbc(url=url, table=table, properties=properties)
        for k, v in options.items():
            reader = reader.option(k, v)
        return reader

    def sql(self, query: str) -> DataFrame:
        return self.spark.sql(query)

    def create_temp_view(self, df: DataFrame, view_name: str):
        df.createOrReplaceTempView(view_name)

    def query_sql(self, df: DataFrame, view_name: str, query: str, **params) -> DataFrame:
        df.createOrReplaceTempView(view_name)
        if params:
            for k, v in params.items():
                self.spark.conf.set(f"spark.sql.{k}", v)
        return self.spark.sql(query)

    def select(self, df: DataFrame, *cols: str) -> DataFrame:
        return df.select(*[F.col(c) if isinstance(c, str) else c for c in cols])

    def filter(self, df: DataFrame, condition: Union[str, Any]) -> DataFrame:
        return df.filter(condition)

    def group_by(self, df: DataFrame, *cols: str) -> Any:
        return df.groupBy(*cols)

    def aggregate(self, df: DataFrame, group_cols: List[str], aggregations: Dict[str, str]) -> DataFrame:
        agg_exprs = []
        for col_name, agg_type in aggregations.items():
            agg_fn = getattr(F, agg_type.lower(), None)
            if agg_fn:
                agg_exprs.append(agg_fn(col_name).alias(f"{col_name}_{agg_type.lower()}"))
            else:
                agg_exprs.append(F.expr(f"{agg_type}({col_name})").alias(f"{col_name}_{agg_type.lower()}"))
        return df.groupBy(*group_cols).agg(*agg_exprs)

    def join(self, left: DataFrame, right: DataFrame, on: Union[str, List[str]], how: str = "inner") -> DataFrame:
        return left.join(right, on=on, how=how)

    def union(self, *dfs: DataFrame) -> DataFrame:
        result = dfs[0]
        for df in dfs[1:]:
            result = result.union(df)
        return result

    def drop_duplicates(self, df: DataFrame, subset: Optional[List[str]] = None) -> DataFrame:
        return df.dropDuplicates(subset=subset)

    def fillna(self, df: DataFrame, value: Any = 0, subset: Optional[List[str]] = None) -> DataFrame:
        return df.fillna(value, subset=subset)

    def dropna(self, df: DataFrame, how: str = "any", thresh: Optional[int] = None, subset: Optional[List[str]] = None) -> DataFrame:
        return df.dropna(how=how, thresh=thresh, subset=subset)

    def with_column(self, df: DataFrame, col_name: str, expression: Any) -> DataFrame:
        return df.withColumn(col_name, expression)

    def rename_column(self, df: DataFrame, existing: str, new: str) -> DataFrame:
        return df.withColumnRenamed(existing, new)

    def cast_column(self, df: DataFrame, col_name: str, cast_type: str) -> DataFrame:
        return df.withColumn(col_name, F.col(col_name).cast(cast_type))

    def add_monotonically_increasing_id(self, df: DataFrame) -> DataFrame:
        return df.withColumn("row_id", F.monotonically_increasing_id())

    def sample(self, df: DataFrame, fraction: float, seed: Optional[int] = None) -> DataFrame:
        return df.sample(fraction=fraction, seed=seed)

    @property
    def pipeline(self):
        return Pipeline

    def build_pipeline(self, stages: List[Any]) -> Pipeline:
        return Pipeline(stages=stages)

    def fit_pipeline(self, pipeline: Pipeline, df: DataFrame) -> PipelineModel:
        return pipeline.fit(df)

    def transform_pipeline(self, model: PipelineModel, df: DataFrame) -> DataFrame:
        return model.transform(df)

    def vector_assembler(self, input_cols: List[str], output_col: str = "features", handle_invalid: str = "skip") -> VectorAssembler:
        return VectorAssembler(inputCols=input_cols, outputCol=output_col, handleInvalid=handle_invalid)

    def string_indexer(self, input_col: str, output_col: Optional[str] = None, handle_invalid: str = "keep") -> StringIndexer:
        return StringIndexer(inputCol=input_col, outputCol=output_col or f"{input_col}_indexed", handleInvalid=handle_invalid)

    def standard_scaler(self, input_col: str = "features", output_col: str = "scaled_features", with_mean: bool = True, with_std: bool = True) -> StandardScaler:
        return StandardScaler(inputCol=input_col, outputCol=output_col, withMean=with_mean, withStd=with_std)

    def one_hot_encoder(self, input_col: str, output_col: Optional[str] = None) -> OneHotEncoder:
        return OneHotEncoder(inputCol=input_col, outputCol=output_col or f"{input_col}_ohe")

    def random_forest_classifier(self, features_col: str = "features", label_col: str = "label", **kwargs) -> RandomForestClassifier:
        return RandomForestClassifier(featuresCol=features_col, labelCol=label_col, **kwargs)

    def logistic_regression(self, features_col: str = "features", label_col: str = "label", **kwargs) -> LogisticRegression:
        return LogisticRegression(featuresCol=features_col, labelCol=label_col, **kwargs)

    def linear_regression(self, features_col: str = "features", label_col: str = "label", **kwargs) -> LinearRegression:
        return LinearRegression(featuresCol=features_col, labelCol=label_col, **kwargs)

    def gbt_regressor(self, features_col: str = "features", label_col: str = "label", **kwargs) -> GBTRegressor:
        return GBTRegressor(featuresCol=features_col, labelCol=label_col, **kwargs)

    def cross_validate(self, estimator: Any, evaluator: Any, df: DataFrame, param_grid: Any, num_folds: int = 3) -> CrossValidator:
        cv = CrossValidator(estimator=estimator, evaluator=evaluator, estimatorParamMaps=param_grid, numFolds=num_folds)
        return cv.fit(df)

    def classification_evaluator(self, label_col: str = "label", prediction_col: str = "prediction", metric: str = "f1") -> MulticlassClassificationEvaluator:
        return MulticlassClassificationEvaluator(labelCol=label_col, predictionCol=prediction_col, metricName=metric)

    def regression_evaluator(self, label_col: str = "label", prediction_col: str = "prediction", metric: str = "rmse") -> RegressionEvaluator:
        return RegressionEvaluator(labelCol=label_col, predictionCol=prediction_col, metricName=metric)

    def param_grid(self) -> ParamGridBuilder:
        return ParamGridBuilder()

    def register_udf(self, name: str, func: Callable, return_type: Any = StringType()):
        udf = F.udf(func, return_type)
        self.spark.udf.register(name, udf)
        self._udfs[name] = udf
        logger.debug(f"UDF registered: {name}")
        return udf

    def register_pandas_udf(self, name: str, func: Callable, return_type: Any = StringType(), function_type: str = "SCALAR"):
        pandas_udf = F.pandas_udf(func, return_type=return_type, functionType=function_type)
        self.spark.udf.register(name, pandas_udf)
        self._udfs[name] = pandas_udf
        logger.debug(f"Pandas UDF registered: {name}")
        return pandas_udf

    def window(self, partition_by: List[str], order_by: List[str] = None, rows_between: tuple = None, range_between: tuple = None) -> Window:
        w = Window.partitionBy(*partition_by)
        if order_by:
            w = w.orderBy(*order_by)
        if rows_between:
            w = w.rowsBetween(*rows_between)
        if range_between:
            w = w.rangeBetween(*range_between)
        return w

    def row_number(self) -> Any:
        return F.row_number()

    def rank(self) -> Any:
        return F.rank()

    def dense_rank(self) -> Any:
        return F.dense_rank()

    def lag(self, col: str, offset: int = 1, default: Any = None) -> Any:
        return F.lag(col, offset, default)

    def lead(self, col: str, offset: int = 1, default: Any = None) -> Any:
        return F.lead(col, offset, default)

    def read_stream_text(self, path: str, **options) -> DataStreamReader:
        reader = self.spark.readStream.text(path)
        for k, v in options.items():
            reader = reader.option(k, v)
        return reader

    def read_stream_json(self, path: str, schema: Optional[StructType] = None, **options) -> DataStreamReader:
        reader = self.spark.readStream.schema(schema) if schema else self.spark.readStream
        reader = reader.json(path)
        for k, v in options.items():
            reader = reader.option(k, v)
        return reader

    def read_stream_kafka(self, topics: List[str], bootstrap_servers: str = "localhost:9092", **options) -> DataFrame:
        reader = self.spark.readStream \
            .format("kafka") \
            .option("kafka.bootstrap.servers", bootstrap_servers) \
            .option("subscribe", ",".join(topics))
        for k, v in options.items():
            reader = reader.option(k, v)
        return reader.load()

    def start_stream_query(self, df: DataFrame, output_path: str, query_name: str = "stream_query", output_mode: str = "append", trigger_interval: str = "10 seconds", checkpoint_location: Optional[str] = None) -> StreamingQuery:
        writer: DataStreamWriter = df.writeStream \
            .outputMode(output_mode) \
            .queryName(query_name) \
            .trigger(processingTime=trigger_interval)

        if checkpoint_location:
            writer = writer.option("checkpointLocation", checkpoint_location)

        query = writer.start(output_path)
        self._active_queries[query_name] = query
        logger.info(f"Stream query started: {query_name}")
        return query

    def start_stream_foreach_batch(self, df: DataFrame, func: Callable, query_name: str = "foreach_batch", trigger_interval: str = "10 seconds", output_mode: str = "append", checkpoint_location: Optional[str] = None) -> StreamingQuery:
        writer = df.writeStream \
            .outputMode(output_mode) \
            .queryName(query_name) \
            .trigger(processingTime=trigger_interval) \
            .foreachBatch(func)

        if checkpoint_location:
            writer = writer.option("checkpointLocation", checkpoint_location)

        query = writer.start()
        self._active_queries[query_name] = query
        return query

    def start_stream_console(self, df: DataFrame, query_name: str = "console_stream", trigger_interval: str = "5 seconds") -> StreamingQuery:
        query = df.writeStream \
            .outputMode("append") \
            .queryName(query_name) \
            .trigger(processingTime=trigger_interval) \
            .format("console") \
            .start()
        self._active_queries[query_name] = query
        return query

    def stop_query(self, query_name: str):
        query = self._active_queries.pop(query_name, None)
        if query:
            query.stop()
            logger.info(f"Stream query stopped: {query_name}")

    def stop_all_queries(self):
        for name, query in self._active_queries.items():
            query.stop()
        self._active_queries.clear()
        logger.info("All stream queries stopped")

    def await_any_query(self, timeout: int = 300):
        for query in self._active_queries.values():
            query.awaitTermination(timeout)

    def delta_write(self, df: DataFrame, path: str, mode: str = "overwrite", partition_by: Optional[List[str]] = None, merge_schema: bool = True):
        if not _delta_available:
            raise RuntimeError("Delta Lake not installed. Run: pip install delta-spark")
        writer = df.write.format("delta").mode(mode)
        if partition_by:
            writer = writer.partitionBy(*partition_by)
        if merge_schema:
            writer = writer.option("mergeSchema", "true")
        writer.save(path)
        logger.info(f"Delta write to {path} ({mode})")

    def delta_merge(self, target_path: str, source_df: DataFrame, merge_condition: str, updates: Dict[str, Any] = None, inserts: Dict[str, Any] = None):
        if not _delta_available:
            raise RuntimeError("Delta Lake not installed. Run: pip install delta-spark")
        delta_table = DeltaTable.forPath(self.spark, target_path)
        merge_builder = delta_table.alias("target").merge(source_df.alias("source"), merge_condition)
        if updates:
            merge_builder = merge_builder.whenMatchedUpdate(set=updates)
        if inserts:
            merge_builder = merge_builder.whenNotMatchedInsert(values=inserts)
        merge_builder.execute()
        logger.info(f"Delta merge on {target_path}")

    def delta_history(self, path: str) -> DataFrame:
        if not _delta_available:
            raise RuntimeError("Delta Lake not installed")
        return DeltaTable.forPath(self.spark, path).history()

    def delta_vacuum(self, path: str, retention_hours: int = 168):
        if not _delta_available:
            raise RuntimeError("Delta Lake not installed")
        DeltaTable.forPath(self.spark, path).vacuum(retention_hours)

    def write_parquet(self, df: DataFrame, path: str, mode: str = "overwrite", partition_by: Optional[List[str]] = None):
        writer = df.write.mode(mode).format("parquet")
        if partition_by:
            writer = writer.partitionBy(*partition_by)
        writer.save(path)

    def write_csv(self, df: DataFrame, path: str, mode: str = "overwrite", header: bool = True):
        df.write.mode(mode).option("header", header).csv(path)

    def write_jdbc(self, df: DataFrame, url: str, table: str, properties: Dict[str, str], mode: str = "append"):
        df.write.jdbc(url=url, table=table, mode=mode, properties=properties)

    def count(self, df: DataFrame) -> int:
        return df.count()

    def show(self, df: DataFrame, n: int = 20, truncate: Union[bool, int] = True):
        df.show(n=n, truncate=truncate)

    def describe(self, df: DataFrame, *cols: str) -> DataFrame:
        return df.describe(*cols)

    def summary(self, df: DataFrame) -> DataFrame:
        return df.summary()

    def columns(self, df: DataFrame) -> List[str]:
        return df.columns

    def schema(self, df: DataFrame) -> StructType:
        return df.schema

    def cache(self, df: DataFrame) -> DataFrame:
        return df.cache()

    def persist(self, df: DataFrame, storage_level: str = "MEMORY_AND_DISK"):
        from pyspark import StorageLevel
        level = getattr(StorageLevel, storage_level, StorageLevel.MEMORY_AND_DISK)
        return df.persist(level)

    def unpersist(self, df: DataFrame):
        df.unpersist()

    def repartition(self, df: DataFrame, n: int, *cols: str) -> DataFrame:
        if cols:
            return df.repartition(n, *cols)
        return df.repartition(n)

    def coalesce(self, df: DataFrame, n: int) -> DataFrame:
        return df.coalesce(n)

    def checkpoint(self, df: DataFrame, eager: bool = True) -> DataFrame:
        return df.checkpoint(eager=eager)

    def explain(self, df: DataFrame, extended: bool = False):
        df.explain(extended=extended)

    def write_delta_stream(self, df: DataFrame, path: str, checkpoint_location: str, output_mode: str = "append", trigger_interval: str = "10 seconds", query_name: str = "delta_stream") -> StreamingQuery:
        writer = df.writeStream \
            .format("delta") \
            .outputMode(output_mode) \
            .queryName(query_name) \
            .trigger(processingTime=trigger_interval) \
            .option("checkpointLocation", checkpoint_location)
        query = writer.start(path)
        self._active_queries[query_name] = query
        return query

    def read_stream_delta(self, path: str, **options) -> DataFrame:
        reader = self.spark.readStream.format("delta").load(path)
        for k, v in options.items():
            reader = reader.option(k, v)
        return reader

    async def async_run_batch(self, query: str) -> Dict[str, Any]:
        loop = asyncio.get_event_loop()
        start = time.time()
        try:
            df = await loop.run_in_executor(None, self.sql, query)
            count = await loop.run_in_executor(None, df.count)
            return {"status": "success", "query": query[:80], "row_count": count, "duration_ms": (time.time() - start) * 1000}
        except Exception as e:
            logger.error(f"Async batch failed: {e}")
            return {"status": "error", "query": query[:80], "error": str(e), "duration_ms": (time.time() - start) * 1000}

    async def async_batch_pipeline(self, queries: List[str]) -> List[Dict[str, Any]]:
        return await asyncio.gather(*[self.async_run_batch(q) for q in queries])
