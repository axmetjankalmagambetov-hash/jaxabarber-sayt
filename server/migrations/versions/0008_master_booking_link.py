"""Booking links (stage 6B, owner 2026-12-16). Data only, for a database seeded before this change (a fresh seed
writes the same from catalog.js):
- master Azamat is connected in the Navbat bot: his button opens his own business there;
- t.me/jaxa_barber is a personal account and leaves the site: general booking = the salon's Navbat bot,
  shop / course questions = the site's sales bot (`shop_url`).

Revision ID: 0008_master_booking_link
Revises: 0007_auth
Create Date: 2026-12-16
"""
from alembic import op

revision = "0008_master_booking_link"
down_revision = "0007_auth"
branch_labels = None
depends_on = None

OLD = "https://t.me/jaxa_barber"
BOOKING = "https://t.me/salon_nawbet_bot"
SHOP = "https://t.me/jaxabarbersatiw_bot"


def upgrade() -> None:
    op.execute("update masters set bot_slug = 'master-azamat' where slug = 'azamat' and bot_slug is null")
    op.execute("""update settings set value = jsonb_set(value, '{bot_username}', '"salon_nawbet_bot"')
                  where key = 'booking' and coalesce(value->>'bot_username', '') = ''""")
    op.execute(f"""update settings set value = jsonb_set(value, '{{booking_url}}', '"{BOOKING}"')
                   where key = 'salon' and coalesce(value->>'booking_url', '') in ('', '{OLD}')""")
    op.execute(f"""update settings set value = jsonb_set(value, '{{shop_url}}', '"{SHOP}"')
                   where key = 'salon' and coalesce(value->>'shop_url', '') = ''""")


def downgrade() -> None:
    op.execute("update masters set bot_slug = null where slug = 'azamat' and bot_slug = 'master-azamat'")
    op.execute("""update settings set value = jsonb_set(value, '{bot_username}', 'null')
                  where key = 'booking' and value->>'bot_username' = 'salon_nawbet_bot'""")
    op.execute("update settings set value = value - 'shop_url' where key = 'salon'")
    # booking_url stays the salon bot: the personal account is never put back on the site
