import psycopg
import pytest

from bankcycle import cli


@pytest.fixture
def pg_conn():
    """A real connection whose changes are rolled back after the test."""
    try:
        conn = psycopg.connect(connect_timeout=3)
    except psycopg.OperationalError:
        pytest.skip("PostgreSQL not reachable")
    try:
        conn.execute(cli.INIT_SQL.read_text(encoding="utf-8"))
        yield conn
    finally:
        conn.rollback()
        conn.close()
