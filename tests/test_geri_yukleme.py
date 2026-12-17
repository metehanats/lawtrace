"""Yedekten geri yükleme: yedek YENİ bir veritabanına ve belge klasörüne açılır, canlıya dokunulmaz.

Başarı yolu kendi içinde tutarlı kurulur: geçici bir kaynak veritabanına migrasyonlar uygulanır, test
anahtarıyla şifreli sentetik bir belge yüklenir, yedeği alınır ve geri yüklenip doğrulanır. Gerçek
pg_dump/pg_restore çalışır; veritabanı oluşturmak için AVUKAT_PG_SUPERPW gerekir. Veriler sentetiktir.
"""

import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

import psycopg
import pytest
from sqlalchemy import create_engine, make_url, text

import app.yedek as yedek_mod
from app import ayarlar
from app.belge.depolama import SifreliDepolama, YerelDepolama
from app.belge.yukleme import belge_yukle
from app.yedek import YedekHatasi, geri_yukle, yedek_al

KOK = Path(__file__).resolve().parents[1]
pytestmark = [
    pytest.mark.skipif(shutil.which(ayarlar.pg_araci("pg_dump")) is None, reason="pg_dump yok"),
    pytest.mark.skipif(not os.environ.get("AVUKAT_PG_SUPERPW"), reason="AVUKAT_PG_SUPERPW yok"),
]


def _yonetici():
    u = make_url(ayarlar.veritabani_url())
    return dict(host=u.host or "localhost", port=u.port or 5432, user="postgres",
                password=os.environ["AVUKAT_PG_SUPERPW"])


def _db_var(ad: str) -> bool:
    with psycopg.connect(dbname="postgres", autocommit=True, **_yonetici()) as c:
        return c.execute("SELECT 1 FROM pg_database WHERE datname = %s", (ad,)).fetchone() is not None


def _db_sil(ad: str) -> None:
    with psycopg.connect(dbname="postgres", autocommit=True, **_yonetici()) as c:
        c.execute(f'DROP DATABASE IF EXISTS "{ad}" WITH (FORCE)')


@pytest.fixture
def kaynak(tmp_path):
    """Migrasyonları uygulanmış, bir sentetik belgesi olan geçici kaynak veritabanı ve belge klasörü."""
    u = make_url(ayarlar.veritabani_url())
    ad = f"geri_yukleme_kaynak_{secrets.token_hex(4)}"
    with psycopg.connect(dbname="postgres", autocommit=True, **_yonetici()) as c:
        c.execute(f'CREATE DATABASE "{ad}" OWNER "{u.username}"')
    url = u.set(database=ad).render_as_string(hide_password=False)
    try:
        subprocess.run([sys.executable, "-m", "alembic", "-c", "db/alembic.ini", "upgrade", "head"], cwd=KOK,
                       env={**os.environ, "DATABASE_URL": url}, check=True, capture_output=True)
        depolama_kok = tmp_path / "kaynak-depolama"
        motor = create_engine(url)
        with motor.begin() as conn:
            ekle = lambda sql, **p: conn.execute(text(sql + " RETURNING id"), p).scalar_one()  # noqa: E731
            buro = ekle("INSERT INTO buro (ad) VALUES ('Geri Yükleme Bürosu')")
            k = ekle("INSERT INTO kullanici (buro_id, ad_soyad, e_posta, rol) VALUES (:b, 'Av. Test', 'gy@ornek.test', "
                     "'avukat')", b=buro)
            m = ekle("INSERT INTO muvekkil (buro_id, tur, ad_unvan) VALUES (:b, 'gercek_kisi', 'Sentetik')", b=buro)
            d = ekle("INSERT INTO dava_dosyasi (buro_id, muvekkil_id, dosya_no, baslik, olusturan_kullanici_id) "
                     "VALUES (:b, :m, '2026/GY', 'Sentetik', :k)", b=buro, m=m, k=k)
            conn.execute(text("INSERT INTO dosya_erisim (dava_dosyasi_id, kullanici_id, rol) VALUES (:d, :k, 'sorumlu')"),
                         {"d": d, "k": k})
            belge_yukle(conn, SifreliDepolama(YerelDepolama(depolama_kok)), dava_id=d, kullanici_id=k,
                        orijinal_ad="dilekce.pdf", veri=b"%PDF-1.4 sentetik geri yukleme belgesi")
        motor.dispose()
        yield url, depolama_kok
    finally:
        _db_sil(ad)


