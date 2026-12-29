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
def both(tag):
    print("SQL ==========", tag)
    a = "SELECT * FROM (SELECT time, g, i, row_number() OVER (PARTITION BY g ORDER BY i DESC NULLS FIRST, time, g) AS rn FROM t) z WHERE rn = 1"
    b = "SELECT * FROM (SELECT time, g, i, row_number() OVER (PARTITION BY g ORDER BY i DESC NULLS FIRST, time) AS rn FROM t) z WHERE rn <= 2"
    c = "SELECT * FROM (SELECT time, g, i, row_number() OVER (PARTITION BY b ORDER BY i DESC NULLS FIRST, time, g) AS rn FROM t) z WHERE rn <= 2"
    e = "SELECT g, count(DISTINCT 1) FROM t GROUP BY g"
    f = "SELECT g, count(DISTINCT 1), sum(i) FROM t GROUP BY g"
    h = "SELECT s, count(DISTINCT 1) FROM t GROUP BY s"
    for q in (a, b, c, e, f, h): run(q)
    if tag != "flushed": return
    for q in (a, b, c, f, h): run("EXPLAIN " + q, True)
both("memory")
S.execute_non_query_statement("FLUSH"); both("flushed")
S.execute_non_query_statement("INSERT INTO t(time, g, i, s) VALUES (6, 'x', NULL, 'a'), (7, 'z', NULL, 'a'), (8, 'y', NULL, 'b')"); both("flushed and memory")
S.execute_non_query_statement("FLUSH")
for n in range(9, 40): S.execute_non_query_statement(f"INSERT INTO t(time, g, i, s) VALUES ({n}, '{'xyz'[n % 3]}', {'NULL' if n % 4 == 0 else n % 5}, 'a')")
both("one by one"); S.execute_non_query_statement("FLUSH"); both("three files")
