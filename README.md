# LawTrace (Hukuk Dava Analizi MVP)

> Her bulgunun izi belgesinde.

Not: Proje klasörü (`AvukatDosyaTakip`), veri klasörü (`AvukatDosyaTakipVeri`) ve zamanlanmış
görev adı (`AvukatDosyaTakip Yedek`) kurulu düzeni bozmamak için eski adlarıyla kalır.

Türkiye'deki küçük hukuk büroları için, dava dosyalarındaki belgeleri inceleyen,
bulguları kaynak sayfa ve alıntılarıyla gösteren ve avukatın onayına açan bir çalışma ortamı.

## Temel ilkeler

- Her yapay zekâ bulgusu bir kaynak alıntıya (belge + sayfa + metin) bağlıdır. Kaynaksız bulgu kaydedilmez.
- Bulgular varsayılan olarak "otomatik" işaretlenir; avukat onayı olmadan kesin gerçek gibi sunulmaz.
- Müvekkil verisi şifreli saklanır, her erişim denetim kaydına yazılır.
- Gerçek müvekkil verisi geliştirme ve test ortamında kullanılmaz; yalnızca sentetik veri.

## Klasör yapısı

| Klasör | İçerik |
|---|---|
| `db/` | PostgreSQL şeması ve migrasyonlar |
| `app/` | FastAPI uygulaması (modüler monolit) |
| `tests/sentetik_veri/` | Gerçek olmayan örnek dava dosyaları ve beklenen sonuçlar |
| `araclar/` | Demo verisi, ölçüm betikleri, arayüz testi sunucusu |
| `calistir/` | Windows için başlatma ve yedek görevi betikleri |
| `frontend/` | Next.js arayüzü ve Playwright arayüz testleri |

## Teknoloji yığını (önerilen)

- Backend: Python, FastAPI
- Veritabanı: PostgreSQL 15+
- Dosya depolama: Şifreli, S3 uyumlu nesne depolama (Türkiye veya AB bölgesi)
- İş kuyruğu: Redis tabanlı (Celery veya RQ)
- Arayüz: React (Next.js), mobil uyumlu web

## Durum

- [x] Klasör iskeleti
- [x] İlk veri modeli ve SQL şeması (`db/schema.sql`)
- [x] Migrasyon aracı: Alembic (yerel PostgreSQL 18 üzerinde uygulandı)
- [x] Belge yükleme, metin çıkarma, OCR (Tesseract, Türkçe) ve işçi süreci
- [x] Belge listeleme/görüntüleme, denetim kaydı (erişim reddi dahil)
- [x] Kimlik doğrulama (parola + oturum çerezi, hesap kilidi)
- [x] Arayüz (Next.js): giriş, dava dosyaları, belge yükleme ve görüntüleme
- [x] Müvekkil ve dava oluşturma, dosya erişimi yönetimi, müvekkil bilgisinin şifrelenmesi
- [x] Kaynaklı analiz (ilk sürüm): tarih, tutar, kişi, kurum; yerel model (Ollama); özel nitelikli veri onay kapısı; avukat onayı/reddi
- [x] Belgeler arası çelişki, zaman çizelgesi, iddia–delil haritası
- [x] Bulgu düzeltme ve avukatın etiket seçmesi; müvekkil, dava ve kullanıcı düzenleme; kapalı dosya salt okunur
- [x] Yönetim ekranları, denetim kaydı ekranı, şifreli ve doğrulanan otomatik yedek
- [x] Arayüz testleri (Playwright, Microsoft Edge)
- [x] Dilekçe bölümleme yerel modelle: iddialar ve delil kalemleri kaynakla doğrulanır, sayfa sonunda bölünen iddia birleşir; model yoksa kurallar
- [x] Delil türü (dosyada, eksik, dış kaynak, belge dışı) ve değer etiketleri (çelişki tespiti için) iyileştirildi
- [x] Tek komutla başlatma, işçi durumu göstergesi, yedekten güvenli geri yükleme

## Kurulum

Python paketleri, testleri geçen sürümlere kilitlidir (`requirements.lock`):

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock
cd frontend; npm ci
```

## Çalıştırma

Gizli değerler dosyalarda değil, kullanıcı ortam değişkenlerinde tutulur: `DATABASE_URL`, `MUVEKKIL_ANAHTARI`
(şifreleme anahtarı) ve testler için `AVUKAT_PG_SUPERPW`.

Tek komutla (PowerShell, proje kökünde): veritabanını, API'yi, belge işleme işçisini ve arayüzü başlatır,
zaten çalışana dokunmaz, hazır olunca tarayıcıyı açar. `-Durdur` hepsini kapatır.

```powershell
.\calistir\baslat.ps1
.\calistir\baslat.ps1 -Durdur
```

İşçi çalışmıyorken bekleyen iş varsa arayüz her sayfada uyarır; yönetim sayfasında işçinin durumu görünür.
Parçaları ayrı ayrı başlatmak için:

```powershell
.\db\db-baslat.ps1        # veritabanı
.\calistir\api.ps1        # API (ayrı terminal)
.\calistir\isci.ps1       # belge işleme işçisi (ayrı terminal)
.\calistir\arayuz.ps1     # arayüz: http://localhost:3000 (ayrı terminal)
```

## Yedekten geri yükleme

Yedekler her gün 18:30'da alınır ve tam doğrulanır (`calistir\yedek-gorevi.ps1`). Geri yükleme **canlı verinin
üzerine yazmaz**: yedek yeni bir veritabanına ve yeni bir belge klasörüne açılır, her belge çözülüp özeti
karşılaştırılır. Şifreleme anahtarı (`MUVEKKIL_ANAHTARI`) ve `AVUKAT_PG_SUPERPW` gerekir.

```powershell
.venv\Scripts\python.exe -m app.yedek liste
.venv\Scripts\python.exe -m app.yedek geri-yukle <yedek klasörü>
```

Komut, yeni veritabanının adını ve belge klasörünü yazar. Bu yedeğe geçmek için uygulamayı durdurun,
`DATABASE_URL`'deki veritabanı adını ve `DEPOLAMA_KOKU`'nu bu değerlere çevirip yeniden başlatın. Geri almak
için değişkenleri eski değerlerine döndürmek yeter; eski veri olduğu gibi durur.
