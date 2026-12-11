from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor

from .config import DB_HOST, DB_PASSWORD, DB_PORT, DB_USER


def abrir():
    return pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        charset="utf8mb4", cursorclass=DictCursor, autocommit=False,
        connect_timeout=5, read_timeout=15, write_timeout=15,
    )


@contextmanager
def banco():
    
    conn = abrir()
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
