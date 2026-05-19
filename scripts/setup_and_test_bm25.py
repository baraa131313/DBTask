import psycopg2
import os
import sys

os.environ['PGCLIENTENCODING'] = 'UTF8'
sys.stdout.reconfigure(encoding='utf-8')

conn = psycopg2.connect(host='localhost', port=7890, user='postgres', dbname='postgres')
conn.autocommit = True
cur = conn.cursor()

print("=== Setup ===")
try:
    cur.execute("CREATE DATABASE service_reports")
    print("Created database")
except:
    print("Database already exists")

cur.close()
conn.close()

conn = psycopg2.connect(host='localhost', port=7890, user='postgres', dbname='service_reports')
conn.autocommit = True
cur = conn.cursor()

print("Creating table...")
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

print("Creating dictionaries...")
try:
    cur.execute("""
        CREATE TEXT SEARCH DICTIONARY english_dict (
            template = 'text',
            locale = 'en_US.UTF-8',
            case = 'lower',
            stemming = true,
            accent = false,
            frequency = true,
            position = true
        )
    """)
    print("Created english_dict")
except:
    print("english_dict already exists")

try:
    cur.execute("""
        CREATE TEXT SEARCH DICTIONARY fuzzy_dict (
            template = 'text',
            locale = 'en_US.UTF-8',
            case = 'lower',
            stemming = false,
            accent = false
        )
    """)
    print("Created fuzzy_dict")
except:
    print("fuzzy_dict already exists")

print("Creating indexes...")
try:
    cur.execute("""
        CREATE INDEX service_reports_search_idx ON service_reports
        USING inverted(id, summary english_dict, description english_dict,
        resolution english_dict, parts_replaced english_dict)
    """)
    print("Created search index")
except:
    print("search index already exists")

try:
    cur.execute("""
        CREATE INDEX service_reports_fuzzy_idx ON service_reports
        USING inverted(id, summary fuzzy_dict, description fuzzy_dict)
    """)
    print("Created fuzzy index")
except:
    print("fuzzy index already exists")

print("\nVerifying...")
cur.execute("SELECT COUNT(*) FROM service_reports")
count = cur.fetchone()[0]
print(f"Total rows: {count}")
if count == 0:
    print("No data loaded yet. Run load_data.py to load data.")

cur.close()
conn.close()
