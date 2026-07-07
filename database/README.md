# Relational Database Schema Design & Seeder Hub

This directory contains the database migration, reference lookup, seeding, backup, and restore scripts for setting up and managing the production PostgreSQL datastore for the **Autonomous Business Intelligence Agent**.

---

## 📂 Folder Structure

```
database/
├── migrations/
│   └── 001_initial_schema.sql  # Initial table layouts, keys, and indexes
├── backups/
│   └── .gitkeep                # Directory housing SQL raw backup files
├── 02_lookup_data.sql          # Seed scripts for static lookup (categories, brands)
├── 03_create_views.sql         # Pre-compiled database views for reporting
├── 04_validation_queries.sql    # Business rule validation audits
├── 05_reset_operations.sql     # Safe wipe and drop scripts
├── seed_database.py            # High-performance Python-based batch data seeder
├── backup_database.ps1         # Windows Automated database backup utility
├── backup_database.sh          # Linux Automated database backup utility
├── restore_database.ps1        # Windows Database restoration helper
├── restore_database.sh         # Linux Database restoration helper
└── README.md                   # System documentation
```

---

## 🏛️ Schema Design & ER Relationships

The database is built on a clean Third Normal Form (3NF) relational layout, ensuring referential integrity and performance:

```mermaid
erLock
    categories ||--o{ products : "groups"
    brands ||--o{ products : "labels"
    products ||--|| inventory : "tracks stock"
    products ||--o{ sale_items : "sold in"
    products ||--o{ purchases : "restocked in"
    
    customers ||--o{ sales : "places"
    employees ||--o{ sales : "registers"
    suppliers ||--o{ purchases : "supplies"
    
    sales ||--|{ sale_items : "contains"
```

---

## ⚙️ Execution Order

To set up the database from scratch:

1. **`migrations/001_initial_schema.sql`**
   Defines core tables, columns, constraints, and optimization indexes.
2. **`02_lookup_data.sql`**
   Seeds static product categories and Indian brand classifications.
3. **`seed_database.py`**
   Runs the batch data seeder utility to generate and insert mock retail transactions.
4. **`03_create_views.sql`**
   Compiles analytical reporting views.
5. **`04_validation_queries.sql`**
   Executes audits for business rules and data anomalies.

---

## 📦 Migration Strategy

For version-controlled schema evolution:
- Migration files are stored inside `database/migrations/` using 3-digit prefix numbering (e.g. `001_initial_schema.sql`).
- Apply migrations sequentially in ascending order when altering the schema.
- Create new migration files (e.g. `002_add_returns.sql`, `003_add_discount_tables.sql`) for any future modifications. Do not modify existing, applied migration files.

---

## ⚡ Seeding Workflow

To populate the database with realistic retail data:
- Execute `python database/seed_database.py`.
- The seeder connects using `Settings.DATABASE_URL` from the root `.env` file.
- Generates 500 products, 2000 customers, 80 suppliers, 40 employees, and ~25,000 sales transactions (~100,000+ total rows).
- Uses `psycopg2.extras.execute_values` for high-performance batch insertion inside a single transaction.

---

## 💾 Backup Strategy

To automate database snapshots:
- Run `database/backup_database.ps1` (Windows) or `database/backup_database.sh` (Linux).
- The script automatically reads connection credentials from the root `.env` file, extracts parameters, and calls `pg_dump`.
- Snapshots are saved to `database/backups/` using the naming pattern: `autonomous_bi_YYYYMMDD_HHMMSS.sql`.

---

## 🔄 Restore Strategy

To restore a database state from a backup:
- Execute `database/restore_database.ps1 -BackupFile <path_to_backup>` (Windows) or `database/restore_database.sh <path_to_backup>` (Linux).
- The script will first wipe existing schemas using `05_reset_operations.sql` if present, then execute restoration via `psql`.
