import json
import logging
import asyncio
import time
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)

try:
    import snowflake.connector as sf_connector
    from snowflake.connector import DictCursor, SnowflakeConnection
    from snowflake.connector.pandas_tools import write_pandas
    _snowflake_available = True
except ImportError:
    _snowflake_available = False
    sf_connector = None
    SnowflakeConnection = None

try:
    from snowflake.snowpark import Session
    from snowflake.snowpark.functions import col, when, lit, sum_, avg, count, max_, min_
    from snowflake.snowpark.types import StructType, StructField, StringType, IntegerType, DoubleType, TimestampType
    _snowpark_available = True
except ImportError:
    _snowpark_available = False
    Session = None
    col = None

try:
    import pandas as pd
    _pandas_available = True
except ImportError:
    _pandas_available = False


class SnowflakeWarehouseSize(str, Enum):
    XSMALL = "XSMALL"
    SMALL = "SMALL"
    MEDIUM = "MEDIUM"
    LARGE = "LARGE"
    XLARGE = "XLARGE"
    XXLARGE = "XXLARGE"
    XXXLARGE = "XXXLARGE"

class WarehouseState(str, Enum):
    STARTED = "STARTED"
    SUSPENDED = "SUSPENDED"
    RESUMING = "RESUMING"
    SUSPENDING = "SUSPENDING"


@dataclass
class SnowflakeConnConfig:
    account: str = ""
    user: str = ""
    password: Optional[str] = None
    role: str = "SYSADMIN"
    warehouse: str = "COMPUTE_WH"
    database: str = ""
    schema: str = "PUBLIC"
    authenticator: str = "snowflake"
    private_key: Optional[str] = None
    private_key_path: Optional[str] = None
    token: Optional[str] = None
    ocsp_fail_open: bool = True
    session_parameters: Dict[str, Any] = field(default_factory=dict)
    application: str = "AIStack"
    login_timeout: int = 60
    network_timeout: int = 60
    max_retries: int = 3

    @classmethod
    def from_env(cls):
        import os
        return cls(
            account=os.getenv("SNOWFLAKE_ACCOUNT", ""),
            user=os.getenv("SNOWFLAKE_USER", ""),
            password=os.getenv("SNOWFLAKE_PASSWORD", ""),
            role=os.getenv("SNOWFLAKE_ROLE", "SYSADMIN"),
            warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
            database=os.getenv("SNOWFLAKE_DATABASE", ""),
            schema=os.getenv("SNOWFLAKE_SCHEMA", "PUBLIC"),
        )


class ConnectionPool:
    def __init__(self, config: SnowflakeConnConfig, min_size: int = 1, max_size: int = 10):
        self.config = config
        self.min_size = min_size
        self.max_size = max_size
        self._pool: List[Any] = []
        self._in_use: List[Any] = []
        self._lock = asyncio.Lock()

    async def get_connection(self) -> Any:
        async with self._lock:
            if self._pool:
                conn = self._pool.pop()
                self._in_use.append(conn)
                return conn
            if len(self._in_use) < self.max_size:
                conn = await asyncio.to_thread(self._create_connection)
                self._in_use.append(conn)
                return conn
            raise RuntimeError("Connection pool exhausted")

    async def release(self, conn: Any):
        async with self._lock:
            if conn in self._in_use:
                self._in_use.remove(conn)
                self._pool.append(conn)

    async def close_all(self):
        async with self._lock:
            for conn in self._pool + self._in_use:
                try:
                    conn.close()
                except Exception:
                    pass
            self._pool.clear()
            self._in_use.clear()

    def _create_connection(self) -> Any:
        conn_kwargs = {
            "account": self.config.account,
            "user": self.config.user,
            "role": self.config.role,
            "warehouse": self.config.warehouse,
            "database": self.config.database,
            "schema": self.config.schema,
            "authenticator": self.config.authenticator,
            "ocsp_fail_open": self.config.ocsp_fail_open,
            "application": self.config.application,
            "login_timeout": self.config.login_timeout,
            "network_timeout": self.config.network_timeout,
        }
        if self.config.password:
            conn_kwargs["password"] = self.config.password
        if self.config.private_key:
            conn_kwargs["private_key"] = self.config.private_key
        if self.config.token:
            conn_kwargs["token"] = self.config.token
        if self.config.session_parameters:
            conn_kwargs["session_parameters"] = self.config.session_parameters
        return sf_connector.connect(**conn_kwargs)


