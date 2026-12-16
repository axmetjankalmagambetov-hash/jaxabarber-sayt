"""Master Azamat is connected in the Navbat bot (owner, 2026-12-16): his site button opens his own business there.
Data only, for a database seeded before this change (a fresh seed writes the same from catalog.js).

Revision ID: 0008_master_booking_link
Revises: 0007_auth
Create Date: 2026-12-16
"""
from alembic import op

revision = "0008_master_booking_link"
down_revision = "0007_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("update masters set bot_slug = 'master-azamat' where slug = 'azamat' and bot_slug is null")
    op.execute("""update settings set value = jsonb_set(value, '{bot_username}', '"salon_nawbet_bot"')
                  where key = 'booking' and coalesce(value->>'bot_username', '') = ''""")


def downgrade() -> None:
    op.execute("update masters set bot_slug = null where slug = 'azamat' and bot_slug = 'master-azamat'")
    op.execute("""update settings set value = jsonb_set(value, '{bot_username}', 'null')
                  where key = 'booking' and value->>'bot_username' = 'salon_nawbet_bot'""")
