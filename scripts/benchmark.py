import time
import psycopg2
import random
import statistics

random.seed(42)
RUNS = 10

def extract_words(conn):
    cur = conn.cursor()
    cur.execute("""
        SELECT DISTINCT word FROM (
            SELECT unnest(string_to_array(lower(description), ' ')) AS word FROM service_reports
            UNION
            SELECT unnest(string_to_array(lower(summary), ' ')) FROM service_reports
            UNION
            SELECT unnest(string_to_array(lower(resolution), ' ')) FROM service_reports
            UNION
            SELECT unnest(string_to_array(lower(parts_replaced), ' ')) FROM service_reports
        ) sub
    """)
    all_words = [row[0].strip(".,;:!?()") for row in cur.fetchall()]
    all_words = [w for w in all_words if len(w) > 3 and w.isalpha()]
    seen = set()
    unique = []
    for w in all_words:
        if w not in seen:
            seen.add(w)
            unique.append(w)
    unique.sort()
    return unique

def make_typo(word):
    if len(word) <= 3:
        return None
    i = random.randint(1, len(word) - 2)
    return word[:i] + word[i+1:]

def run_timed_query(conn, query):
    cur = conn.cursor()
    start = time.perf_counter()
    cur.execute(query)
    rows = cur.fetchall()
    elapsed = (time.perf_counter() - start) * 1000
    cur.close()
    return round(elapsed, 2), len(rows)

def run_timed_query_avg(conn, query, runs=RUNS):
    """Run query multiple times, return average time and row count."""
    times = []
    row_count = 0
    for _ in range(runs):
        ms, rc = run_timed_query(conn, query)
        times.append(ms)
        row_count = rc
    return round(statistics.mean(times), 2), row_count


def build_phrase_queries(terms):
    pairs = []
    for term in terms:
        pg_q = f"SELECT * FROM service_reports WHERE search_vector @@ to_tsquery('english', '{term}')"
        sdb_q = (
            f"SELECT * FROM service_reports_search_idx "
            f"WHERE PHRASE_MATCHES(summary, '{term}') "
            f"OR PHRASE_MATCHES(description, '{term}') "
            f"OR PHRASE_MATCHES(resolution, '{term}') "
            f"OR PHRASE_MATCHES(parts_replaced, '{term}')"
        )
        pairs.append({"label": term, "pg_q": pg_q, "sdb_q": sdb_q})
    return pairs

def build_fuzzy_queries(terms):
    pairs = []
    typos_used = set()
    for term in terms:
        typo = make_typo(term)
        if typo is None or typo in typos_used:
            continue
        typos_used.add(typo)
        pg_q = f"SELECT * FROM service_reports WHERE strict_word_similarity('{typo}', description) > 0.3"
        sdb_q = f"SELECT * FROM service_reports_fuzzy_idx WHERE levenshtein_matches(description, '{typo}', 1)"
        pairs.append({"label": f"{typo} ({term})", "pg_q": pg_q, "sdb_q": sdb_q})
        if len(pairs) >= 100:
            break
    return pairs

def build_ranking_queries(terms):
    pairs = []
    for term in terms:
        pg_q = (
            f"SELECT *, ts_rank(search_vector, to_tsquery('english', '{term}')) AS rank "
            f"FROM service_reports "
            f"WHERE search_vector @@ to_tsquery('english', '{term}') "
            f"ORDER BY rank DESC"
        )
        sdb_q = (
            f"SELECT *, BM25(tableoid) AS relevance "
            f"FROM service_reports_search_idx "
            f"WHERE PHRASE_MATCHES(description, '{term}') "
            f"ORDER BY BM25(tableoid) DESC"
        )
        pairs.append({"label": term, "pg_q": pg_q, "sdb_q": sdb_q})
    return pairs

