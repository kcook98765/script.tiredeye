"""A local SQLite write lock, released even if Kodi terminates the script."""
from contextlib import contextmanager
import sqlite3

# Python < 3.11 omits the SQLite result-code constants and exception attribute.
_SQLITE_BUSY = getattr(sqlite3, "SQLITE_BUSY", 5)

@contextmanager
def renderer_lease(path):
    conn=sqlite3.connect(path,timeout=0)
    try:
        try:
            conn.execute('BEGIN IMMEDIATE')
        except sqlite3.OperationalError as exc:
            code=getattr(exc,'sqlite_errorcode',None)
            if code!=_SQLITE_BUSY and not (code is None and str(exc)=='database is locked'):
                raise
            yield False
        else:
            yield True
    finally:
        conn.close()
