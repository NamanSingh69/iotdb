"""Random SQL: the IoTDB table model against DuckDB."""
import collections, math, random, sys, time
import duckdb
from iotdb.table_session import TableSession, TableSessionConfig

SEED, COUNT = int(sys.argv[1]), int(sys.argv[2])
R = random.Random(SEED)
for _ in range(60):
    try:
        S = TableSession(TableSessionConfig(node_urls=["127.0.0.1:6667"], username="root", password="root")); break
    except Exception as e:
        import traceback; err = traceback.format_exc(); time.sleep(3)
else: sys.exit(f"no server: {err}")
D = duckdb.connect()
TYPES = dict(i="INT32", l="INT64", d="DOUBLE", b="BOOLEAN", s="STRING")
S.execute_non_query_statement("CREATE DATABASE f"); S.execute_non_query_statement("USE f")

def lit(c):
    if R.random() < .2: return "NULL"
    return {"i": lambda: str(R.randint(-4, 4)), "l": lambda: str(R.choice([0, 1, 2, -3, 7, 3000000000, -3000000000])),
            "d": lambda: str(R.choice([0.5, 1.5, -2.25, 3.0, 0.0, 10.125])), "b": lambda: R.choice(["true", "false"]),
            "s": lambda: "'" + R.choice(["", "a", "ab", "b", "B", "ba", "a_b", "%", "abc", "é"]) + "'"}[c]()

for t in ("t1", "t2"):
    S.execute_non_query_statement(f"CREATE TABLE {t}(time TIMESTAMP TIME, g STRING TAG, " + ", ".join(f"{c} {y} FIELD" for c, y in TYPES.items()) + ")")
    D.execute(f"CREATE TABLE {t}(time BIGINT, g VARCHAR, i INTEGER, l BIGINT, d DOUBLE, b BOOLEAN, s VARCHAR)")
    rows = {}
    for batch in range(4):
        vals = []
        for _ in range(14):
            k = (R.randint(1, 25), R.choice(["x", "y", "z"]))
            if k in rows: continue
            v = [lit(c) for c in TYPES]
            rows[k] = v; vals.append(f"({k[0]}, '{k[1]}', " + ", ".join(v) + ")")
        for v in vals:
            S.execute_non_query_statement(f"INSERT INTO {t}(time, g, i, l, d, b, s) VALUES {v}")
            D.execute(f"INSERT INTO {t} VALUES {v}")
        if batch < 3 and vals: S.execute_non_query_statement("FLUSH")
    if R.random() < .5:
        lo = R.randint(1, 20)
        w = f"time >= {lo} AND time <= {lo + 3}" + (" AND g = 'x'" if R.random() < .5 else "")
        S.execute_non_query_statement(f"DELETE FROM {t} WHERE {w}"); D.execute(f"DELETE FROM {t} WHERE {w}")

def num0(a): return f"CAST({a}{R.choice('ild')} AS DOUBLE)"
def num(a, n=2):
    x = R.random()
    if n == 0 or x < .5: return R.choice([a + "i", a + "l", a + "d", a + "i"])
    if x < .6: return lit(R.choice("id")).replace("NULL", "1")
    if x < .8: return f"({num(a, n-1)} {R.choice('+-*')} {num(a, n-1)})"
    if x < .85: return f"abs({num(a, n-1)})"
    if x < .92: return f"coalesce({num0(a)}, {num0(a)})"
    return f"round({num0(a)})"

def txt(a, n=2):
    x = R.random()
    if n == 0 or x < .55: return R.choice([a + "s", a + "g"])
    if x < .65: return lit("s").replace("NULL", "'a'")
    return R.choice([f"concat({txt(a, n-1)}, 'z')", f"upper({txt(a, n-1)})", f"lower({txt(a, n-1)})", f"replace({txt(a, n-1)}, 'a', 'bb')",
                     f"substring({txt(a, n-1)}, {R.randint(1, 2)}, {R.randint(1, 2)})" if False else f"trim({txt(a, n-1)})", f"coalesce({txt(a, n-1)}, 'q')"])