def build_wildcard_queries(terms):
    pairs = []
    prefixes_used = set()
    for term in terms:
        prefix = term[:random.randint(3, max(3, len(term) - 2))]
        if prefix in prefixes_used:
            continue
        prefixes_used.add(prefix)
        pg_q = f"SELECT * FROM service_reports WHERE description ILIKE '%{prefix}%'"
        sdb_q = f"SELECT * FROM service_reports_search_idx WHERE description @@ ts_like('{prefix}%')"
        pairs.append({"label": prefix, "pg_q": pg_q, "sdb_q": sdb_q})
        if len(pairs) >= 100:
            break
    return pairs


def run_benchmark(pg_conn, sdb_conn, query_pairs):
    # Warm-up: run all queries once without recording
    for qp in query_pairs:
        try:
            run_timed_query(pg_conn, qp["pg_q"])
        except:
            pg_conn.rollback()
        try:
            run_timed_query(sdb_conn, qp["sdb_q"])
        except:
            sdb_conn.rollback()

    # Measured runs: each query runs RUNS times, take the average
    results = []
    for qp in query_pairs:
        try:
            pg_ms, pg_rows = run_timed_query_avg(pg_conn, qp["pg_q"])
        except:
            pg_conn.rollback()
            pg_ms, pg_rows = -1, 0
        try:
            sdb_ms, sdb_rows = run_timed_query_avg(sdb_conn, qp["sdb_q"])
        except:
            sdb_conn.rollback()
            sdb_ms, sdb_rows = -1, 0
        results.append({
            "label": qp["label"],
            "pg_ms": pg_ms, "sdb_ms": sdb_ms,
            "pg_rows": pg_rows, "sdb_rows": sdb_rows,
        })
    return results


def summarize(results):
    valid = [r for r in results if r["pg_ms"] >= 0 and r["sdb_ms"] >= 0]
    if not valid:
        return {}
    pg_times = [r["pg_ms"] for r in valid]
    sdb_times = [r["sdb_ms"] for r in valid]
    return {
        "num_queries": len(valid),
        "pg_avg_ms": round(statistics.mean(pg_times), 2),
        "sdb_avg_ms": round(statistics.mean(sdb_times), 2),
        "pg_stdev_ms": round(statistics.stdev(pg_times), 2) if len(pg_times) > 1 else 0,
        "sdb_stdev_ms": round(statistics.stdev(sdb_times), 2) if len(sdb_times) > 1 else 0,
    }


if __name__ == "__main__":
    pg_conn = psycopg2.connect(host="localhost", port=5432, user="bench", password="bench123", dbname="service_reports")
    sdb_conn = psycopg2.connect(host="localhost", port=7890, user="postgres", dbname="service_reports")
    sdb_conn.autocommit = True

    print("Extracting words from data...")
    words = extract_words(pg_conn)
    print(f"Found {len(words)} unique words")
    print(f"Each query runs {RUNS} times (average taken). Warm-up pass before measuring.\n")

    phrase_terms = words[:100]
    fuzzy_terms = words[:]
    random.shuffle(fuzzy_terms)
    ranking_terms = words[:100]
    wildcard_terms = words[:]
    random.shuffle(wildcard_terms)

    benchmarks = {
        "phrase": build_phrase_queries(phrase_terms),
        "fuzzy": build_fuzzy_queries(fuzzy_terms),
        "ranking": build_ranking_queries(ranking_terms),
        "wildcard": build_wildcard_queries(wildcard_terms),
    }

    for name, pairs in benchmarks.items():
        print(f"--- {name.title()} Search ({len(pairs)} queries x {RUNS} runs + warm-up) ---")
        results = run_benchmark(pg_conn, sdb_conn, pairs)
        stats = summarize(results)
        print(f"  PG  avg: {stats['pg_avg_ms']}ms  stdev: {stats['pg_stdev_ms']}ms")
        print(f"  SDB avg: {stats['sdb_avg_ms']}ms  stdev: {stats['sdb_stdev_ms']}ms\n")

    print("Done.")

    pg_conn.close()
    sdb_conn.close()
