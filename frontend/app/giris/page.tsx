"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { FormEvent, KeyboardEvent, Suspense, useState } from "react";
import HarfAkisi from "@/components/HarfAkisi";
import HosGeldiniz, { EN_AZ_SURE_MS, Karsilama, karsilamaKaydet } from "@/components/HosGeldiniz";
import { Simge } from "@/components/Simgeler";
import { ApiHatasi, jsonGonder, Kullanici } from "@/lib/api";

const ILKELER: [string, string][] = [
  ["Kaynaklı bulgu", "Her tarih, tutar ve ad; belgesi, sayfası ve cümlesiyle gösterilir."],
  ["Yerel analiz", "Belgeler bu bilgisayardaki modelle okunur, dışarı gönderilmez."],
  ["Denetim kaydı", "Her görüntüleme ve her karar kayda geçer."],
];

function GirisFormu() {
  const router = useRouter();
  const parametreler = useSearchParams();
  const [ePosta, setEPosta] = useState("");
  const [parola, setParola] = useState("");
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [karsilama, setKarsilama] = useState<Karsilama | null>(null);
  const [parolaGorunur, setParolaGorunur] = useState(false);
  const [capsAcik, setCapsAcik] = useState(false);

  async function gonder(olay: FormEvent) {
    olay.preventDefault();
    setHata(null);
    setParolaGorunur(false); // açık bırakılan parola giriş/hata ekranında görünmesin
    setGonderiliyor(true);
    try {
      const { kullanici } = await jsonGonder<{ kullanici: Kullanici }>("/oturum/giris", { e_posta: ePosta, parola });
      // Karşılama: rol simgesi dönerken hedef sayfa yüklenir (korumalı sayfa aynı ekranı sürdürür)
      const k = { rol: kullanici.rol, ad: kullanici.ad_soyad };
      karsilamaKaydet(k);
      setKarsilama(k);
      await new Promise((r) => setTimeout(r, EN_AZ_SURE_MS));
      // Yalnızca site içi dönüş adreslerine izin verilir (açık yönlendirmeyi önler)
      const donus = parametreler.get("donus");
      router.replace(donus && donus.startsWith("/") && !donus.startsWith("//") ? donus : "/davalar");
    } catch (h) {
      setHata(h instanceof ApiHatasi ? h.message : "Sunucuya ulaşılamadı.");
      setParola("");
    } finally {
      setGonderiliyor(false);
    }
  }

  if (karsilama) return <HosGeldiniz {...karsilama} />;

  // Caps Lock durumu yalnızca tuş olaylarında okunabilir; parola kutusunda her tuşta güncellenir
  const capsKontrol = (o: KeyboardEvent<HTMLInputElement>) => setCapsAcik(o.getModifierState("CapsLock"));

  return (
    <main className="giris-sayfa">
      <HarfAkisi />
      <div className="giris-cerceve">
        <section className="giris-tanitim" aria-label="LawTrace hakkında">
          <div className="giris-marka">
            <Simge ad="marka" boyut={34} />
            <span className="marka-ad">Law<span>Trace</span></span>
          </div>
          <p className="giris-slogan">Her bulgunun izi belgesinde.</p>
          <ul className="giris-ilkeler">
            {ILKELER.map(([baslik, aciklama]) => (
              <li key={baslik}>
                <Simge ad="onayla" boyut={18} />
                <div>
                  <strong>{baslik}</strong>
                  <span>{aciklama}</span>
                </div>
              </li>
            ))}
          </ul>
        </section>

        <form className="giris-kart" onSubmit={gonder}>
          <h1>Giriş yap</h1>
          <p className="alt-baslik">Büronuzun size verdiği e-posta ve parolayla girin.</p>
          {hata && (
            <div className="bildirim hata" role="alert">
              {hata}
            </div>
          )}
          {!hata && parametreler.get("kilit") === "1" && (
            <div className="bildirim uyari" role="alert">
              Çok sayıda hatalı parola denemesi nedeniyle hesabınız geçici olarak kilitlendi ve tüm oturumlarınız
              kapatıldı. Bir süre sonra yeniden deneyin ya da büro yöneticinizden kilidi açmasını isteyin.
            </div>
          )}
          <label htmlFor="e_posta">E-posta</label>
          <input
            id="e_posta"
            type="email"
            autoComplete="username"
            required
            value={ePosta}
            onChange={(o) => setEPosta(o.target.value)}
          />
          <label htmlFor="parola">Parola</label>
          <div className="parola-kutusu">
            <input
              id="parola"
              type={parolaGorunur ? "text" : "password"}
              autoComplete="current-password"
              required
              value={parola}
              onChange={(o) => setParola(o.target.value)}
              onKeyDown={capsKontrol}
              onKeyUp={capsKontrol}
              onBlur={() => setCapsAcik(false)}
              aria-describedby={capsAcik ? "caps-uyari" : undefined}
            />
            <button
              type="button"
              className="parola-goz"
              onClick={() => setParolaGorunur((g) => !g)}
              aria-label={parolaGorunur ? "Parolayı gizle" : "Parolayı göster"}
              aria-pressed={parolaGorunur}
              title={parolaGorunur ? "Parolayı gizle" : "Parolayı göster"}
            >
              <Simge ad={parolaGorunur ? "parolaGizle" : "parolaGoster"} boyut={18} />
            </button>
          </div>
          {capsAcik && (
            <p id="caps-uyari" className="caps-uyari" role="status">Caps Lock açık.</p>
          )}
          <button type="submit" className="giris-dugme" disabled={gonderiliyor}>
            {gonderiliyor ? "Giriş yapılıyor…" : "Giriş yap"}
          </button>
          <p className="giris-not">
            Parolanızı unuttuysanız büro yöneticinizden geçici parola isteyin.
          </p>
          <p className="giris-gizlilik">
            Belgeler bu bilgisayardan çıkmaz · her erişim kayda geçer.
          </p>
        </form>
      </div>
    </main>
  );
}

export default function GirisSayfasi() {
  return (
    <Suspense>
      <GirisFormu />
    </Suspense>
  );
}
