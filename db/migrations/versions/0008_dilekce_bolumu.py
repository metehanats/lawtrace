"""Dilekçe bölümü: modelin dilekçeden ayırdığı iddialar ve delil kalemleri.

- Analiz sırasında, dilekçeye benzeyen belgeler için yerel model iddiaları ve delil kalemlerini
  ayırır (app/analiz/dilekce_model.py). Her parça sayfada bulunmuş bir karakter aralığıdır:
  {"sayfa_no", "bas", "bit", "metin"}. Kaynakta bulunamayan parça kaydedilmez.
- İddia haritası bu kaydı kullanır; kayıt yoksa kural tabanlı bölümlemeye düşer. Böylece harita
  ekranı modeli beklemez.
- Belge silinince kayıt da silinir. Belge yeniden analiz edilince kayıt yenilenir.

Revision ID: 0008
Revises: 0007
"""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE dilekce_bolumu (
            belge_id                UUID PRIMARY KEY REFERENCES belge(id) ON DELETE CASCADE,
            analiz_calistirmasi_id  UUID REFERENCES analiz_calistirmasi(id) ON DELETE SET NULL,
            model_saglayici         TEXT NOT NULL,
            model_adi               TEXT NOT NULL,
            istem_surumu            TEXT NOT NULL,
            iddialar                JSONB NOT NULL,
            deliller                JSONB NOT NULL,
            reddedilen              JSONB NOT NULL DEFAULT '[]',
            olusturma               TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE dilekce_bolumu")
