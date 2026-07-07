#!/usr/bin/env bash
# =============================================================================
# restore_database.sh
# Automated PostgreSQL database restore script for Linux/UNIX environments.
# =============================================================================
set -euo pipefail

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <path_to_backup_file>"
    exit 1
fi

BACKUP_FILE="$1"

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

if [ ! -f "$BACKUP_FILE" ]; then
    echo "Error: Backup file not found at $BACKUP_FILE"
    exit 1
fi

echo "Restoring backup $BACKUP_FILE to database $db..."
export PGPASSWORD="$pass"

# Run reset script first to clear out schemas cleanly if reset operations exists
RESET_FILE="$SCRIPT_DIR/05_reset_operations.sql"
if [ -f "$RESET_FILE" ]; then
    echo "Cleaning up existing database objects..."
    psql -h "$host" -p "$port" -U "$user" -d "$db" -f "$RESET_FILE" > /dev/null
fi

psql -h "$host" -p "$port" -U "$user" -d "$db" -f "$BACKUP_FILE"

echo "✅ Database restore completed successfully!"
