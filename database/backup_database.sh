#!/usr/bin/env bash
# =============================================================================
# backup_database.sh
# Automated PostgreSQL database backup script for Linux/UNIX environments.
# =============================================================================
set -euo pipefail

# Resolve project root and load env
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
PROJECT_ROOT="$SCRIPT_DIR/.."
ENV_FILE="$PROJECT_ROOT/.env"

if [ -f "$ENV_FILE" ]; then
    export $(grep -v '^#' "$ENV_FILE" | xargs)
fi

DB_URL=${DATABASE_URL:-""}
if [ -z "$DB_URL" ]; then
    echo "Error: DATABASE_URL is not set."
    exit 1
fi

# Regex to parse URL
proto_rest="${DB_URL#*://}"
user_pass="${proto_rest%%@*}"
host_port_db="${proto_rest#*@}"

user="${user_pass%%:*}"
pass="${user_pass#*:}"

host_port="${host_port_db%%/*}"
db="${host_port_db#*/}"
db="${db%%\?*}"

if [[ "$host_port" == *":"* ]]; then
    host="${host_port%%:*}"
    port="${host_port#*:}"
else
    host="$host_port"
    port=5432
fi

# Ensure backups directory exists
BACKUP_DIR="$SCRIPT_DIR/backups"
mkdir -p "$BACKUP_DIR"

TIMESTAMP=$(date +"%Y%m%d_%H%m%S")
BACKUP_FILE="$BACKUP_DIR/autonomous_bi_$TIMESTAMP.sql"

echo "Backing up database $db to $BACKUP_FILE..."
export PGPASSWORD="$pass"
pg_dump -h "$host" -p "$port" -U "$user" -d "$db" -F p -f "$BACKUP_FILE"

echo "✅ Backup completed successfully!"
