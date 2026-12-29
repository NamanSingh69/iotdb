import time
from iotdb.table_session import TableSession, TableSessionConfig
for _ in range(60):
    try: S = TableSession(TableSessionConfig(node_urls=["127.0.0.1:6667"], username="root", password="root")); break
    except Exception: time.sleep(3)
for q in ["CREATE DATABASE f", "USE f", "CREATE TABLE t(time TIMESTAMP TIME, g STRING TAG, i INT32 FIELD, d DOUBLE FIELD, b BOOLEAN FIELD, s STRING FIELD)",
          "INSERT INTO t(time, g, i, d, b, s) VALUES (1, 'x', NULL, NULL, NULL, 'a'), (2, 'x', 2, 2.5, true, 'b'), (3, 'x', 3, NULL, NULL, NULL), (4, 'y', NULL, NULL, NULL, 'c'), (5, 'y', 5, 5.5, true, 'd')"]: S.execute_non_query_statement(q)
base = "(SELECT *, row_number() OVER (PARTITION BY g ORDER BY i NULLS FIRST, time) AS rn FROM t)"
for q in [f"SELECT time, i, d, b, rn FROM {base} WHERE rn <= 1", f"SELECT time, i, rn FROM {base} WHERE rn + 0 <= 1", f"SELECT count(i), avg(d) FROM {base} WHERE rn <= 1",
          f"SELECT time FROM {base} WHERE rn <= 1 AND i IS NULL", f"SELECT time, s, i FROM {base} WHERE rn <= 3 ORDER BY time", f"SELECT time, s FROM {base} WHERE rn <= 3", f"SELECT count(s) FROM {base} WHERE rn <= 3",
          "SELECT count(DISTINCT 1) FROM t", "SELECT g, count(DISTINCT 1) FROM t GROUP BY g"]:
    try:
        d = S.execute_query_statement(q); out = []
        while d.has_next(): out.append(str(d.next()).strip())
        print("SQL", q, "\n    ->", out)
    except Exception as e: print("SQL", q, "\n    -> ERROR", str(e)[:200])
