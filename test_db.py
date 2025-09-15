import psycopg2

conn = psycopg2.connect(
    dbname="railway",                 # PGDATABASE
    user="postgres",                  # PGUSER
    password="qZNTUSZxFLxOmwuUIHNOjsGbmJxhwVMq",    # PGPASSWORD (copy from Railway when you click "show")
    host="yamanote.proxy.rlwy.net",   # PGHOST
    port="22667"                      # PGPORT
)

cur = conn.cursor()
cur.execute("SELECT version();")
print("✅ Connected to:", cur.fetchone())

cur.close()
conn.close()
