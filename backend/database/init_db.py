"""Initialize and verify the configured database schema."""
from sqlalchemy import inspect

from backend.database.database import check_db_connection, engine, init_db


def main() -> None:
    init_db()
    status = check_db_connection()
    if status["status"] != "ok":
        raise SystemExit(f"Database check failed ({status['dialect']}): {status.get('detail', 'unknown error')}")
    tables = sorted(inspect(engine).get_table_names())
    print(f"Database ready ({status['dialect']}). Tables ({len(tables)}): {', '.join(tables)}")


if __name__ == "__main__":
    main()
