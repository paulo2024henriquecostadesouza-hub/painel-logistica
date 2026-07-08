#!/bin/sh
set -e

echo "Aguardando PostgreSQL ficar disponível..."
python << 'EOF'
import os, time, sys
db_url = os.environ.get('DATABASE_URL', '')
for i in range(30):
    try:
        import psycopg
        psycopg.connect(db_url)
        print("PostgreSQL disponível.")
        sys.exit(0)
    except Exception:
        print(f"Tentativa {i+1}/30 — aguardando...")
        time.sleep(2)
print("PostgreSQL não respondeu após 60s. Abortando.")
sys.exit(1)
EOF

exec "$@"
