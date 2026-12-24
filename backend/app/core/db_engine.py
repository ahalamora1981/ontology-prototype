"""Read-only DuckDB query executor with SQL safety guards and JSON-safe formatting."""

from __future__ import annotations

import datetime
import decimal
import re
import time
from pathlib import Path
from typing import Any

import duckdb

FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|COPY|EXPORT|IMPORT|PRAGMA|CALL)\b",
    re.IGNORECASE,
)


def _json_safe(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, (datetime.date, datetime.datetime)):
        return val.isoformat()
    if isinstance(val, decimal.Decimal):
        return float(val)
    if isinstance(val, float):
        if val != val:  # NaN
            return None
        return round(val, 4)
    return val


def sanitize_sql(sql: str) -> str:
    cleaned = sql.strip()
    fence = re.search(r"```(?:sql)?\s*(.*?)```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()
    # Keep first statement only if trailing semicolon
    cleaned = cleaned.rstrip().rstrip(";").strip()
    if not cleaned:
        raise ValueError("Generated SQL is empty")
    if not re.match(r"^(SELECT|WITH)\b", cleaned, flags=re.IGNORECASE):
        raise ValueError("Only SELECT / WITH read-only queries are permitted")
    if FORBIDDEN_SQL_PATTERN.search(cleaned):
        raise ValueError("Forbidden SQL keyword detected in read-only execution mode")
    return cleaned


def execute_readonly_sql(
    db_path: Path,
    sql: str,
    max_rows: int = 200,
) -> tuple[list[str], list[dict[str, Any]], int, int]:
    """Execute read-only SQL against DuckDB and return (columns, rows, total_count, latency_ms)."""
    safe_sql = sanitize_sql(sql)
    t0 = time.perf_counter()
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        rel = con.execute(safe_sql)
        columns = [desc[0] for desc in rel.description] if rel.description else []
        raw_rows = rel.fetchall()
    finally:
        con.close()
    latency_ms = int((time.perf_counter() - t0) * 1000)
    total_count = len(raw_rows)
    rows = [
        {col: _json_safe(val) for col, val in zip(columns, row)}
        for row in raw_rows[:max_rows]
    ]
    return columns, rows, total_count, latency_ms


def introspect_bare_ddl(db_path: Path) -> str:
    """Return raw schema DDL (table & column names/types ONLY — no business semantics) for Mode A."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        tables = [r[0] for r in con.execute("SHOW TABLES").fetchall()]
        parts: list[str] = []
        for tbl in tables:
            cols = con.execute(f"DESCRIBE {tbl}").fetchall()
            col_defs = ", ".join(f"{c[0]} {c[1]}" for c in cols)
            parts.append(f"CREATE TABLE {tbl} ({col_defs});")
        return "\n".join(parts)
    finally:
        con.close()


def get_table_row_counts(db_path: Path) -> dict[str, int]:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        tables = [r[0] for r in con.execute("SHOW TABLES").fetchall()]
        return {tbl: int(con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]) for tbl in tables}
    finally:
        con.close()


def get_table_sample_rows(db_path: Path, table_name: str, limit: int = 3) -> list[dict[str, Any]]:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        rel = con.execute(f"SELECT * FROM {table_name} LIMIT {int(limit)}")
        cols = [d[0] for d in rel.description]
        return [{c: _json_safe(v) for c, v in zip(cols, r)} for r in rel.fetchall()]
    finally:
        con.close()
