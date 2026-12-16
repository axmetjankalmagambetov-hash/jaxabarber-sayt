"""Salon links (stage 6B, owner 2026-12-16). t.me/jaxa_barber is a personal account and leaves the site:
general booking = the salon's Navbat bot, shop / course questions = the site's sales bot (`shop_url`).
Data only, for a database seeded before this change (a fresh seed writes the same from catalog.js).

Revision ID: 0009_salon_bot_links
Revises: 0008_master_booking_link
Create Date: 2026-12-16
"""
from alembic import op

revision = "0009_salon_bot_links"
down_revision = "0008_master_booking_link"
branch_labels = None
depends_on = None

OLD = "https://t.me/jaxa_barber"
BOOKING = "https://t.me/salon_nawbet_bot"
SHOP = "https://t.me/jaxabarbersatiw_bot"


def upgrade() -> None:
    op.execute(f"""update settings set value = jsonb_set(value, '{{booking_url}}', '"{BOOKING}"')
                   where key = 'salon' and coalesce(value->>'booking_url', '') in ('', '{OLD}')""")
    op.execute(f"""update settings set value = jsonb_set(value, '{{shop_url}}', '"{SHOP}"')
                   where key = 'salon' and coalesce(value->>'shop_url', '') = ''""")


def downgrade() -> None:
    op.execute("update settings set value = value - 'shop_url' where key = 'salon'")
    # booking_url stays the salon bot: the personal account is never put back on the site
