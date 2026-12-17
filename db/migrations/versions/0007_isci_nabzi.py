"""İşçi nabzı: belge işleme işçisinin çalıştığını gösteren kayıt.

- isci_nabzi: her işçi (aldığı görev türleriyle tanınır) çalıştığı sürece kısa aralıklarla son_nabiz
  alanını günceller. Nabız eskiyse işçi çalışmıyordur; bekleyen görev varsa arayüz bunu bildirir.
  Büroya bağlı değildir: işçi bilgisayar düzeyinde bir süreçtir.

Revision ID: 0007
Revises: 0006
"""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE isci_nabzi (
            adimlar     TEXT PRIMARY KEY,
            baslangic   TIMESTAMPTZ NOT NULL DEFAULT now(),
            son_nabiz   TIMESTAMPTZ NOT NULL DEFAULT now(),
            pid         INTEGER
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE isci_nabzi")
