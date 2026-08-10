"""Column types that degrade gracefully on non-PostgreSQL backends.

Production runs on PostgreSQL (JSONB / text[]); the test suite runs on SQLite,
where those types do not exist and plain JSON is used instead.
"""
from sqlalchemy import JSON, String
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

JSONColumn = JSONB().with_variant(JSON(), "sqlite")
StringArrayColumn = ARRAY(String).with_variant(JSON(), "sqlite")