class SnowflakeConnector:
    def __init__(self, config: Optional[SnowflakeConnConfig] = None, pool_size: int = 5):
        self.config = config or SnowflakeConnConfig()
        self._pool: Optional[ConnectionPool] = None
        self._pool_size = pool_size
        self._snowpark_session: Any = None
        self._active_warehouses: Dict[str, str] = {}

    @property
    def pool(self) -> ConnectionPool:
        if self._pool is None:
            if not _snowflake_available:
                raise RuntimeError("snowflake-connector-python not installed. Run: pip install snowflake-connector-python")
            self._pool = ConnectionPool(self.config, max_size=self._pool_size)
        return self._pool

    def _get_connection(self) -> Any:
        if not _snowflake_available:
            raise RuntimeError("snowflake-connector-python not installed")
        return self.pool._create_connection()

    @property
    def snowpark_session(self) -> Any:
        if self._snowpark_session is None:
            if not _snowpark_available:
                raise RuntimeError("snowflake-snowpark-python not installed")
            connection_params = {
                "account": self.config.account,
                "user": self.config.user,
                "role": self.config.role,
                "warehouse": self.config.warehouse,
                "database": self.config.database,
                "schema": self.config.schema,
            }
            if self.config.password:
                connection_params["password"] = self.config.password
            self._snowpark_session = Session.builder.configs(connection_params).create()
        return self._snowpark_session

    def execute(self, query: str, params: Optional[Dict[str, Any]] = None, timeout: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor(DictCursor)
            if timeout:
                cursor.execute(f"ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = {timeout}")
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            if cursor.description:
                return cursor.fetchall()
            return []
        finally:
            conn.close()

    def execute_many(self, query: str, params_list: List[Dict[str, Any]]) -> int:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            for params in params_list:
                cursor.execute(query, params)
            return cursor.rowcount
        finally:
            conn.close()

    async def execute_async(self, query: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor(DictCursor)
            cursor.execute_async(query, params) if params else cursor.execute_async(query)
            query_id = cursor.sfqid
            while True:
                status = cursor.is_still_running()
                if not status:
                    break
                await asyncio.sleep(1)
            if cursor.description:
                results = cursor.fetchall()
            else:
                results = []
            return {"query_id": query_id, "rows": results, "row_count": cursor.rowcount}
        finally:
            conn.close()

    def execute_file(self, sql_file: str) -> List[Dict[str, Any]]:
        path = Path(sql_file)
        if not path.exists():
            raise FileNotFoundError(f"SQL file not found: {sql_file}")
        sql = path.read_text(encoding="utf-8")
        statements = [s.strip() for s in sql.replace("\n", " ").split(";") if s.strip()]
        results = []
        for stmt in statements:
            results.extend(self.execute(stmt))
        return results

    def create_warehouse(self, name: str, size: SnowflakeWarehouseSize = SnowflakeWarehouseSize.XSMALL, auto_suspend: int = 300, auto_resume: bool = True, initially_suspended: bool = True):
        sql = f"""
        CREATE WAREHOUSE IF NOT EXISTS {name}
        WITH WAREHOUSE_SIZE = '{size.value}'
        AUTO_SUSPEND = {auto_suspend}
        AUTO_RESUME = {str(auto_resume).upper()}
        INITIALLY_SUSPENDED = {str(initially_suspended).upper()}
        """
        self.execute(sql)
        logger.info(f"Warehouse created: {name} ({size.value})")

    def alter_warehouse(self, name: str, size: Optional[SnowflakeWarehouseSize] = None, auto_suspend: Optional[int] = None, resume: Optional[bool] = None, suspend: Optional[bool] = None):
        clauses = []
        if size:
            clauses.append(f"WAREHOUSE_SIZE = '{size.value}'")
        if auto_suspend is not None:
            clauses.append(f"AUTO_SUSPEND = {auto_suspend}")
        if resume:
            clauses.append("RESUME")
        if suspend:
            clauses.append("SUSPEND")
        if not clauses:
            return
        sql = f"ALTER WAREHOUSE {name} " + " ".join(clauses)
        self.execute(sql)

    def drop_warehouse(self, name: str):
        self.execute(f"DROP WAREHOUSE IF EXISTS {name}")

    def list_warehouses(self) -> List[Dict[str, Any]]:
        return self.execute("SHOW WAREHOUSES")

    def get_warehouse_status(self, name: str) -> Optional[str]:
        rows = self.execute(f"SELECT STATE FROM INFORMATION_SCHEMA.WAREHOUSES WHERE WAREHOUSE_NAME = '{name}'")
        return rows[0]["STATE"] if rows else None

    def use_warehouse(self, name: str):
        self.execute(f"USE WAREHOUSE {name}")

    def use_database(self, name: str):
        self.execute(f"USE DATABASE {name}")

    def use_schema(self, name: str):
        self.execute(f"USE SCHEMA {name}")

    def use_role(self, name: str):
        self.execute(f"USE ROLE {name}")

    def create_stage(self, name: str, url: Optional[str] = None, credentials: Optional[Dict[str, str]] = None, file_format: Optional[str] = None, directory: bool = False):
        clauses = [f"CREATE STAGE IF NOT EXISTS {name}"]
        if url:
            clauses.append(f"URL = '{url}'")
        if credentials:
            cred_str = ", ".join(f"{k} = '{v}'" for k, v in credentials.items())
            clauses.append(f"CREDENTIALS = ({cred_str})")
        if file_format:
            clauses.append(f"FILE_FORMAT = {file_format}")
        if directory:
            clauses.append("DIRECTORY = (ENABLE = TRUE)")
        self.execute(" ".join(clauses))
        logger.info(f"Stage created: {name}")

    def drop_stage(self, name: str):
        self.execute(f"DROP STAGE IF EXISTS {name}")

    def list_stages(self) -> List[Dict[str, Any]]:
        return self.execute("SHOW STAGES")

    def list_stage_files(self, stage_name: str, pattern: Optional[str] = None) -> List[Dict[str, Any]]:
        sql = f"LIST @{stage_name}"
        if pattern:
            sql += f" PATTERN = '{pattern}'"
        return self.execute(sql)

    def remove_stage_file(self, stage_name: str, file_path: str):
        self.execute(f"REMOVE @{stage_name}/{file_path}")

    def copy_into(self, table: str, stage_location: str, file_format: str = "CSV", pattern: Optional[str] = None, validation_mode: Optional[str] = None, force: bool = False, transform: Optional[str] = None):
        sql_parts = [f"COPY INTO {table}"]
        if transform:
            sql_parts.append(f"FROM (SELECT {transform} FROM @{stage_location})")
        else:
            sql_parts.append(f"FROM @{stage_location}")
        sql_parts.append(f"FILE_FORMAT = (FORMAT_NAME = {file_format})")
        if pattern:
            sql_parts.append(f"PATTERN = '{pattern}'")
        if validation_mode:
            sql_parts.append(f"VALIDATION_MODE = '{validation_mode}'")
        if force:
            sql_parts.append("FORCE = TRUE")
        self.execute(" ".join(sql_parts))
        logger.info(f"COPY INTO {table} from @{stage_location}")

    def copy_into_from_values(self, table: str, columns: List[str], values: List[List[Any]], file_format: str = "CSV"):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            col_list = ", ".join(columns)
            placeholders = ", ".join(["%s"] * len(columns))
            insert_sql = f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})"
            cursor.executemany(insert_sql, values)
            conn.commit()
            logger.info(f"COPY INTO {table}: {len(values)} rows")
        finally:
            conn.close()

    def copy_into_from_pandas(self, table: str, df: Any, chunk_size: int = 50000):
        if not _pandas_available:
            raise RuntimeError("pandas not installed")
        conn = self._get_connection()
        try:
            success, num_chunks, num_rows, output = write_pandas(conn, df, table, chunk_size=chunk_size)
            logger.info(f"write_pandas to {table}: {num_rows} rows, {num_chunks} chunks")
            return {"success": success, "rows": num_rows, "chunks": num_chunks}
        finally:
            conn.close()

    def create_file_format(self, name: str, format_type: str = "CSV", options: Optional[Dict[str, Any]] = None):
        opts = options or {}
        opts_str = " ".join(f"{k} = {v}" if isinstance(v, (int, float)) else f"{k} = '{v}'" for k, v in opts.items())
        sql = f"CREATE OR REPLACE FILE FORMAT {name} TYPE = {format_type} {opts_str}"
        self.execute(sql)

    def snowpark_sql(self, query: str) -> Any:
        return self.snowpark_session.sql(query)

    def snowpark_table(self, table_name: str) -> Any:
        return self.snowpark_session.table(table_name)

    def snowpark_df(self, table_name: str) -> Any:
        return self.snowpark_session.table(table_name)

    def snowpark_filter(self, df: Any, condition: Any) -> Any:
        return df.filter(condition)

    def snowpark_select(self, df: Any, *cols: Any) -> Any:
        return df.select(*cols)

    def snowpark_group_by(self, df: Any, *cols: Any) -> Any:
        return df.group_by(*cols)

    def snowpark_agg(self, grouped: Any, aggs: Dict[str, str]) -> Any:
        exprs = []
        for col_name, agg_type in aggs.items():
            fn = {"sum": sum_, "avg": avg, "count": count, "max": max_, "min": min_}.get(agg_type.lower())
            if fn:
                exprs.append(fn(col(col_name)).alias(f"{col_name}_{agg_type.lower()}"))
        return grouped.agg(*exprs)

    def snowpark_to_pandas(self, df: Any):
        return df.to_pandas()

    def snowpark_to_df(self, df: Any) -> Any:
        return df.collect()

    def execute_stored_proc(self, proc_name: str, args: Optional[List[Any]] = None) -> Any:
        if args:
            placeholders = ", ".join(["?"] * len(args))
            sql = f"CALL {proc_name}({placeholders})"
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute(sql, args)
                return cursor.fetchall() if cursor.description else None
            finally:
                conn.close()
        else:
            return self.execute(f"CALL {proc_name}()")

    def create_stored_proc(self, name: str, body: str, return_type: str = "VARCHAR", args_def: Optional[List[Dict[str, str]]] = None, language: str = "PYTHON", runtime_version: str = "3.10", packages: Optional[List[str]] = None):
        arg_str = ""
        if args_def:
            arg_str = ", ".join(f"{a['name']} {a['type']}" for a in args_def)
        packages_str = ""
        if packages:
            packages_str = "PACKAGES = (" + ", ".join(f"'{p}'" for p in packages) + ")"
        sql = f"""
        CREATE OR REPLACE PROCEDURE {name}({arg_str})
        RETURNS {return_type}
        LANGUAGE {language}
        RUNTIME_VERSION = '{runtime_version}'
        {packages_str}
        HANDLER = 'run'
        AS
        
        {body}
        
        """
        self.execute(sql)

    def create_task(self, name: str, sql: str, warehouse: Optional[str] = None, schedule: Optional[str] = None, after: Optional[List[str]] = None, comment: Optional[str] = None):
        clauses = [f"CREATE OR REPLACE TASK {name}"]
        if warehouse:
            clauses.append(f"WAREHOUSE = {warehouse}")
        if schedule and not after:
            clauses.append(f"SCHEDULE = '{schedule}'")
        if after:
            clauses.append(f"AFTER {', '.join(after)}")
        if comment:
            clauses.append(f"COMMENT = '{comment}'")
        clauses.append(f"AS {sql}")
        self.execute(" ".join(clauses))

    def execute_task(self, name: str):
        self.execute(f"EXECUTE TASK {name}")

    def suspend_task(self, name: str):
        self.execute(f"ALTER TASK {name} SUSPEND")

    def resume_task(self, name: str):
        self.execute(f"ALTER TASK {name} RESUME")

    def drop_task(self, name: str):
        self.execute(f"DROP TASK IF EXISTS {name}")

    def list_tasks(self) -> List[Dict[str, Any]]:
        return self.execute("SHOW TASKS")

    def grant_task_permission(self, name: str, role: str):
        self.execute(f"GRANT OPERATE ON TASK {name} TO ROLE {role}")

    def create_stream(self, name: str, table: str, append_only: bool = False, show_initial: bool = False):
        sql = f"CREATE OR REPLACE STREAM {name} ON TABLE {table}"
        if append_only:
            sql += " APPEND_ONLY = TRUE"
        if show_initial:
            sql += " SHOW_INITIAL_ROWS = TRUE"
        self.execute(sql)
        logger.info(f"Stream created: {name} on {table}")

    def drop_stream(self, name: str):
        self.execute(f"DROP STREAM IF EXISTS {name}")

    def list_streams(self) -> List[Dict[str, Any]]:
        return self.execute("SHOW STREAMS")

    def consume_stream(self, stream_name: str) -> List[Dict[str, Any]]:
        return self.execute(f"SELECT * FROM {stream_name}")

    def create_change_tracking(self, table: str):
        self.execute(f"ALTER TABLE {table} SET CHANGE_TRACKING = TRUE")

    def list_changes(self, table: str, start_time: Optional[str] = None, end_time: Optional[str] = None) -> List[Dict[str, Any]]:
        clauses = [f"SELECT * FROM {table} CHANGES"]
        if start_time:
            clauses.append(f"AT(TIMESTAMP => '{start_time}'::TIMESTAMP)")
        if end_time:
            clauses.append(f"END(TIMESTAMP => '{end_time}'::TIMESTAMP)")
        return self.execute(" ".join(clauses))

    def create_table(self, name: str, columns: Dict[str, str], clustering_keys: Optional[List[str]] = None, transient: bool = False):
        col_defs = ", ".join(f"{c} {t}" for c, t in columns.items())
        sql = f"CREATE {'TRANSIENT' if transient else ''} TABLE IF NOT EXISTS {name} ({col_defs})"
        if clustering_keys:
            sql += f" CLUSTER BY ({', '.join(clustering_keys)})"
        self.execute(sql)

    def insert(self, table: str, data: Dict[str, Any]) -> int:
        cols = ", ".join(data.keys())
        placeholders = ", ".join(["%s"] * len(data))
        sql = f"INSERT INTO {table} ({cols}) VALUES ({placeholders})"
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, list(data.values()))
            conn.commit()
            return cursor.rowcount
        finally:
            conn.close()

    def truncate(self, table: str):
        self.execute(f"TRUNCATE TABLE {table}")

    def drop_table(self, name: str):
        self.execute(f"DROP TABLE IF EXISTS {name}")

    def list_tables(self, schema: Optional[str] = None) -> List[Dict[str, Any]]:
        if schema:
            return self.execute(f"SHOW TABLES IN SCHEMA {schema}")
        return self.execute("SHOW TABLES")

    def describe_table(self, name: str) -> List[Dict[str, Any]]:
        return self.execute(f"DESC TABLE {name}")

    def get_table_metadata(self, name: str) -> Optional[Dict[str, Any]]:
        parts = name.replace('"', "").split(".")
        if len(parts) == 3:
            catalog, schema, table = parts
        elif len(parts) == 2:
            catalog = self.config.database
            schema, table = parts
        else:
            catalog = self.config.database
            schema = self.config.schema
            table = name
        rows = self.execute(f"""
            SELECT * FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_CATALOG = '{catalog}'
              AND TABLE_SCHEMA = '{schema}'
              AND TABLE_NAME = '{table}'
        """)
        return rows[0] if rows else None

    async def async_query(self, query: str) -> Dict[str, Any]:
        return await asyncio.to_thread(self.execute, query)

    def close(self):
        if self._pool:
            import asyncio
            try:
                asyncio.run(self.pool.close_all())
            except RuntimeError:
                pass
        if self._snowpark_session:
            self._snowpark_session.close()
        logger.info("Snowflake connections closed")
