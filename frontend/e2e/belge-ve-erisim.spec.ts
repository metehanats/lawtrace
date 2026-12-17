import { expect, Page, test } from "@playwright/test";
import { girisVeListe, HESAP } from "./ortak";

// Kapsam boşlukları: OCR uyarılı belge, Düzelt (D), erişim verme/kaldırma, yanlış çelişki gerilemesi.
// Erişim testi stajyerin erişimini kaldırarak biter; giris-ve-roller.spec.ts stajyerin 2026/0312'yi
// görmediğini varsayar.

const sekme = (page: Page, ad: RegExp) =>
  page.getByRole("navigation", { name: "Dava bölümleri" }).getByRole("link", { name: ad }).click();

async function incelenmemis(page: Page): Promise<number> {
  const metin = await page.getByText(/\d+ incelenmemiş · \d+ bulgu/).textContent();
  return Number(metin!.match(/(\d+) incelenmemiş/)![1]);
}

test("düşük güvenli OCR sayfası 'aslıyla karşılaştırın' uyarısı ve güven yüzdesiyle görünür", async ({ page }) => {
  await girisVeListe(page, HESAP.avukat);
  await page.getByRole("link", { name: "2025/1487" }).click();
  await sekme(page, /Belgeler/);
  await page.getByRole("link", { name: /faks/i }).first().click();
  await expect(page.getByRole("heading", { name: "Sayfalar" })).toBeVisible();
  await expect(page.getByText(/aslıyla karşılaştırın/).first()).toBeVisible();
  await expect(page.getByText(/OCR %\d+/).first()).toBeVisible();
});

test("avukat bulguyu D ile düzeltir; ilk okunan değer saklanır", async ({ page }) => {
  await girisVeListe(page, HESAP.avukat);
  await page.getByRole("link", { name: "2025/1487" }).click();
  await sekme(page, /Bulgular/);
  await page.getByRole("button", { name: /İncelemeye başla|Kaynaklarıyla gözden geçir/ }).click();
  const once = await incelenmemis(page);

  // Seçili bulgu bir tarih; geçerli başka bir tarihle düzeltilir
  await page.keyboard.press("d");
  const alan = page.getByLabel("Doğru değer");
  await expect(alan).toBeVisible();
  await alan.fill("05.11.2024");
  await alan.press("Enter");
  await expect(page.getByText(/Düzeltildi: .+ → 05\.11\.2024/)).toBeVisible();
  await expect.poll(() => incelenmemis(page)).toBe(once - 1);

  await page.getByLabel("Gösterilecek bulgular").selectOption("hepsi");
  await page.getByRole("button", { name: /^05\.11\.2024/ }).click();
  await expect(page.getByText(/ilk okunan değer/)).toBeVisible();
});

test("epikrizdeki yatış ve taburcu tarihleri çelişki sayılmaz", async ({ page }) => {
  await girisVeListe(page, HESAP.avukat);
  await page.getByRole("link", { name: "2025/1487" }).click();
  await sekme(page, /Çelişkiler/);
  await expect(page.getByText(/Belgeler arası çelişkiler|Belgeler arasında çelişki bulunmadı/).first()).toBeVisible();
  await expect(page.getByText(/taburcu tarihi/)).toHaveCount(0);
});

test("sorumlu stajyere erişim verir, stajyer dosyayı görür; erişim kaldırılınca görmez", async ({ page, browser }) => {
  await girisVeListe(page, HESAP.avukat);
  await page.getByRole("link", { name: "2026/0312" }).click();
  await sekme(page, /Erişim/);
  await page.getByLabel("Erişim verilecek kişi").selectOption({ label: "Stj. Av. Kerem Stajyer (Stajyer)" });
  await page.getByLabel("Erişim rolü", { exact: true }).selectOption({ label: "İnceleyen" });
  await page.getByRole("button", { name: "Erişim ver" }).click();
  const satir = page.getByRole("row").filter({ hasText: "Kerem Stajyer" });
  await expect(satir).toBeVisible();

  const baglam = await browser.newContext();
  const stajyer = await baglam.newPage();
  await girisVeListe(stajyer, HESAP.stajyer);
  await expect(stajyer.getByRole("link", { name: "2026/0312" })).toBeVisible();

  page.once("dialog", (d) => d.accept());
  await satir.getByRole("button", { name: "Kaldır" }).click();
  await expect(satir).toHaveCount(0);
  await stajyer.reload();
  await expect(stajyer.getByRole("heading", { name: "Dava dosyaları" })).toBeVisible();
  await expect(stajyer.getByRole("link", { name: "2026/0312" })).toHaveCount(0);
  await baglam.close();
});
