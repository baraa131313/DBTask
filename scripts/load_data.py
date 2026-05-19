import csv
import psycopg2

def load_csv(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)
        return list(reader)

def load_postgres(rows):
    conn = psycopg2.connect(host="localhost", port=5432, user="bench", password="bench123", dbname="service_reports")
    conn.autocommit = True
    cur = conn.cursor()

    cur.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS service_reports (
            id INTEGER PRIMARY KEY,
            machine_id VARCHAR,
            report_date DATE,
            technician VARCHAR,
            category VARCHAR,
            summary VARCHAR,
            description VARCHAR,
            resolution VARCHAR,
            parts_replaced VARCHAR,
            severity VARCHAR
        )
    """)

    cur.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'service_reports' AND column_name = 'search_vector'
            ) THEN
                ALTER TABLE service_reports ADD COLUMN search_vector tsvector;
            END IF;
        END $$
    """)

    cur.execute("""
        CREATE OR REPLACE FUNCTION update_search_vector() RETURNS trigger AS $$
        BEGIN
            NEW.search_vector := to_tsvector('english',
                coalesce(NEW.summary, '') || ' ' ||
                coalesce(NEW.description, '') || ' ' ||
                coalesce(NEW.resolution, '') || ' ' ||
                coalesce(NEW.parts_replaced, ''));
            RETURN NEW;
        END $$ LANGUAGE plpgsql
    """)

    cur.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_trigger WHERE tgname = 'trg_search_vector'
            ) THEN
                CREATE TRIGGER trg_search_vector
                BEFORE INSERT OR UPDATE ON service_reports
                FOR EACH ROW EXECUTE FUNCTION update_search_vector();
            END IF;
        END $$
    """)

    cur.execute("DELETE FROM service_reports")

    for r in rows:
        cur.execute("""
            INSERT INTO service_reports (id, machine_id, report_date, technician, category, summary, description, resolution, parts_replaced, severity)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, r)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_search_vector ON service_reports USING gin(search_vector)
    """)

    cur.close()
    conn.close()
    print(f"PostgreSQL: loaded {len(rows)} rows")

def load_serenedb(rows):
    conn = psycopg2.connect(host="localhost", port=7890, user="postgres", dbname="service_reports")
    conn.autocommit = True
    cur = conn.cursor()

    cur.execute("DELETE FROM service_reports")

    for r in rows:
        cur.execute("""
            INSERT INTO service_reports (id, machine_id, report_date, technician, category, summary, description, resolution, parts_replaced, severity)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, r)
    cur.close()
    conn.close()
    print(f"SereneDB: loaded {len(rows)} rows")

if __name__ == "__main__":
    rows = load_csv("data/service_reports.csv")
    load_postgres(rows)
    load_serenedb(rows)
