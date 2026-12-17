"""Sistem durumu: belge işleme işçisi çalışıyor mu, kullanıcının bürosunda bekleyen görev var mı.

Arayüz bunu düzenli aralıkla sorar; bu yüzden denetim kaydına yazılmaz (yalnızca sayı döner,
belge ya da müvekkil bilgisi dönmez). İşçi büroya bağlı değildir; bekleyen görevler büroya göre sayılır.
"""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import Connection, text

from app import ayarlar
from app.db import baglanti
from app.kimlik.api import gecerli_kullanici

router = APIRouter(prefix="/sistem", tags=["sistem"])


def isci_durumu(conn: Connection, buro_id: UUID) -> dict:
    nabizlar = conn.execute(text(
        "SELECT adimlar, son_nabiz, extract(epoch FROM now() - son_nabiz) AS yas FROM isci_nabzi"
    )).all()
    canli = [n for n in nabizlar if n.yas <= ayarlar.ISCI_NABIZ_ESIGI_SANIYE]
    kapsanan = {adim for n in canli for adim in n.adimlar.split(",")}
    bekleyen = dict(conn.execute(text(
        "SELECT g.adim, count(*) FROM isleme_gorevi g JOIN belge b ON b.id = g.belge_id "
        "WHERE b.buro_id = :b AND g.durum IN ('bekliyor', 'calisiyor') GROUP BY g.adim"
    ), {"b": buro_id}).all())
    islenmeyen = sum(sayi for adim, sayi in bekleyen.items() if adim not in kapsanan)
    return {
        "isci_calisiyor": bool(canli),
        "son_nabiz": max((n.son_nabiz for n in nabizlar), default=None),
        "bekleyen_gorev": sum(bekleyen.values()),
        # Çalışan hiçbir işçinin almadığı türden bekleyen görev: bunlar işlenmeyecek
        "islenmeyen_gorev": islenmeyen,
    }


@router.get("/durum")
def durum(kullanici_id: UUID = Depends(gecerli_kullanici), conn: Connection = Depends(baglanti)):
    buro_id = conn.execute(text("SELECT buro_id FROM kullanici WHERE id = :k"), {"k": kullanici_id}).scalar_one()
    return isci_durumu(conn, buro_id)