def cond(a, n=2):
    x = R.random(); op = R.choice(["=", "<>", "<", "<=", ">", ">="])
    if n > 0 and x < .3: return f"({cond(a, n-1)} {R.choice(['AND', 'OR'])} {cond(a, n-1)})"
    if n > 0 and x < .38: return f"(NOT {cond(a, n-1)})"
    if x < .55: return f"({num(a, 1)} {op} {num(a, 1)})"
    if x < .62: return f"({num(a, 0)} {R.choice(['', 'NOT '])}BETWEEN {R.randint(-4, 1)} AND {R.randint(0, 4)})"
    if x < .72: return f"({a}{R.choice('ildbs')} IS {R.choice(['', 'NOT '])}NULL)"
    if x < .80: return f"({a}{R.choice('il')} {R.choice(['', 'NOT '])}IN ({R.randint(-4, 4)}, {R.randint(-4, 4)}, {R.randint(-4, 4)}))"
    if x < .86: return f"({a}s {op} {lit('s').replace('NULL', chr(39) + 'ab' + chr(39))})"
    if x < .91: return f"({a}s {R.choice(['', 'NOT '])}LIKE '{R.choice(['a%', '%b', '%a%', '_', 'a_', 'a_b', ''])}')"
    if x < .95: return f"({a}b = {R.choice(['true', 'false'])})"
    return f"({a}time {op} {R.randint(1, 25)})"

def nulls(e): return f"{e} {R.choice(['ASC', 'DESC'])} NULLS {R.choice(['FIRST', 'LAST'])}"
def where(a): return f" WHERE {cond(a)}" if R.random() < .7 else ""
def agg(a):
    e = num(a, 1); x = R.random()
    if x < .12: return "count(*)"
    if x < .24: return f"count(DISTINCT {R.choice([e, a + 's', a + 'b'])})"
    if x < .36: return f"count({R.choice([e, a + 's'])})"
    if x < .5: return f"sum({e})"
    if x < .6: return f"avg({e})"
    if x < .8: return f"{R.choice(['min', 'max'])}({R.choice([e, a + 's', a + 'time'])})"
    if x < .88: return f"coalesce(count_if({cond(a, 1)}), 0)"
    if x < .94: return f"{R.choice(['var_pop', 'var_samp', 'stddev_pop'])}({a}i)"
    return f"{R.choice(['min_by', 'max_by'])}({a}g, {a}g)"

def win():
    o = R.choice(["time, g", "time DESC, g DESC", f"{nulls(R.choice('ilds'))}, time, g"])
    p = R.choice(["", "PARTITION BY g ", "PARTITION BY b ", "PARTITION BY i, b ", "PARTITION BY s "])
    x = R.random()
    if x < .2: return f"row_number() OVER ({p}ORDER BY {o})"
    if x < .35: return f"{R.choice(['rank', 'dense_rank', 'percent_rank', 'cume_dist'])}() OVER ({p}ORDER BY {nulls(R.choice('ilds'))})"
    if x < .42: return f"ntile({R.randint(1, 5)}) OVER ({p}ORDER BY {o})"
    if x < .6: return f"{R.choice(['lag', 'lead'])}({R.choice('ilds')}, {R.randint(0, 3)}) OVER ({p}ORDER BY {o})"
    bounds = ["UNBOUNDED PRECEDING", f"{R.randint(1, 3)} PRECEDING", "CURRENT ROW", f"{R.randint(1, 3)} FOLLOWING", "UNBOUNDED FOLLOWING"]
    a, b = sorted(R.sample(range(5), 2)) if R.random() < .8 else (2, 2)
    fn = R.choice(["sum(i)", "count(l)", "min(d)", "max(i)", "avg(i)", "first_value(i)", "last_value(l)", f"nth_value(l, {R.randint(1, 3)})", "count(*)", "min(s)"])
    if R.random() < .75: f = f"ROWS BETWEEN {bounds[a]} AND {bounds[b]}"; oo = o
    else:
        f = R.choice(["RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW", "RANGE BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING", ""]); oo = nulls(R.choice("il")); fn = R.choice(["sum(i)", "count(l)", "max(i)", "count(*)"])
    return f"{fn} OVER ({p}ORDER BY {oo} {f})"

