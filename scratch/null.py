import time
from iotdb.table_session import TableSession, TableSessionConfig
for _ in range(60):
    try: S = TableSession(TableSessionConfig(node_urls=["127.0.0.1:6667"], username="root", password="root")); break
    except Exception: time.sleep(3)
for q in ["CREATE DATABASE f", "USE f", "CREATE TABLE t(time TIMESTAMP TIME, g STRING TAG, i INT32 FIELD, d DOUBLE FIELD, b BOOLEAN FIELD, s STRING FIELD)",
          "INSERT INTO t(time, g, i, d, b, s) VALUES (1, 'x', NULL, NULL, NULL, 'a'), (2, 'x', 2, 2.5, true, 'b'), (3, 'x', 3, NULL, NULL, NULL), (4, 'y', NULL, NULL, NULL, 'c'), (5, 'y', 5, 5.5, true, 'd')"]: S.execute_non_query_statement(q)

def run(q, full=False):
    try:
        d = S.execute_query_statement(q); out = []
        while d.has_next(): out.append(str(d.next()).strip().replace("1970-01-01T00:00:00.", "").replace("+00:00", "").replace("\t\t", " "))
        print("SQL", q); [print("    ->", o) for o in (out if full else [out])]
    except Exception as e: print("SQL", q, "\n    -> ERROR", str(e)[:200])

B = "(SELECT *, row_number() OVER (PARTITION BY g ORDER BY i NULLS FIRST, time) AS rn FROM t)"
for q in [f"SELECT time, g, i, d, b, s, rn FROM {B} WHERE rn <= 3", f"SELECT g, s, i, rn FROM {B} WHERE rn <= 3", f"SELECT g, d, i, rn FROM {B} WHERE rn <= 1", f"SELECT g, i, rn FROM {B} WHERE rn <= 2 AND i IS NULL",
          f"SELECT g, count(i), avg(i) FROM (SELECT g, i, rn FROM {B} WHERE rn <= 2) GROUP BY g", f"SELECT g, i FROM (SELECT g, i, rn FROM {B} WHERE rn <= 2) ORDER BY i NULLS LAST",
          "SELECT time, g, i, row_number() OVER (ORDER BY i NULLS FIRST, time) AS rn FROM t LIMIT 3", "SELECT time, g, i, row_number() OVER (PARTITION BY g ORDER BY i NULLS FIRST, time) AS rn FROM t LIMIT 3",
          "SELECT count(DISTINCT 1), count(*) FROM t", "SELECT count(DISTINCT 1), sum(i) FROM t", "SELECT s, count(DISTINCT 1), sum(i) FROM t GROUP BY s"]: run(q, True)
