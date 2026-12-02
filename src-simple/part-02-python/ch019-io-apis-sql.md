---
id: py-io-apis-sql
number: 19
part: II
tier: focused
status: reviewed
requires: [py-pandas, py-functions-classes]
provides: [serialisation, json-term, parquet-term, rest-api, idempotency,
           rate-limiting, exponential-backoff, parameterised-query,
           sql-injection, n-plus-one-query]
citations: [pep8]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Choose a file format on purpose. Say what each format loses.
2. Explain what JSON's type system cannot hold, and how information is lost when
   data passes through it.
3. Read from a REST API reliably. That means handling errors, rate limits, and
   pagination (results split across many pages).
4. Write retry logic with exponential backoff and jitter. Explain why jitter
   matters.
5. Explain idempotency, and why it decides what is safe to retry.
6. Query SQL from Python with parameterised queries. Explain why building
   queries by joining strings together is a security hole, not a style choice.
7. Recognise and fix the N+1 query problem.
8. Decide which work belongs in SQL and which belongs in pandas.

## 2. Why This Matters

Data does not start out in your program's memory. It comes from files someone
else wrote, from APIs that fail now and then, and from databases you did not
design. Getting it in correctly is unglamorous work. It is also where a large
share of real bugs start.

Three kinds of failure come up again and again in this book.

**Silent type loss.** Write a DataFrame to CSV and read it back. Your datetime
column is now plain text. Your integers may now be floats. Your categories are
now generic objects. Your `NaN` may have turned into the literal text `"nan"`.
Nothing raises an error. The pipeline runs, and the model trains on data that
is subtly different from the data you tested.

**Fragile network code.** An API call works in your notebook but fails in
production. Maybe the service rate-limited you (refused because you asked too
often). Maybe it returned a 503 (temporarily unavailable). Maybe it split its
answer into pages and you only read the first page. Retry logic is not
optional. And careless retry logic makes outages worse, not better.

**SQL injection.** Building a query by gluing strings together is not a matter
of taste. It is the most damaging and most easily avoided security hole in
application code. The fix — parameterised queries — is also faster.

## 3. Prerequisites

You need {{ch:py-pandas}} for DataFrames. You need {{ch:py-functions-classes}}
for decorators and context managers. Retry is written as a decorator, and a
database connection is a context manager (the thing you use with `with`).

## 4. Intuitive Explanation

### 4.1 File formats lose different things

{{term:serialisation}} turns objects in memory into bytes you can store or send.
Every format makes a trade-off. That trade-off decides what survives the round
trip from memory to file and back.

