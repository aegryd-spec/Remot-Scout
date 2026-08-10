"""
Database connection factory.

Vercel Functions have no persistent disk, so the SQLite-file approach that
works for the self-hosted deployment (backend/remote_scout/store.py talking
straight to sqlite3) can't hold state between invocations there. This module
picks the right backend at connect time:

  - TURSO_DATABASE_URL set  -> remote libsql (Turso), for serverless deploys
  - otherwise               -> local sqlite3 file, for the self-hosted /
                                local-dev deployment

Either way, `connect()` returns an object exposing the same surface
store.py already uses: execute()/executescript()/commit()/close(), with
row objects that support both `row["col"]` and `dict(row)`. libsql's raw
cursor returns plain tuples (no column-name access), so _TursoCursor zips
`cursor.description` onto each row to match sqlite3.Row's behavior — that's
the only real gap between the two drivers.
"""
from __future__ import annotations

import os


def connect(path: str = "remote_scout.db"):
    turso_url = os.environ.get("TURSO_DATABASE_URL")
    if turso_url:
        import libsql
        conn = libsql.connect(database=turso_url, auth_token=os.environ["TURSO_AUTH_TOKEN"])
        return _TursoConnection(conn)

    import sqlite3
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


class _TursoCursor:
    def __init__(self, cursor):
        self._cursor = cursor

    def _columns(self):
        return [d[0] for d in (self._cursor.description or [])]

    def fetchone(self):
        row = self._cursor.fetchone()
        if row is None:
            return None
        return dict(zip(self._columns(), row))

    def fetchall(self):
        cols = self._columns()
        return [dict(zip(cols, row)) for row in self._cursor.fetchall()]

    def __iter__(self):
        # store.py sometimes iterates a cursor directly (`for r in
        # conn.execute(...)`) instead of calling fetchall() — sqlite3
        # cursors support this natively, so this wrapper needs to too.
        return iter(self.fetchall())


class _TursoConnection:
    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, params=()):
        return _TursoCursor(self._conn.execute(sql, params))

    def executescript(self, sql):
        return self._conn.executescript(sql)

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()
