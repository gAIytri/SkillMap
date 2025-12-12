"""
Performance Indexes Migration
Adds missing indexes for faster queries

Run this after setting up database:
    python migrations/add_performance_indexes.py
"""
from sqlalchemy import text, create_engine
from config.settings import settings
import sys


def add_indexes(engine):
    """Add performance indexes to database tables"""
    print("\n🔧 Adding Performance Indexes...")
    print(f"Database: {settings.DATABASE_TYPE.upper()}\n")

    indexes = [
        # Projects table indexes
        {
            "name": "idx_projects_user_id",
            "sql": "CREATE INDEX IF NOT EXISTS idx_projects_user_id ON projects(user_id);",
            "description": "Index on projects.user_id for faster user project lookups"
        },
        {
            "name": "idx_projects_updated_at",
            "sql": "CREATE INDEX IF NOT EXISTS idx_projects_updated_at ON projects(updated_at DESC);",
            "description": "Index on projects.updated_at for sorting by modification time"
        },
        {
            "name": "idx_projects_user_updated",
            "sql": "CREATE INDEX IF NOT EXISTS idx_projects_user_updated ON projects(user_id, updated_at DESC);",
            "description": "Composite index for user's projects ordered by update time"
        },

        # Credit transactions table indexes
        {
            "name": "idx_transactions_user_id",
            "sql": "CREATE INDEX IF NOT EXISTS idx_transactions_user_id ON credit_transactions(user_id);",
            "description": "Index on credit_transactions.user_id for faster user transaction lookups"
        },
        {
            "name": "idx_transactions_created_at",
            "sql": "CREATE INDEX IF NOT EXISTS idx_transactions_created_at ON credit_transactions(created_at DESC);",
            "description": "Index on credit_transactions.created_at for time-based queries"
        },
        {
            "name": "idx_transactions_user_created",
            "sql": "CREATE INDEX IF NOT EXISTS idx_transactions_user_created ON credit_transactions(user_id, created_at DESC);",
            "description": "Composite index for user's transactions ordered by creation time"
        },
        {
            "name": "idx_transactions_type",
            "sql": "CREATE INDEX IF NOT EXISTS idx_transactions_type ON credit_transactions(transaction_type);",
            "description": "Index on credit_transactions.transaction_type for filtering by type"
        },
        {
            "name": "idx_transactions_stripe_session",
            "sql": "CREATE INDEX IF NOT EXISTS idx_transactions_stripe_session ON credit_transactions(stripe_session_id);",
            "description": "Index on stripe_session_id for webhook idempotency checks"
        },
        {
            "name": "idx_transactions_project_id",
            "sql": "CREATE INDEX IF NOT EXISTS idx_transactions_project_id ON credit_transactions(project_id);",
            "description": "Index on credit_transactions.project_id for project-specific queries"
        },

        # Users table indexes
        {
            "name": "idx_users_email",
            "sql": "CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);",
            "description": "Index on users.email for faster login lookups"
        },
        {
            "name": "idx_users_google_id",
            "sql": "CREATE INDEX IF NOT EXISTS idx_users_google_id ON users(google_id);",
            "description": "Index on users.google_id for Google OAuth lookups"
        },
        {
            "name": "idx_users_verification_token",
            "sql": "CREATE INDEX IF NOT EXISTS idx_users_verification_token ON users(verification_token);",
            "description": "Index on users.verification_token for email verification"
        },
        {
            "name": "idx_users_verification_link_token",
            "sql": "CREATE INDEX IF NOT EXISTS idx_users_verification_link_token ON users(verification_link_token);",
            "description": "Index on users.verification_link_token for magic link verification"
        },
        {
            "name": "idx_users_created_at",
            "sql": "CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at);",
            "description": "Index on users.created_at for cleanup job and analytics"
        },

        # Base resumes table indexes
        {
            "name": "idx_base_resumes_user_id",
            "sql": "CREATE INDEX IF NOT EXISTS idx_base_resumes_user_id ON base_resumes(user_id);",
            "description": "Index on base_resumes.user_id for faster user resume lookups"
        },
    ]

    created_count = 0
    skipped_count = 0
    error_count = 0

    with engine.connect() as conn:
        # Start transaction
        trans = conn.begin()

        try:
            for index in indexes:
                try:
                    print(f"➜ Creating {index['name']}...")
                    print(f"  {index['description']}")

                    conn.execute(text(index['sql']))
                    created_count += 1
                    print(f"  ✅ Success\n")

                except Exception as e:
                    error_msg = str(e)
                    if "already exists" in error_msg.lower() or "duplicate" in error_msg.lower():
                        skipped_count += 1
                        print(f"  ⏭️  Already exists\n")
                    else:
                        error_count += 1
                        print(f"  ❌ Error: {e}\n")

            # Commit transaction
            trans.commit()
            print("=" * 60)
            print(f"\n📊 Summary:")
            print(f"   ✅ Created: {created_count} indexes")
            print(f"   ⏭️  Skipped: {skipped_count} indexes (already exist)")
            print(f"   ❌ Errors:  {error_count} indexes")
            print(f"\n🎉 Total: {len(indexes)} indexes processed\n")

            if error_count > 0:
                print("⚠️  Some indexes failed to create. Check errors above.")
                return False

            return True

        except Exception as e:
            trans.rollback()
            print(f"\n❌ Transaction failed: {e}")
            print("All changes have been rolled back.")
            return False


def verify_indexes(engine):
    """Verify that indexes exist"""
    print("\n🔍 Verifying Indexes...")

    verification_queries = {
        "sqlite": "SELECT name FROM sqlite_master WHERE type='index' AND sql NOT NULL;",
        "postgresql": "SELECT indexname FROM pg_indexes WHERE schemaname = 'public';"
    }

    query = verification_queries.get(settings.DATABASE_TYPE)
    if not query:
        print(f"⚠️  Index verification not implemented for {settings.DATABASE_TYPE}")
        return

    try:
        with engine.connect() as conn:
            result = conn.execute(text(query))
            indexes = [row[0] for row in result]

            # Check for our performance indexes
            our_indexes = [name for name in indexes if name.startswith("idx_")]

            print(f"\n✅ Found {len(our_indexes)} performance indexes:")
            for idx_name in sorted(our_indexes):
                print(f"   • {idx_name}")

    except Exception as e:
        print(f"❌ Verification failed: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("SKILLMAP - PERFORMANCE INDEXES MIGRATION")
    print("=" * 60)

    # Create engine
    try:
        engine = create_engine(settings.DATABASE_URL)
        print(f"✅ Connected to {settings.DATABASE_TYPE.upper()} database\n")

        # Add indexes
        success = add_indexes(engine)

        if success:
            # Verify indexes
            verify_indexes(engine)
            print("\n✅ Migration completed successfully!\n")
            sys.exit(0)
        else:
            print("\n❌ Migration failed!\n")
            sys.exit(1)

    except Exception as e:
        print(f"\n❌ Failed to connect to database: {e}\n")
        print("Make sure DATABASE_URL is correctly set in .env file")
        sys.exit(1)