def query():
    x = R.random(); t = R.choice(["t1", "t2"])
    if x < .15: return "filter", f"SELECT time, g, {num('')} AS a, {txt('')} AS e, {cond('')} AS c FROM {t}{where('')}"
    if x < .35:
        k = R.choice(["g", "b", "s", "i", "g, b", "i, s", "b, s, g"])
        h = f" HAVING count(*) {R.choice(['>', '<', '='])} {R.randint(1, 4)}" if R.random() < .4 else ""
        return "group", f"SELECT {k}, {agg('')} AS a, {agg('')} AS e FROM {t}{where('')} GROUP BY {k}{h}"
    if x < .42: return "agg", f"SELECT {agg('')} AS a, {agg('')} AS e, {agg('')} AS c FROM {t}{where('')}"
    if x < .60:
        j = R.choice(["JOIN", "LEFT JOIN", "RIGHT JOIN", "FULL JOIN"]); on = R.choice(["x.time = y.time", "x.i = y.i", "x.s = y.s", "x.g = y.g AND x.time = y.time", "x.i = y.i AND x.b = y.b", "x.l = y.l", "x.d = y.d"])
        w = f" WHERE {cond(R.choice(['x.', 'y.']))}" if R.random() < .5 else ""
        l = R.choice(["t1", f"(SELECT * FROM t1{where('')})"])
        if R.random() < .3: return "joinagg", f"SELECT x.g, {agg('y.')} AS a, count(*) AS n FROM {l} x {j} t2 y ON {on}{w} GROUP BY x.g"
        return "join", f"SELECT x.time AS a, x.g AS e, x.i AS i1, y.time AS c, y.g AS f, y.i AS i2, y.s AS s2 FROM {l} x {j} t2 y ON {on}{w}"
    if x < .78:
        q = f"SELECT time, g, {win()} AS a, {win()} AS e FROM {t}{where('')}"
        if R.random() < .3: return "wintop", f"SELECT * FROM (SELECT time, g, i, row_number() OVER (PARTITION BY {R.choice(['g', 'b', 's'])} ORDER BY {nulls(R.choice('ils'))}, time, g) AS rn FROM {t}{where('')}) z WHERE rn {R.choice(['<=', '=', '<'])} {R.randint(1, 3)}"
        return "window", q
    if x < .86:
        c = R.choice(["i", "s", "b, i", "g, s", "d"])
        return "setop", f"SELECT {c} FROM t1{where('')} {R.choice(['UNION', 'UNION ALL', 'INTERSECT', 'EXCEPT', 'INTERSECT ALL', 'EXCEPT ALL'])} SELECT {c} FROM t2{where('')}"
    if x < .94:
        return "ORDER", f"SELECT time, g, i, l, s FROM {t}{where('')} ORDER BY {nulls(R.choice('ildbs'))}, {nulls(R.choice('ildbs'))}, time, g" + (f" OFFSET {R.randint(0, 5)}" if R.random() < .5 else "") + f" LIMIT {R.randint(1, 12)}"
    return "exists", f"SELECT x.time, x.g FROM t1 x WHERE {R.choice(['', 'NOT '])}EXISTS (SELECT 1 FROM t2 y WHERE y.{'i'} = x.i{R.choice(['', ' AND y.b = true', ' AND y.time > 5'])})"

def norm(v):
    if v is None: return None
    if isinstance(v, bytes): return v.decode()
    if hasattr(v, "timestamp"): return float(round(v.timestamp() * 1000))
    if isinstance(v, bool): return v
    if isinstance(v, (int, float)) or type(v).__name__ in ("Decimal", "float64", "int64", "int32"):
        v = float(v)
        return "nan" if math.isnan(v) else float(f"{v:.9g}") + 0.0
    return str(v)

def iotdb(q):
    ds = S.execute_query_statement(q); out = []
    try:
        while ds.has_next(): out.append(tuple(norm(f.get_object_value(f.get_data_type()) if f.get_data_type() is not None else None) for f in ds.next().get_fields()))
    finally: ds.close_operation_handle()
    return out

def duck(q):
    # DuckDB writes OFFSET after LIMIT; both orders are accepted there
    return [tuple(norm(v) for v in r) for r in D.execute(q).fetchall()]

stat, errs, shown = collections.Counter(), collections.Counter(), collections.Counter()
key = lambda r: tuple((v is None, str(type(v)), v) for v in r)
for n in range(COUNT):
    kind, q = query()
    try: want = duck(q)
    except Exception as e: stat["duck-error"] += 1; errs["D " + str(e)[:110]] += 1; continue
    try: got = iotdb(q)
    except Exception as e:
        stat[kind + " error"] += 1; m = "I " + str(e)[:160]; errs[m] += 1
        if errs[m] == 1: print("ERR", q, "\n   ", str(e)[:400])
        continue
    if kind != "ORDER": got.sort(key=key); want.sort(key=key)
    if got == want: stat[kind + " ok"] += 1; continue
    stat[kind + " DIFF"] += 1; print("Q", q); shown[kind] += 1
    if shown[kind] <= 12:
        print(f"DIFF {kind}: {q}\n   iotdb {len(got)} duckdb {len(want)}; only iotdb {list((collections.Counter(got) - collections.Counter(want)))[:4]} only duckdb {list((collections.Counter(want) - collections.Counter(got)))[:4]}")
print(dict(stat)); [print(c, m) for m, c in errs.most_common(40)]
