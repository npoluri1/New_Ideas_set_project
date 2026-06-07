from __future__ import annotations

import logging
import time

from fastapi import APIRouter, HTTPException

from .models import (
    DataResponse,
    DatabricksRunRequest,
    DbtRunRequest,
    KafkaConsumeRequest,
    KafkaProduceRequest,
    SnowflakeQueryRequest,
    SparkStreamRequest,
    SparkTransformRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/data", tags=["data"])


@router.post("/spark/transform", response_model=DataResponse)
async def spark_transform(req: SparkTransformRequest):
    start = time.perf_counter()
    try:
        from ..data_pipeline.spark_processor import SparkProcessor
        processor = SparkProcessor()
        df = processor.sql(req.query)
        if req.output_path:
            processor.write(df, req.output_path, format=req.output_format)
        count = df.count() if hasattr(df, "count") else 0
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(
            tool="spark", action="transform", success=True,
            result={"rows_affected": count, "query": req.query[:100]},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(tool="spark", action="transform", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/spark/stream", response_model=DataResponse)
async def spark_stream(req: SparkStreamRequest):
    start = time.perf_counter()
    try:
        from ..data_pipeline.spark_processor import SparkProcessor
        processor = SparkProcessor()
        stream_df = processor.read_stream(req.source_path, format=req.format)
        query = processor.write_stream(stream_df, req.sink_path, format=req.format)
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(
            tool="spark", action="stream", success=True,
            result={"query_name": query.name if hasattr(query, "name") else "started"},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(tool="spark", action="stream", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/kafka/produce", response_model=DataResponse)
async def kafka_produce(req: KafkaProduceRequest):
    start = time.perf_counter()
    try:
        from ..data_pipeline.kafka_stream import KafkaStream
        stream = KafkaStream()
        result = await stream.produce(topic=req.topic, value=req.message, key=req.key, headers=req.headers)
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(
            tool="kafka", action="produce", success=True,
            result={"topic": req.topic, "partition": getattr(result, "partition", 0), "offset": getattr(result, "offset", 0)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(tool="kafka", action="produce", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/kafka/consume", response_model=DataResponse)
async def kafka_consume(req: KafkaConsumeRequest):
    start = time.perf_counter()
    try:
        from ..data_pipeline.kafka_stream import KafkaStream
        stream = KafkaStream()
        messages = await stream.consume(topic=req.topic, group_id=req.group_id, max_messages=req.max_messages, timeout_ms=req.timeout_ms)
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(
            tool="kafka", action="consume", success=True,
            result={"messages": messages, "count": len(messages)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(tool="kafka", action="consume", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/dbt/run", response_model=DataResponse)
async def dbt_run(req: DbtRunRequest):
    start = time.perf_counter()
    try:
        from ..data_pipeline.dbt_transformer import DbtTransformer
        transformer = DbtTransformer()
        result = transformer.run(command=req.command, models=req.models, vars=req.vars, target=req.target)
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(
            tool="dbt", action="run", success=True,
            result={"command": req.command, "success": result.success if hasattr(result, "success") else True},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(tool="dbt", action="run", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/snowflake/query", response_model=DataResponse)
async def snowflake_query(req: SnowflakeQueryRequest):
    start = time.perf_counter()
    try:
        from ..data_pipeline.snowflake_connector import SnowflakeConnector
        connector = SnowflakeConnector()
        result = connector.execute_query(req.query, params=req.params, warehouse=req.warehouse)
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(
            tool="snowflake", action="query", success=True,
            result={"row_count": len(result) if isinstance(result, list) else 0, "data": result if isinstance(result, list) else str(result)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(tool="snowflake", action="query", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/databricks/run", response_model=DataResponse)
async def databricks_run(req: DatabricksRunRequest):
    start = time.perf_counter()
    try:
        from ..data_pipeline.databricks_connector import DatabricksConnector
        connector = DatabricksConnector()
        result = connector.submit_job(
            job_name=req.job_name, task_key=req.task_key,
            notebook_path=req.notebook_path, parameters=req.parameters,
        )
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(
            tool="databricks", action="run", success=True,
            result={"job_id": result.get("job_id", str(result)) if isinstance(result, dict) else str(result)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DataResponse(tool="databricks", action="run", success=False, duration_ms=round(elapsed, 2), error=str(e))
