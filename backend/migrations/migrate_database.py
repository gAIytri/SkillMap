"""
Database Migration Script
Migrate data between SQLite and PostgreSQL

Usage:
    # SQLite → PostgreSQL
    python migrations/migrate_database.py \
        --from sqlite:///./skillmap.db \
        --to postgresql://user:pass@host:5432/skillmap

    # PostgreSQL → SQLite
    python migrations/migrate_database.py \
        --from postgresql://user:pass@host:5432/skillmap \
        --to sqlite:///./skillmap_backup.db
"""
import argparse
import sys
from sqlalchemy import create_engine, MetaData, Table
from sqlalchemy.orm import sessionmaker
from datetime import datetime


def get_database_type(url: str) -> str:
    """Detect database type from URL"""
    if url.startswith("postgresql"):
        return "postgresql"
    elif url.startswith("sqlite"):
        return "sqlite"
    else:
        raise ValueError(f"Unsupported database type in URL: {url}")


def create_tables(source_engine, target_engine):
    """Create tables in target database based on source schema"""
    print("\n📋 Creating Tables in Target Database...")

    # Reflect source schema
    source_metadata = MetaData()
    source_metadata.reflect(bind=source_engine)

    # Create tables in target (will skip if exist)
    try:
        source_metadata.create_all(bind=target_engine)
        print(f"✅ Created {len(source_metadata.tables)} tables\n")
        return True
    except Exception as e:
        print(f"❌ Failed to create tables: {e}\n")
        return False


def migrate_table(source_session, target_session, table_name: str, table: Table) -> int:
    """
    Migrate data from source table to target table.
    Returns number of rows migrated.
    """
    print(f"➜ Migrating {table_name}...")

    try:
        # Fetch all rows from source
        source_rows = source_session.execute(table.select()).fetchall()
        row_count = len(source_rows)

        if row_count == 0:
            print(f"  ⏭️  No data to migrate\n")
            return 0

        # Convert rows to dictionaries
        column_names = table.columns.keys()
        rows_as_dicts = [dict(zip(column_names, row)) for row in source_rows]

        # Insert into target in batches of 100
        batch_size = 100
        for i in range(0, len(rows_as_dicts), batch_size):
            batch = rows_as_dicts[i:i+batch_size]
            target_session.execute(table.insert(), batch)

        target_session.commit()
        print(f"  ✅ Migrated {row_count} rows\n")
        return row_count

    except Exception as e:
        target_session.rollback()
        print(f"  ❌ Error: {e}\n")
        return 0


def migrate_database(source_url: str, target_url: str, skip_tables: list = None):
    """
    Main migration function.

    Args:
        source_url: Source database URL
        target_url: Target database URL
        skip_tables: List of table names to skip
    """
    print("=" * 70)
    print("SKILLMAP - DATABASE MIGRATION")
    print("=" * 70)

    source_type = get_database_type(source_url)
    target_type = get_database_type(target_url)

    print(f"\nSource Database: {source_type.upper()}")
    print(f"Target Database: {target_type.upper()}\n")

    # Confirm migration
    print("⚠️  WARNING: This will overwrite data in the target database!")
    response = input("Do you want to continue? (yes/no): ")
    if response.lower() != "yes":
        print("\n❌ Migration cancelled by user\n")
        sys.exit(0)

    # Create engines
    try:
        print("\n🔌 Connecting to databases...")
        source_engine = create_engine(source_url)
        target_engine = create_engine(target_url)

        # Test connections
        source_engine.connect()
        target_engine.connect()
        print("✅ Connected to both databases\n")

    except Exception as e:
        print(f"❌ Failed to connect: {e}\n")
        sys.exit(1)

    # Create sessions
    SourceSession = sessionmaker(bind=source_engine)
    TargetSession = sessionmaker(bind=target_engine)

    source_session = SourceSession()
    target_session = TargetSession()

    # Reflect source schema
    print("🔍 Analyzing Source Schema...")
    source_metadata = MetaData()
    source_metadata.reflect(bind=source_engine)
    table_names = list(source_metadata.tables.keys())
    print(f"✅ Found {len(table_names)} tables: {', '.join(table_names)}\n")

    # Create tables in target
    if not create_tables(source_engine, target_engine):
        print("❌ Failed to create tables. Aborting migration.\n")
        sys.exit(1)

    # Filter tables to migrate
    skip_tables = skip_tables or []
    tables_to_migrate = [name for name in table_names if name not in skip_tables]

    # Define migration order (to respect foreign key constraints)
    # Users must be migrated before projects, transactions, etc.
    migration_order = [
        "users",
        "base_resumes",
        "projects",
        "credit_transactions",
        "admins"
    ]

    # Add any remaining tables not in explicit order
    for table_name in tables_to_migrate:
        if table_name not in migration_order:
            migration_order.append(table_name)

    # Filter to only tables that exist
    migration_order = [name for name in migration_order if name in tables_to_migrate]

    print(f"📦 Migrating {len(migration_order)} tables...\n")
    print("-" * 70)

    # Migrate tables
    migration_stats = {}
    start_time = datetime.now()

    for table_name in migration_order:
        table = source_metadata.tables[table_name]
        row_count = migrate_table(source_session, target_session, table_name, table)
        migration_stats[table_name] = row_count

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # Close sessions
    source_session.close()
    target_session.close()

    # Print summary
    print("=" * 70)
    print("\n📊 MIGRATION SUMMARY\n")
    print(f"{'Table':<30} {'Rows Migrated':>15}")
    print("-" * 70)

    total_rows = 0
    for table_name, row_count in migration_stats.items():
        print(f"{table_name:<30} {row_count:>15,}")
        total_rows += row_count

    print("-" * 70)
    print(f"{'TOTAL':<30} {total_rows:>15,}")
    print(f"\n⏱️  Duration: {duration:.2f} seconds")
    print(f"📈 Speed: {total_rows/duration:.0f} rows/second\n")

    print("✅ Migration completed successfully!\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate SkillMap database between SQLite and PostgreSQL")

    parser.add_argument(
        "--from",
        dest="source",
        required=True,
        help="Source database URL (e.g., sqlite:///./skillmap.db)"
    )

    parser.add_argument(
        "--to",
        dest="target",
        required=True,
        help="Target database URL (e.g., postgresql://user:pass@host:5432/skillmap)"
    )

    parser.add_argument(
        "--skip",
        dest="skip_tables",
        nargs="*",
        default=[],
        help="Tables to skip (space-separated)"
    )

    args = parser.parse_args()

    try:
        migrate_database(args.source, args.target, args.skip_tables)
        sys.exit(0)
    except KeyboardInterrupt:
        print("\n\n❌ Migration cancelled by user\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Migration failed: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