def test_yedek_yeni_veritabanina_acilir_dogrulanir_canliya_dokunulmaz(tmp_path, kaynak):
    url, depolama_kok = kaynak
    yol = yedek_al(tmp_path / "yedekler", depolama_kok=depolama_kok, db_url=url)
    hedef_db = f"geri_yukleme_hedef_{secrets.token_hex(4)}"
    hedef_klasor = tmp_path / "geri-depolama"
    try:
        g = geri_yukle(yol, db_url=url, yonetici_parolasi=os.environ["AVUKAT_PG_SUPERPW"], hedef_db=hedef_db,
                       depolama_hedef=hedef_klasor)
        assert g.dogrulama.tamam and g.dogrulama.dogrulanan_belge == 1
        assert g.veritabani == hedef_db and g.depolama == hedef_klasor
        u = make_url(url)
        with psycopg.connect(dbname=hedef_db, **_yonetici()) as c:
            assert c.execute("SELECT dosya_no FROM dava_dosyasi").fetchone()[0] == "2026/GY"
            # Nesnelerin sahibi uygulamanın kullanıcısı (uygulama geri yüklenen veritabanıyla çalışabilsin)
            sahipler = {r[0] for r in c.execute("SELECT tableowner FROM pg_tables WHERE schemaname = 'public'")}
            assert sahipler == {u.username}
        # Belge dosyası yeni klasörde ve uygulama onu çözebiliyor
        with psycopg.connect(dbname=hedef_db, **_yonetici()) as c:
            anahtar = c.execute("SELECT depolama_anahtari FROM belge").fetchone()[0]
        assert SifreliDepolama(YerelDepolama(hedef_klasor)).oku(anahtar) == b"%PDF-1.4 sentetik geri yukleme belgesi"
        # Aynı hedefe ikinci kez açılmaz; canlı veritabanının adına hiç açılmaz
        with pytest.raises(YedekHatasi, match="zaten var|boş değil"):
            geri_yukle(yol, db_url=url, yonetici_parolasi=os.environ["AVUKAT_PG_SUPERPW"], hedef_db=hedef_db,
                       depolama_hedef=tmp_path / "baska")
        with pytest.raises(YedekHatasi, match="canlı veritabanıyla aynı"):
            geri_yukle(yol, db_url=url, yonetici_parolasi=os.environ["AVUKAT_PG_SUPERPW"],
                       hedef_db=make_url(url).database, depolama_hedef=tmp_path / "baska2")
    finally:
        _db_sil(hedef_db)


def test_bozuk_yedek_hic_acilmaz(tmp_path, kaynak):
    url, depolama_kok = kaynak
    yol = yedek_al(tmp_path / "yedekler", depolama_kok=depolama_kok, db_url=url)
    (yol / "fazla.txt").write_text("x")                     # manifestte olmayan dosya
    hedef_db = f"geri_yukleme_hedef_{secrets.token_hex(4)}"
    with pytest.raises(YedekHatasi, match="Yedek doğrulanamadı"):
        geri_yukle(yol, db_url=url, yonetici_parolasi=os.environ["AVUKAT_PG_SUPERPW"], hedef_db=hedef_db,
                   depolama_hedef=tmp_path / "geri-depolama")
    assert not _db_var(hedef_db)


def test_geri_yuklenen_veri_dogrulanamazsa_veritabani_ve_klasor_silinir(tmp_path, kaynak, monkeypatch):
    url, depolama_kok = kaynak
    yol = yedek_al(tmp_path / "yedekler", depolama_kok=depolama_kok, db_url=url)
    # Veritabanı açılıp belgeler kopyalandıktan SONRA kayıt denetimi başarısız olsun
    monkeypatch.setattr(yedek_mod, "_kayitlari_denetle",
                        lambda c, klasor, sonuc: sonuc.sorunlar.append("Belge çözülemedi: x"))
    hedef_db = f"geri_yukleme_hedef_{secrets.token_hex(4)}"
    with pytest.raises(YedekHatasi, match="Geri yüklenen veri doğrulanamadı"):
        geri_yukle(yol, db_url=url, yonetici_parolasi=os.environ["AVUKAT_PG_SUPERPW"], hedef_db=hedef_db,
                   depolama_hedef=tmp_path / "geri-depolama")
    assert not _db_var(hedef_db)
    assert not (tmp_path / "geri-depolama").exists()
