"""read-only role for the future AI assistant: catalog and aggregate-safe tables only, never personal data

Revision ID: 0002_readonly_role
Revises: 0001_initial
Create Date: 2026-12-14

A role is cluster-wide. If the migrating user may not create roles (some hosts), the role step is skipped with a
NOTICE and the owner creates it by hand (SQL in HISOBOT.md); the grants below then apply on the next upgrade.
"""
from alembic import op

from jaxa_api.models import READONLY_TABLES

revision = "0002_readonly_role"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

ROLE = "jaxa_readonly"


def upgrade() -> None:
    tables = ", ".join(READONLY_TABLES)
    op.execute(
        f"""
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{ROLE}') THEN
    IF (SELECT rolsuper OR rolcreaterole FROM pg_roles WHERE rolname = current_user) THEN
      CREATE ROLE {ROLE} NOLOGIN;
    ELSE
      RAISE NOTICE 'cannot create role {ROLE} here: create it by hand, then run the upgrade again';
    END IF;
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{ROLE}') THEN
    EXECUTE 'GRANT USAGE ON SCHEMA public TO {ROLE}';
    EXECUTE 'GRANT SELECT ON {tables} TO {ROLE}';
  END IF;
END
$$;
"""
    )


def downgrade() -> None:
    tables = ", ".join(READONLY_TABLES)
    op.execute(
        f"""
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{ROLE}') THEN
    EXECUTE 'REVOKE SELECT ON {tables} FROM {ROLE}';
    EXECUTE 'REVOKE USAGE ON SCHEMA public FROM {ROLE}';
    IF (SELECT rolsuper OR rolcreaterole FROM pg_roles WHERE rolname = current_user) THEN
      EXECUTE 'DROP ROLE {ROLE}';
    END IF;
  END IF;
END
$$;
"""
    )
