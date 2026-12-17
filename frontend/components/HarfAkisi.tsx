"use client";

// Giriş ekranının arka planı: titreşen harf ızgarası ("harf akışı"). React Bits'in Letter Glitch
// bileşeninden esinlenildi; kod projeye özgü yazıldı (kopyalanmadı). Dış paket ya da ağ isteği yoktur.
//
// Renkler temadan okunur: dinlenen harfler --metin, titreşenler --vurgu (yeşil) ve --hata (kırmızı).
// Tema değişince (html[data-tema]) renkler yenilenir. "Hareketi azalt" açıksa tek kare çizilir.

import { useEffect, useRef } from "react";

const HARFLER = "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ0123456789§#&*()-_+=/[]{};:<>.,";
const YAZI = 14; // piksel
const HUCRE_G = YAZI * 1.05;
const HUCRE_Y = YAZI * 1.55;
const DOLULUK = 0.9; // dinlenirken harf gösteren hücre oranı
const TEMEL_SAYDAMLIK = 0.13;
const TITREME = 0.5; // 0: hiç, 1: sürekli
const IMLEC_YARICAP = 140;
const KARE_ARASI_MS = 32; // ~30 kare/sn
const SONME = 0.91; // her karede parlaklık çarpanı (30 kare/sn'de ~0,5 sn'de söner)

type Renk = [number, number, number];

