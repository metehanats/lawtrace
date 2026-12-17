"use client";

// Belge işleme işçisinin durumu. İşçi çalışmıyorken bekleyen görev varsa her sayfanın üstünde uyarı çıkar:
// yüklenen belgeler işlenmez, analiz başlamaz. Durum 30 saniyede bir, sayfa görünürken sorulur.

import { useEffect, useState } from "react";
import { api, SistemDurumu } from "@/lib/api";

const ARALIK_MS = 30_000;

export function useSistemDurumu(): SistemDurumu | null {
  const [durum, setDurum] = useState<SistemDurumu | null>(null);
  useEffect(() => {
    let iptal = false;
    const sor = () => {
      if (document.visibilityState !== "visible") return;
      api<SistemDurumu>("/sistem/durum").then((d) => !iptal && setDurum(d)).catch(() => {
        // Oturum ya da sunucu hatası başka yerde gösterilir; bu uyarı sessizce kaybolur
      });
    };
    sor();
    const zamanlayici = setInterval(sor, ARALIK_MS);
    document.addEventListener("visibilitychange", sor);
    return () => {
      iptal = true;
      clearInterval(zamanlayici);
      document.removeEventListener("visibilitychange", sor);
    };
  }, []);
  return durum;
}

export default function IsciUyarisi({ yonetici }: { yonetici: boolean }) {
  const durum = useSistemDurumu();
  if (!durum || durum.islenmeyen_gorev === 0) return null;
  return (
    <div className="bildirim uyari" role="alert">
      <strong>Belge işleme durmuş görünüyor.</strong> {durum.islenmeyen_gorev} görev bekliyor; yüklenen belgeler
      işlenmeyecek ve analiz başlamayacak.{" "}
      {yonetici
        ? <>Belge işleme işçisini başlatın (<code>calistir\isci.ps1</code> ya da <code>calistir\baslat.ps1</code>).</>
        : "Uygulamayı çalıştıran kişiye haber verin."}
    </div>
  );
}