{#tbl:file-formats caption="File formats for tabular data. The 'preserves types' column is the one that causes silent bugs when ignored."}

| Format | Human-readable | Preserves types | Compression | Column subset | Typical use |
|---|---|---|---|---|---|
| CSV | yes | **no** | none | no | interchange, small data |
| JSON | yes | partially | none | no | APIs, nested config |
| {{term:parquet-term}} | no | **yes** | good | **yes** | analytics, storage |
| Pickle | no | yes (Python only) | none | no | short-lived caches only |
| SQLite | no | yes | some | yes | a single-file database |

CSV's only real advantage is that almost everything can read it. It has no type
system at all. Everything is text, and the program reading it guesses the
types. Different tools guess differently. Even different versions of the same
tool guess differently.

Parquet is the right default for anything you will read again. It stores the
types. It compresses well. And it is *columnar* — it stores data column by
column. So you can read three columns of a two-hundred-column file without
touching the rest.

> WARNING: Never unpickle data you did not create. Unpickling runs arbitrary
> code — by design. So loading an untrusted pickle is the same as running an
> untrusted program. This matters because saved model checkpoints are often
> pickles. Downloading one from a source you do not trust is a real risk of
> someone running their code on your machine ({{ch:sec-poisoning}}).

### 4.2 JSON's small type system

{{term:json-term}} has six types: object, array, string, number, boolean and
null. That is all.

- There are no dates. They become strings, and the format of those strings is
  only a convention.
- There is no difference between integer and float. So `1` and `1.0` may or may
  not come back as different things.
- There is no binary data. Bytes must be base64-encoded (turned into plain text
  characters).
- There are no sets, no tuples, and no `NaN`.

Each of these becomes a silent conversion somewhere. The habit to build is
this: know what your data contains, and convert it on purpose at the boundary.
Do not wait to discover the conversion later.

### 4.3 Networks fail, and retry logic must assume it

A function call on your own machine either runs or raises an error. A network
call has a third possibility. It might have succeeded, and you never heard back.

That difference drives everything. If a request timed out, you do not know
whether the server processed it. Retrying a read does no harm. Retrying a
payment may charge the customer twice. **{{term:idempotency}}** is the property
that doing an operation twice has the same effect as doing it once. It is what
makes retrying safe. Whether an operation is idempotent depends on the API, not
on your client code.

In plain words: pressing a lift's call button twice is idempotent. Ordering a
pizza twice is not.

When you do retry, the wait matters. Retrying at once hammers a service that is
already struggling. {{term:exponential-backoff}} doubles the wait each time —
1s, 2s, 4s, 8s — which gives the service room to recover.

The subtler point is **jitter**, meaning added randomness. Suppose a thousand
clients all fail at the same moment and all back off on exactly the same
schedule. They then retry together, and the service is hit by a synchronised
wave every time. Adding randomness spreads them out. That is the difference
between a service that recovers and one that keeps falling over.

### 4.4 SQL and pandas overlap, and the boundary matters

Both SQL and pandas can filter, join and aggregate. Here is a useful way to
divide the work.

**Do it in SQL** when it shrinks the amount of data. If you filter, aggregate
and join on the database server, less data crosses the network and less sits in
your memory. Databases are also very good at this. They have indexes (lookup
structures) and query planners (which pick the fastest way to answer).

**Do it in pandas** when it needs Python. That means complex feature
engineering, transformations specific to your model, and anything that calls a
library the database does not have.

The rule of thumb: **push the reduction down, pull the complexity up.** Let the
database do the shrinking. Bring only the result into Python for the clever
part.

## 5. Formal Explanation

### 5.1 Reading and writing safely

```python {tier=C name=safe-csv}
df = pd.read_csv(
    path,
    dtype={"user_id": "int64", "category": "category"},   # do not guess
    parse_dates=["created_at"],                            # explicit
    na_values=["", "NA", "N/A", "null", "-"],              # what means missing
    keep_default_na=True,
)
```

Stating `dtype` explicitly is the most valuable habit here. Without it, pandas
guesses types from a sample of the file. So the same code can produce
different dtypes on different data. And an ID column that happens to contain
one missing value silently turns into a float ({{ch:py-pandas}}).

### 5.2 HTTP status codes and what they mean for retry

Every HTTP response carries a *status code*, a number saying how it went.

{#tbl:http-status caption="HTTP status codes grouped by the response they demand. Retrying a 4xx (except 429) is pointless — the request itself is wrong."}

| Code | Meaning | Retry? |
|---|---|---|
| 200, 201, 204 | success | — |
| 400 | bad request | **no** — fix the request |
| 401, 403 | unauthenticated, forbidden | **no** — fix credentials |
| 404 | not found | **no** |
| 409 | conflict | maybe, after resolving |
| 429 | rate limited | **yes**, after `Retry-After` |
| 500 | server error | yes, with backoff |
| 502, 503, 504 | gateway, unavailable, timeout | yes, with backoff |

The dividing line is simple. Is the fault in your request, or in the server?
Codes in the 400s mean your request is wrong. Retrying a 400 will fail the same
way a thousand times. Codes in the 500s mean the server had trouble, and a later
try may work.

> PRODUCTION TIP: Always obey a `Retry-After` header when the server sends one.
> It is the server telling you exactly when to come back. If you ignore it, the
> server may block you completely instead of just slowing you down.

### 5.3 Backoff with jitter

The wait before attempt $k$ is:

$$
d_k = \min\!\left(d_{\max},\; d_0 \cdot b^{\,k-1}\right) \cdot U(0, 1)
$$ (eq:backoff-jitter)

Here $d_0$ is the base delay and $b$ is the multiplier (usually 2). $d_{\max}$
is a cap, the longest you will ever wait. $U(0,1)$ is a random number drawn
evenly between 0 and 1. This version is called *full jitter*. It is the
variant that spreads clients out most evenly.

In plain words: work out the doubling wait, cap it, then pick a random point
between zero and that wait.

The cap matters. Without it, the eighth retry waits over two minutes and the
twelfth waits over an hour.

### 5.4 Pagination

APIs return large collections in pages. There are two schemes.

**Offset-based** — `?offset=100&limit=50`, meaning "skip the first 100, give me
the next 50". It is simple, but unstable. If rows are added while you are
paging through, you will see some records twice or skip others.

**Cursor-based** — `?after=abc123`. The server gives you a *cursor*, an opaque
bookmark marking where you stopped. It stays correct even while others are
changing the data. That is why most serious APIs use it.

A generator is the natural way to read either kind ({{ch:py-fundamentals}}).
It hands out records one by one and fetches new pages only when needed. So the
caller never sees the pagination, and memory use stays constant.

### 5.5 Parameterised queries

```python {tier=C name=sql-parameterised}
cur.execute("SELECT * FROM users WHERE name = ?", (name,))    # correct
cur.execute(f"SELECT * FROM users WHERE name = '{name}'")     # VULNERABLE
```

The first version sends the query and the value separately. The database reads
the query once, then plugs the value in as *data*. The value can never be
treated as SQL.

The second version builds a string. Suppose `name` is
`'; DROP TABLE users; --`. Then the database receives two statements, and runs
both. The second one deletes your users table.

> WARNING: This is {{term:sql-injection}}. It is still one of the most exploited
> kinds of security hole in production software, even though the fix is a
> one-character change. There is never a case where you need string
> concatenation for *values*. Identifiers — table and column names — cannot be
> parameterised. So if those must change at run time, check them against an
> allowlist (a fixed list of permitted names). Never paste user input into them.

Parameterisation is also faster. The database can cache the plan it made for
the query and reuse it for calls with different values.

### 5.6 The N+1 problem

```python {tier=C name=n-plus-one}
users = query("SELECT id FROM users LIMIT 100")     # 1 query
for u in users:
    orders = query("SELECT * FROM orders WHERE user_id = ?", (u.id,))  # 100 more
```

That is 101 round trips where one would do. Each trip has network latency (the
delay to reach the server and back). So a 1 ms query becomes 101 ms, mostly
spent waiting. At scale, this outweighs everything else.

There are two fixes. Use a `JOIN`. Or run one query with
`WHERE user_id IN (...)` and group the results in Python. Both turn $N+1$
round trips into one.

This pattern is easy to write and hard to spot, because the code looks like an
ordinary loop. It is the most common performance bug in applications backed by
a database.

## 6. Mathematical Foundation

### 6.1 Why jitter is not a detail

Picture $N$ clients that all fail at $t = 0$. They all retry on a fixed,
non-random schedule $d_0 b^{k-1}$. Every client retries at exactly the same
moments. So the server sees all $N$ requests at each retry time, and nothing in
between.

With full jitter {{eq:backoff-jitter}}, attempt $k$ lands at a random time
spread evenly over $[0, d_0 b^{k-1}]$. The expected load at any instant falls
from $N$ all at once to

$$
\lambda_k = \frac{N}{d_0 b^{k-1}}
$$ (eq:jittered-load)

spread across the interval. It halves with every later attempt, because the
window doubles.

Here is the concrete difference. Take 1,000 clients backing off on a fixed
schedule. They send 1,000 simultaneous requests at $t = 1$s, again at $t = 3$s,
and again at $t = 7$s. A service that collapsed under that load collapses again
each time. This is called the *thundering herd*. With jitter, the same 1,000
requests spread over a growing window, and the server works through them.

In plain words: it is the difference between a whole crowd pushing through one
door at the same second, and the same crowd arriving over a few minutes.

> IMPORTANT: Retrying without jitter is a well-known way to turn a short outage
> into a long one, because the retry traffic itself stops the service from
> recovering. The same idea comes back at a larger scale in
> {{ch:sd-fault-tolerance}}, where *circuit breakers* exist for the same reason.

### 6.2 Costing the N+1 problem

Take $n$ records. Let $\ell$ be the latency of one query, and $c$ the cost of
processing one row:

$$
T_{N+1} = (n + 1)\ell + nc
\qquad\text{versus}\qquad
T_{\text{join}} = \ell + nc
$$ (eq:n-plus-one-cost)

The difference is $n\ell$. And $\ell$ is mostly network round-trip time. It is
typically 0.5-5 ms to a database on the same network, and 10-100 ms across a
region.

For $n = 1000$ at $\ell = 2$ ms, that is 2 seconds of pure waiting. The joined
version waits 2 ms. The processing term $nc$ is the same in both. So the whole
difference is waiting time you did not need to pay for — a thousand times more
of it.

### 6.3 Why columnar formats win for analytics

A row-oriented format stores record 1 in full, then record 2, and so on. A
columnar format stores all of column A, then all of column B.

Suppose you read $k$ columns out of $m$ from a file of $n$ rows:

$$
\text{bytes}_{\text{row}} \approx n \cdot m \cdot \bar{w}
\qquad
\text{bytes}_{\text{column}} \approx n \cdot k \cdot \bar{w}
$$ (eq:columnar-io)

(Here the bar-w term is the average width of one value in bytes.)

The row format must read everything, because the columns you want are mixed in
with the ones you do not. The columnar format reads only what you asked for.
That is a factor of $m/k$ less I/O (input/output, reading from disk).

Compression makes this even better. A column holds values of one type with
similar patterns. That compresses far better than a row that mixes an integer,
a timestamp and a string. Compression ratios of 5-10× are normal for Parquet —
the file is a fifth to a tenth of its raw size. CSV cannot get that.

## 7. Implementation

```python {tier=A name=formats-and-sql}
"""File formats, JSON's type losses, and SQL from Python.

Standard library plus pandas only, so every listing runs offline.
"""
import json
import sqlite3
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

work = Path(tempfile.mkdtemp(prefix="io-"))

# --- what a CSV round trip loses --------------------------------------------
print("=" * 66)
print("CSV has no type system")
print("=" * 66)
df = pd.DataFrame({
    "id": pd.Series([1, 2, 3], dtype="int64"),
    "when": pd.to_datetime(["2026-01-01", "2026-02-01", "2026-03-01"]),
    "cat": pd.Series(["a", "b", "a"], dtype="category"),
    "val": [1.5, np.nan, 3.5],
    "flag": [True, False, True],
})
print(f"original dtypes:\n{df.dtypes.to_dict()}")

csv_path = work / "data.csv"
df.to_csv(csv_path, index=False)
naive = pd.read_csv(csv_path)
print(f"\nafter a naive CSV round trip:\n{naive.dtypes.to_dict()}")
print(f"  'when' is now {naive['when'].dtype} — a string")
print(f"  'cat'  is now {naive['cat'].dtype} — lost the category dtype")

careful = pd.read_csv(csv_path, dtype={"id": "int64", "cat": "category"},
                      parse_dates=["when"])
print(f"\nwith explicit dtypes:\n{careful.dtypes.to_dict()}")
print(f"  round trip faithful: "
      f"{careful.dtypes.astype(str).equals(df.dtypes.astype(str))}")

# --- Parquet preserves everything, for free ----------------------------------
try:
    pq_path = work / "data.parquet"
    df.to_parquet(pq_path)
    back = pd.read_parquet(pq_path)
    print(f"\nParquet round trip, no arguments needed: "
          f"{back.dtypes.astype(str).equals(df.dtypes.astype(str))}")
    print(f"  sizes: csv {csv_path.stat().st_size} B, "
          f"parquet {pq_path.stat().st_size} B")
except ImportError:
    print("\n(pyarrow not installed; Parquet demonstration skipped)")

# --- JSON's type system is small ---------------------------------------------
print("\n" + "=" * 66)
print("what JSON cannot represent")
print("=" * 66)
original = {
    "when": pd.Timestamp("2026-01-01"),
    "count": 3,
    "ratio": 3.0,
    "tags": {"a", "b"},
    "pair": (1, 2),
    "missing": float("nan"),
}
for key, value in original.items():
    try:
        encoded = json.dumps({key: value})
        decoded = json.loads(encoded)[key]
        note = ""
        if type(decoded) is not type(value):
            note = f"  <- {type(value).__name__} became {type(decoded).__name__}"
        print(f"  {key:<9} {str(value):<22} -> {str(decoded):<22}{note}")
    except TypeError as exc:
        print(f"  {key:<9} {str(value):<22} -> TypeError: {str(exc)[:34]}")

print("\nNaN is the dangerous one: json.dumps emits bare NaN, which is NOT")
print("valid JSON, and strict parsers in other languages reject it.")
print(f"  json.dumps(nan) = {json.dumps(float('nan'))!r}")
print(f"  round trips in Python: {json.loads(json.dumps(float('nan')))}")
print("  Use allow_nan=False to catch it at the boundary:")
try:
    json.dumps({"x": float("nan")}, allow_nan=False)
except ValueError as exc:
    print(f"    ValueError: {exc}")

# --- SQL: parameterised queries and injection --------------------------------
print("\n" + "=" * 66)
print("SQL injection, demonstrated")
print("=" * 66)
conn = sqlite3.connect(":memory:")
conn.executescript("""
    CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, tier TEXT);
    CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, amount REAL);
    INSERT INTO users (name, tier) VALUES
        ('alice','pro'), ('bob','free'), ('carol','pro'), ('dan','free');
    INSERT INTO orders (user_id, amount) VALUES
        (1, 10.0), (1, 25.0), (2, 5.0), (3, 40.0), (3, 15.0), (4, 8.0);
""")
conn.commit()

safe_name = "alice"
rows = conn.execute("SELECT * FROM users WHERE name = ?", (safe_name,)).fetchall()
print(f"parameterised, normal input : {rows}")

attack = "alice' OR '1'='1"
rows = conn.execute("SELECT * FROM users WHERE name = ?", (attack,)).fetchall()
print(f"parameterised, attack input : {rows}  <- treated as a literal name")

vulnerable = f"SELECT * FROM users WHERE name = '{attack}'"
rows = conn.execute(vulnerable).fetchall()
print(f"concatenated, attack input  : {len(rows)} rows returned")
print(f"  the query became: {vulnerable}")
print("  '1'='1' is always true, so every row leaked.")

# It gets worse: executescript would allow statement chaining.
print("\nWith a driver that permits multiple statements, the same hole allows")
print("';DROP TABLE users;--' — data destruction, not just disclosure.")

# --- eq. 19.3: the N+1 problem -----------------------------------------------
print("\n" + "=" * 66)
print("N+1 queries")
print("=" * 66)
import time

LATENCY = 0.001          # simulate 1 ms per round trip


def query(sql, params=()):
    time.sleep(LATENCY)
    return conn.execute(sql, params).fetchall()


t0 = time.perf_counter()
users = query("SELECT id, name FROM users")
totals_n1 = {}
for uid, name in users:
    rows = query("SELECT amount FROM orders WHERE user_id = ?", (uid,))
    totals_n1[name] = sum(r[0] for r in rows)
t_n1 = time.perf_counter() - t0

t0 = time.perf_counter()
rows = query("""
    SELECT u.name, COALESCE(SUM(o.amount), 0)
    FROM users u LEFT JOIN orders o ON o.user_id = u.id
    GROUP BY u.id, u.name
""")
totals_join = dict(rows)
t_join = time.perf_counter() - t0

assert totals_n1 == totals_join
print(f"N+1 approach : {len(users)+1} queries, {t_n1*1000:.1f} ms")
print(f"single join  : 1 query,   {t_join*1000:.1f} ms")
print(f"same answer  : {totals_join}")
print(f"\neq. 19.3 with n={len(users)}, latency={LATENCY*1000:.0f}ms predicts a")
print(f"{len(users)*LATENCY*1000:.0f} ms difference; measured "
      f"{(t_n1-t_join)*1000:.0f} ms.")
print(f"At n=10,000 and 2ms latency that is "
      f"{10_000*0.002:.0f} seconds of pure waiting.")

# --- push the reduction down, pull the complexity up ------------------------
print("\n" + "=" * 66)
print("what belongs in SQL vs pandas")
print("=" * 66)
wide = pd.read_sql_query("SELECT * FROM orders", conn)
reduced = pd.read_sql_query("""
    SELECT u.tier, COUNT(*) AS n, SUM(o.amount) AS total
    FROM orders o JOIN users u ON u.id = o.user_id
    GROUP BY u.tier
""", conn)
print(f"pulling raw rows      : {len(wide)} rows into memory")
print(f"aggregating in SQL    : {len(reduced)} rows into memory")
print(reduced.to_string(index=False))
print("\nAt real scale the first is millions of rows and the second is five.")

conn.close()
import shutil
shutil.rmtree(work, ignore_errors=True)
```

## 8. Practical Example

A robust API client is worth building once, and building correctly. This one
runs against a real HTTP server started inside the same process. So the retry,
backoff and pagination logic really runs, rather than just being described.

```python {tier=A name=robust-api-client}
"""A resilient HTTP client: retries, backoff with jitter, and pagination.

A local http.server in a background thread stands in for a real API, and is
deliberately made flaky and rate-limiting so the client's error handling
actually runs. Standard library only — no network access required.
"""
import json
import random
import threading
import time
import urllib.error
import urllib.request
from functools import wraps
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

# ----------------------------------------------------------------- the server

RECORDS = [{"id": i, "value": i * 3} for i in range(1, 48)]
STATE = {"calls": 0, "failures_served": 0}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass                                   # silence the default logging

    def do_GET(self):
        STATE["calls"] += 1
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        # Unknown paths 404. Without this the server would answer everything,
        # and the "404 is not retryable" check below would pass vacuously.
        if parsed.path != "/items":
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'{"error":"not found"}')
            return

        # Fail the first two calls with a 503, then rate-limit once, so the
        # client's backoff and Retry-After handling are both exercised.
        if STATE["calls"] <= 2:
            STATE["failures_served"] += 1
            self.send_response(503)
            self.end_headers()
            self.wfile.write(b'{"error":"unavailable"}')
            return
        if STATE["calls"] == 4:
            STATE["failures_served"] += 1
            self.send_response(429)
            self.send_header("Retry-After", "1")
            self.end_headers()
            self.wfile.write(b'{"error":"rate limited"}')
            return

        cursor = int(params.get("after", ["0"])[0])
        limit = int(params.get("limit", ["10"])[0])
        page = [r for r in RECORDS if r["id"] > cursor][:limit]
        next_cursor = page[-1]["id"] if len(page) == limit else None
        body = json.dumps({"data": page, "next": next_cursor}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)


server = HTTPServer(("127.0.0.1", 0), Handler)
port = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{port}"
print(f"test server listening on {BASE}\n")

# ----------------------------------------------------------------- the client

RETRYABLE = {429, 500, 502, 503, 504}


def with_retry(max_attempts=5, base=0.05, cap=1.0, multiplier=2.0):
    """Retry on retryable statuses, with full jitter (eq. 19.1).

    Full jitter — a uniform draw over [0, computed_delay] — spreads concurrent
    clients most evenly and is what prevents a thundering herd (section 6.1).
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except urllib.error.HTTPError as exc:
                    if exc.code not in RETRYABLE or attempt == max_attempts:
                        raise
                    retry_after = exc.headers.get("Retry-After")
                    if retry_after is not None:
                        delay = float(retry_after)
                        why = f"honouring Retry-After={retry_after}s"
                    else:
                        window = min(cap, base * multiplier ** (attempt - 1))
                        delay = random.uniform(0, window)
                        why = f"backoff window {window:.2f}s, jittered"
                    print(f"    attempt {attempt}: HTTP {exc.code}; "
                          f"{why}; sleeping {delay:.2f}s")
                    time.sleep(min(delay, 0.3))     # keep the demo quick
        return wrapper
    return decorator


@with_retry()
def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read())


def iter_records(base_url: str, page_size: int = 10):
    """Cursor pagination as a generator: constant memory, caller sees records.

    The caller never learns that pagination happened, which is exactly the
    encapsulation a client should provide (Chapter 13).
    """
    cursor, pages = 0, 0
    while True:
        payload = get_json(f"{base_url}/items?after={cursor}&limit={page_size}")
        pages += 1
        for record in payload["data"]:
            yield record
        if payload["next"] is None:
            break
        cursor = payload["next"]
    iter_records.pages = pages


print("fetching all records through a flaky, rate-limiting API:")
records = list(iter_records(BASE))
print(f"\nretrieved {len(records)} records over {iter_records.pages} pages")
print(f"server saw {STATE['calls']} requests, of which "
      f"{STATE['failures_served']} were deliberate failures")
print(f"first: {records[0]}, last: {records[-1]}")
assert len(records) == len(RECORDS)
assert [r["id"] for r in records] == [r["id"] for r in RECORDS]
print("all records retrieved, in order, despite the failures")

# --- a non-retryable error must fail fast, not retry ------------------------
print("\na 404 is not retryable — the client should fail immediately:")
t0 = time.perf_counter()
try:
    get_json(f"{BASE}/nonexistent-path-that-404s")
except urllib.error.HTTPError as exc:
    print(f"  HTTPError {exc.code} raised after "
          f"{(time.perf_counter()-t0)*1000:.0f} ms with no retries")

# --- section 6.1: why jitter matters, simulated ------------------------------
print("\n" + "=" * 66)
print("thundering herd: deterministic backoff vs full jitter")
print("=" * 66)
rng = random.Random(0)
n_clients = 1000
print(f"{'attempt':>8} {'deterministic':>28} {'full jitter':>28}")
for attempt in range(1, 5):
    window = 0.5 * 2 ** (attempt - 1)
    det_times = [window] * n_clients                       # all identical
    jit_times = [rng.uniform(0, window) for _ in range(n_clients)]

    # Peak load = most requests landing in any 100 ms bucket.
    def peak(times):
        buckets = {}
        for t in times:
            buckets[round(t, 1)] = buckets.get(round(t, 1), 0) + 1
        return max(buckets.values())

    print(f"{attempt:>8} {f'{peak(det_times)} req in one 100ms bucket':>28} "
          f"{f'{peak(jit_times)} req in one 100ms bucket':>28}")
print("\nDeterministic backoff delivers all 1,000 clients simultaneously at")
print("every retry — the same load that caused the outage. Jitter spreads")
print("them over a widening window, which is what lets a service recover.")

server.shutdown()
```

## 9. Common Mistakes

**Reading CSV without specifying dtypes.** Types are guessed from a sample, and
the guesses can differ between files.

**Using CSV for anything you will read again.** Parquet keeps types, compresses,
and lets you read only some columns.

**Unpickling untrusted data.** It runs arbitrary code, by design.

**Assuming JSON brings your types back intact.** It has no dates, no difference
between int and float, and no sets or tuples. And `NaN` is not valid JSON, even
though Python writes it.

**Retrying without backoff.** It hammers a service that is already struggling.

**Backing off without jitter.** Every client falls into step, creating a
thundering herd.

**Blindly retrying operations that are not idempotent.** A payment that timed
out may have gone through.

**Retrying 4xx errors.** The request is wrong, and it will be wrong again.

**Ignoring `Retry-After`.** The server told you when to come back.

**Reading only the first page.** You get partial data, silently.

**Building SQL by joining strings.** That is injection. Use parameters.

**N+1 queries.** Use a join, or fetch everything in one batch and group in
Python.

**Pulling raw rows into pandas just to aggregate them.** Push the reduction
into the database.

**Leaving connections open.** Use a context manager
({{ch:py-functions-classes}}).

## 10. Connection to Previous Chapters

{{ch:py-fundamentals}} gave you generators. They make the pagination in
{{sec:8-practical-example}} invisible to the caller and keep memory constant.
{{ch:py-functions-classes}} gave you the decorator that does the retrying and
the context manager that closes connections. {{ch:py-pandas}} gave you the
DataFrames being read and written. Its discussion of dtypes is why
{{sec:5-formal-explanation}} insists on stating types explicitly.
{{ch:py-numpy}} explains why columnar storage compresses well: a column has one
dtype, just like an array.

Looking ahead: {{ch:py-engineering}} tests and logs the code in this chapter.

Beyond Part II: {{ch:ds-collection}} covers bringing in data at scale.
{{ch:sd-apis-auth}} builds the server side of {{sec:8-practical-example}}.
{{ch:sd-fault-tolerance}} extends retry into circuit breakers, for exactly the
reason worked out in {{sec:6-mathematical-foundation}}. And
{{ch:aids-text-to-sql}} has language models writing the SQL. That makes
parameterisation a security question, not just good housekeeping.

## 11. Exercises

**Beginner**

1. Write a DataFrame with a datetime column to CSV and read it back. What is the
   dtype now? Fix it.
2. Encode a dict that contains a `set` as JSON. What happens, and why?
3. List three HTTP codes that should be retried and three that should not.
4. Write a parameterised SQLite query that filters by a string the user
   supplies.
5. Explain offset pagination and cursor pagination, in one sentence each.

**Intermediate**

6. Compare CSV and Parquet on a 100,000-row frame with mixed types. Compare file
   size, write time, read time, and whether dtypes survive.
7. Write `with_retry` so that it handles `Retry-After`. Test it against a server
   that returns 429 twice.
8. Show SQL injection working against a query built by concatenation. Then fix
   it.
9. Write a generator that pages through a cursor-based API. Show that memory
   does not grow with the number of pages.
10. Rewrite an N+1 loop as a single query and measure the difference.
11. Explain why `json.dumps` writes `NaN` even though that is not valid JSON.
    Explain what `allow_nan=False` is for.

**Advanced**

12. Use {{eq:backoff-jitter}} to compute the expected total wait for five
    attempts with $d_0 = 1$s, $b = 2$, and a cap of 30s, with and without
    jitter.
13. Simulate 1,000 clients with and without jitter. Plot requests per second
    against time.
14. Explain why parameterised queries are faster as well as safer, in terms of
    caching the query plan.
15. Design an idempotency scheme for an endpoint that is not idempotent, using
    keys generated by the client. Say what the server must store.
16. Use {{eq:columnar-io}} to predict the I/O saving from reading 3 of 200
    columns. Check it with Parquet.

**Implementation**

17. Build an API client with retry, backoff, pagination, a rate limiter, and
    structured logging of every request.
18. Write `read_csv_strict(path, schema)`. It should raise an error, rather than
    quietly converting, when a column does not match its declared type.
19. Build a small ETL (extract, transform, load) pipeline. Read JSON from an
    API, validate it, write Parquet, load it into SQLite, and query it back.
    Check the row count at every stage.
20. Write a linter (a tool that scans code for problems) that flags f-strings
    inside `execute()` calls. Run it over your own code.

**Reasoning**

21. CSV is the worst format on nearly every measure, yet it is still the most
    widely used. Why? What would have to change?
22. When should aggregation happen in the database, and when in pandas? Give one
    case for each where the other choice would be wrong.

## 12. Chapter Summary

File formats make different trade-offs, and each one loses something. CSV has
no type system, so every read is a guess — state dtypes explicitly. Parquet
keeps types, compresses well, and lets you read just some columns. That makes
it the right default for anything you read more than once. Pickle runs
arbitrary code when loaded, so never use it for data you do not trust.

JSON has six types. It has no dates, no difference between int and float, no
binary, no sets, and no valid way to write `NaN`. Python writes one anyway, and
other parsers reject it.

Network calls can fail in a third way that local calls cannot: they can succeed
without telling you. That is why idempotency decides what is safe to retry.
Retry only server-side failures and 429s. A 4xx will fail the same way again.

Backoff must include jitter. Without it, every client retries in step, and the
retry traffic itself stops the service recovering — the thundering herd. Full
jitter spreads the load over a growing window. It is the difference between an
outage that recovers and one that does not.

Parameterised queries send the SQL and the values separately, so a value can
never be read as code. Building queries by joining strings is SQL injection. It
is easy to avoid, and parameterisation is also faster because the database can
cache the plan.

The N+1 problem turns one query into $n+1$. That costs $n$ extra round trips of
pure waiting. It looks like an ordinary loop, which is why it is so common.

Push the reduction into the database and pull the complexity into Python.
Filter, join and aggregate on the server so less data crosses the network. Do
the Python-specific work in pandas.