function renkOku(ad: string, yedek: Renk): Renk {
  const deger = getComputedStyle(document.documentElement).getPropertyValue(ad).trim();
  const m = /^#([0-9a-f]{6})$/i.exec(deger);
  if (!m) return yedek;
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export default function HarfAkisi() {
  const tuval = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const c = tuval.current;
    if (!c) return;
    const x = c.getContext("2d");
    if (!x) return;
    const azHareket = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    let g = 0, y = 0, sutun = 0, satir = 0;
    let harf: string[] = [], dolu: boolean[] = [], parlaklik: Float32Array = new Float32Array(0);
    let renkNo: Uint8Array = new Uint8Array(0);
    let temel: Renk = [34, 33, 42];
    let titrek: Renk[] = [[30, 91, 63], [139, 30, 45]];
    const imlec = { x: -1e4, y: -1e4, oncekiX: -1e4, oncekiY: -1e4 };
    let kare = 0;
    let sonKare = -Infinity;
    let baslangic = performance.now();

    const rastgeleHarf = () => HARFLER[(Math.random() * HARFLER.length) | 0];

    function renkleriOku() {
      temel = renkOku("--metin", temel);
      titrek = [renkOku("--vurgu", titrek[0]), renkOku("--hata", titrek[1])];
    }

    function boyutla() {
      const oran = Math.min(window.devicePixelRatio || 1, 2);
      g = c!.clientWidth;
      y = c!.clientHeight;
      c!.width = Math.round(g * oran);
      c!.height = Math.round(y * oran);
      x!.setTransform(oran, 0, 0, oran, 0, 0);
      x!.font = `${YAZI}px ui-monospace, "Cascadia Mono", Consolas, monospace`;
      x!.textBaseline = "middle";
      x!.textAlign = "center";
      sutun = Math.ceil(g / HUCRE_G);
      satir = Math.ceil(y / HUCRE_Y);
      const n = sutun * satir;
      harf = Array.from({ length: n }, rastgeleHarf);
      dolu = Array.from({ length: n }, () => Math.random() < DOLULUK);
      parlaklik = new Float32Array(n);
      renkNo = new Uint8Array(n);
    }

    function isikla(i: number, guc: number) {
      if (guc > parlaklik[i]) {
        parlaklik[i] = guc;
        renkNo[i] = (Math.random() * titrek.length) | 0;
        harf[i] = rastgeleHarf();
      }
    }

    function ciz(zaman: number) {
      // Arka plan için saniyede ~30 kare yeter; büyük ekranda işlemciyi yarı yarıya rahatlatır
      if (!azHareket && zaman - sonKare < KARE_ARASI_MS) {
        kare = requestAnimationFrame(ciz);
        return;
      }
      sonKare = zaman;
      const t = (zaman - baslangic) / 1000;
      const n = sutun * satir;
      x!.clearRect(0, 0, g, y);

      // Rastgele titremeler; açılışta ilk saniye daha yoğun
      const giris = Math.max(0, 1 - t);
      const adet = Math.round(n * (0.003 * TITREME + giris * 0.03));
      for (let k = 0; k < adet; k++) isikla((Math.random() * n) | 0, 0.6 + Math.random() * 0.4);

      // İmleç çevresi: yaklaştıkça parlar, hareket ettikçe iz bırakır
      const hareket = Math.hypot(imlec.x - imlec.oncekiX, imlec.y - imlec.oncekiY);
      if (imlec.x > -1e3) {
        const s0 = Math.max(0, Math.floor((imlec.x - IMLEC_YARICAP) / HUCRE_G));
        const s1 = Math.min(sutun - 1, Math.ceil((imlec.x + IMLEC_YARICAP) / HUCRE_G));
        const r0 = Math.max(0, Math.floor((imlec.y - IMLEC_YARICAP) / HUCRE_Y));
        const r1 = Math.min(satir - 1, Math.ceil((imlec.y + IMLEC_YARICAP) / HUCRE_Y));
        for (let r = r0; r <= r1; r++) {
          for (let s = s0; s <= s1; s++) {
            const d = Math.hypot((s + 0.5) * HUCRE_G - imlec.x, (r + 0.5) * HUCRE_Y - imlec.y);
            if (d > IMLEC_YARICAP) continue;
            const yakinlik = 1 - d / IMLEC_YARICAP;
            if (Math.random() < 0.08 + Math.min(hareket, 40) / 250) isikla(r * sutun + s, yakinlik);
          }
        }
      }
      imlec.oncekiX = imlec.x;
      imlec.oncekiY = imlec.y;

      for (let r = 0; r < satir; r++) {
        for (let s = 0; s < sutun; s++) {
          const i = r * sutun + s;
          const p = parlaklik[i];
          if (!dolu[i] && p < 0.05) continue;
          const px = (s + 0.5) * HUCRE_G;
          const py = (r + 0.5) * HUCRE_Y;
          // Yumuşak ışık dalgası harflerin üstünden geçer
          const dalga = 0.5 + 0.5 * Math.sin(px * 0.006 + py * 0.004 - t * 0.6);
          const dinlenen = TEMEL_SAYDAMLIK * (0.7 + 0.6 * dalga);
          if (p > 0.05) {
            const [rr, gg, bb] = titrek[renkNo[i]];
            x!.fillStyle = `rgba(${rr},${gg},${bb},${Math.max(dinlenen, p * 0.85)})`;
            if (Math.random() < 0.15) harf[i] = rastgeleHarf();
          } else {
            x!.fillStyle = `rgba(${temel[0]},${temel[1]},${temel[2]},${dinlenen})`;
          }
          x!.fillText(harf[i], px, py);
          parlaklik[i] = p * SONME;
        }
      }
      if (!azHareket) kare = requestAnimationFrame(ciz);
    }

    function fare(o: PointerEvent) {
      const k = c!.getBoundingClientRect();
      imlec.x = o.clientX - k.left;
      imlec.y = o.clientY - k.top;
    }
    function ayril() { imlec.x = imlec.y = imlec.oncekiX = imlec.oncekiY = -1e4; }
    // Kartın dışına tıklanınca birkaç satır boyunca yırtılma
    function tikla(o: PointerEvent) {
      if ((o.target as Element).closest?.(".giris-cerceve")) return;
      const r = Math.floor((o.clientY - c!.getBoundingClientRect().top) / HUCRE_Y);
      for (let rr = Math.max(0, r - 1); rr <= Math.min(satir - 1, r + 1); rr++) {
        for (let s = 0; s < sutun; s++) if (Math.random() < 0.7) isikla(rr * sutun + s, 0.7 + Math.random() * 0.3);
      }
    }

    renkleriOku();
    boyutla();
    const izleyici = new MutationObserver(renkleriOku);
    izleyici.observe(document.documentElement, { attributes: true, attributeFilter: ["data-tema"] });
    const boyutIzleyici = new ResizeObserver(() => { boyutla(); if (azHareket) ciz(performance.now()); });
    boyutIzleyici.observe(c);
    if (azHareket) baslangic -= 5000; // açılış titremesi olmadan tek kare
    kare = requestAnimationFrame(ciz);
    if (!azHareket) {
      window.addEventListener("pointermove", fare);
      window.addEventListener("pointerdown", tikla);
      document.documentElement.addEventListener("pointerleave", ayril);
    }
    return () => {
      cancelAnimationFrame(kare);
      izleyici.disconnect();
      boyutIzleyici.disconnect();
      window.removeEventListener("pointermove", fare);
      window.removeEventListener("pointerdown", tikla);
      document.documentElement.removeEventListener("pointerleave", ayril);
    };
  }, []);

  return <canvas ref={tuval} className="harf-akisi" aria-hidden="true" />;
}
