# MHRS Projesi – Modül 1 Sunum ve Özet İstatistik Raporu

> **Kısa Özet:** Gerçek hasta verisi kullanmadan, **KVKK uyumlu**, ilişkisel ve yapay zeka modellerini doğrudan besleyebilen sentetik hastane veri altyapısı (3 Çekirdek + 3 Bonus görevin tamamı).

---

## 1. Bu Proje Ne İşe Yarar?

Yapay zeka destekli randevu otomasyon sisteminin ihtiyaç duyduğu KVKK uyumlu, gerçekçi ve ilişkisel yapay hastane verilerini üretmek.

- **Neden sentetik veri?** Gerçek sağlık verileri KVKK kapsamında yüksek korumaya tabidir; geliştirme ve model eğitimi aşamalarında anonim kimlik (`H00001`, ...) kullanan gerçekçi sentetik veriler güvenli bir test ortamı sağlar.
- **Hangi sistemleri besler?**
  - **Modül 2 (AI Triyaj):** Hastanın yazdığı doğal dil şikayetini doğru polikliniğe yönlendirir; kronik hastalık ve yaş katsayısıyla aciliyet önceliği belirler.
  - **Modül 3 (No-Show Tahmini):** Hastanın geçmiş randevuya gelmeme alışkanlıklarını analiz ederek kaçırılma riski yüksek randevuları önceden tespit eder.
- **Nasıl çalışır?** Ek kütüphane kurulumu gerektirmeden yalnızca Python standart kütüphanesiyle çalışır; `python modul1_calistir.py` komutuyla tüm tabloları, QA doğrulamasını ve bu raporu tek seferde üretir.

## 2. Sistem Mimarisi ve Görev Dağılımı

```mermaid
flowchart LR
    C1["Çekirdek 1<br/>Hasta, Doktor & Randevu"] --> C2["Çekirdek 2<br/>Şikayet & No-Show"]
    C2 --> C3["Çekirdek 3<br/>Poliklinik & Saatler"]
    C3 --> B2["Bonus 2<br/>Kronik Hastalık & Katsayı"]
    B2 --> B1["Bonus 1<br/>Veri Temizleme & 12 QA"]
    B1 --> B3["Bonus 3<br/>Sunum Raporu"]
```

| Görev | Kapsam | Ana Çıktı |
| --- | --- | --- |
| **Çekirdek 1** | Anonim hasta, doktor ve çakışmasız randevu tabloları | `data/hastalar.csv`, `data/doktorlar.csv`, `data/randevular.csv` |
| **Çekirdek 2** | Doğal dil şikayet metinleri ve 24 aylık no-show geçmişi | `data/sikayetler.csv`, `data/hasta_noshow_gecmisi.csv` |
| **Çekirdek 3** | Poliklinik ve doktor çalışma saatleri tablosu | `data/poliklinikler.csv`, `data/doktor_calisma_saatleri.csv` |
| **Bonus 1** | Eksik/hatalı kayıt kontrolü, temizleme ve 12 adımlı QA | `src/modul1_bonus1_qa.py` (12/12 geçti) |
| **Bonus 2** | Yaşa duyarlı kronik hastalık ve aciliyet katsayısı | `hastalar` ve `sikayetler` ek risk sütunları |
| **Bonus 3** | Sunuma hazır özet istatistik raporu (Markdown + JSON) | `modul1_ozet_raporu.md`, `modul1_ozet_istatistikler.json` |

## 3. Öne Çıkan Sayısal Göstergeler (KPI Özeti)

| Gösterge | Değer | Öne Çıkan Detay |
| --- | --- | --- |
| Anonim Hasta | 1.000 | 79 farklı il, doğrudan kimlik bilgisi yok |
| Poliklinik / Doktor | 12 / 24 | 960 aktif hafta içi çalışma slotu |
| Sentetik Randevu | 2.000 | Çakışmasız, hafta içi; iptal oranı %23,2 |
| Doğal Dil Şikayet | 3.000 | 4 kanal, ort. etkin skor 1,68 |
| Kronik Hastalıklı Oran | %44,9 | 449 hasta, ort. katsayı 1,30 |
| 24 Aylık No-Show | %19,1 | Gerçek 'Gelmedi': Yüksek %53,7 vs Düşük %0,0 |

## 4. Hasta Demografisi

| Özellik | Dağılım |
| --- | --- |
| Cinsiyet | Erkek: 515 (%51,5) · Kadın: 485 (%48,5) |
| Yaş Özeti | En küçük 18 · Ortalama 47,08 · Medyan 47,0 · En büyük 90 |
| Saat Tercihi | Sabah: 316 · Öğleden Sonra: 329 · Farketmez: 355 |
| Coğrafi Dağılım | 79/81 il temsil edildi (İstanbul + Ankara + İzmir = %32,2) |

### Yaş Grupları

| Yaş Grubu | Hasta Sayısı | Pay |
| --- | --- | --- |
| 18-29 | 156 | %15,6 |
| 30-44 | 296 | %29,6 |
| 45-64 | 390 | %39,0 |
| 65+ | 158 | %15,8 |

### En Yoğun 10 İl

| İl | Hasta Sayısı | Pay |
| --- | --- | --- |
| İstanbul | 192 | %19,2 |
| Ankara | 84 | %8,4 |
| İzmir | 46 | %4,6 |
| Konya | 36 | %3,6 |
| Bursa | 30 | %3,0 |
| Diyarbakır | 30 | %3,0 |
| Gaziantep | 28 | %2,8 |
| Antalya | 27 | %2,7 |
| Kocaeli | 24 | %2,4 |
| Şanlıurfa | 23 | %2,3 |

> **Sunum Notu:** İl dağılımı Türkiye nüfus ağırlıklarına göre modellendiği için İstanbul, Ankara ve İzmir toplam hastaların %32,2'sini oluşturarak gerçekçi bir profil verir.

## 5. Kronik Hastalık ve Aciliyet Katsayısı (Bonus 2)

| Kronik Hastalık | Hasta Sayısı | Tüm Hastalara Oranı |
| --- | --- | --- |
| Hipertansiyon | 121 | %12,1 |
| Tip 2 Diyabet | 105 | %10,5 |
| Koroner Arter Hastalığı | 85 | %8,5 |
| Astım | 66 | %6,6 |
| Kronik Böbrek Hastalığı | 58 | %5,8 |
| Migren | 55 | %5,5 |
| Hipotiroidi | 48 | %4,8 |
| KOAH | 46 | %4,6 |

| Yaş Grubu | Ortalama Aciliyet Katsayısı (1,00–3,00) |
| --- | --- |
| 18-29 | 1,04 |
| 30-44 | 1,13 |
| 45-64 | 1,31 |
| 65+ | 1,84 |

> **Sunum Notu:** Hastaların %44,9'unda en az bir kronik hastalık bulunuyor; 65+ yaş grubunun aciliyet katsayısı (1,84) genç yetişkinlerden (1,04) belirgin biçimde yüksektir.

## 6. Randevu Analizi

- **Zaman Dilimi Dağılımı:** Sabah 954 (%47,7) · Öğleden Sonra 1.046 (%52,3)
- **Doktor Başına Ortalama Randevu:** 83,3

| Randevu Durumu | Adet | Oran |
| --- | --- | --- |
| Tamamlandı | 641 | %32,0 |
| Gelmedi | 158 | %7,9 |
| İptal Edildi | 464 | %23,2 |
| Onaylandı | 455 | %22,8 |
| Beklemede | 282 | %14,1 |

### Poliklinik Bazlı Randevu Yoğunluğu

| Poliklinik | Randevu Sayısı | Pay |
| --- | --- | --- |
| Kardiyoloji | 190 | %9,5 |
| Nöroloji | 190 | %9,5 |
| Üroloji | 187 | %9,3 |
| Dahiliye | 180 | %9,0 |
| Göğüs Hastalıkları | 180 | %9,0 |
| Gastroenteroloji | 176 | %8,8 |
| Göz Hastalıkları | 173 | %8,7 |
| Dermatoloji | 169 | %8,4 |
| Ortopedi | 161 | %8,1 |
| Psikiyatri | 160 | %8,0 |
| Kulak Burun Boğaz | 159 | %8,0 |
| Kadın Hastalıkları ve Doğum | 75 | %3,8 |

> **Sunum Notu:** Randevuların tamamı hafta içi aktif doktor slotlarına çakışmasız atanır; `İptal Edildi` oranı %23,2 ile gerçekçi bir düzeydedir.

## 7. Şikayet ve AI Triyaj Özeti

- **Toplam Şikayet:** 3.000
- **Ortalama Etkin Aciliyet Skoru:** 1,68 (temel aciliyet seviyesi × hasta aciliyet katsayısı)

| Aciliyet Seviyesi | Şikayet Sayısı | Oran |
| --- | --- | --- |
| Normal | 2.236 | %74,5 |
| Öncelikli | 628 | %20,9 |
| Acil | 136 | %4,5 |

### Başvuru Kanalları

| Kanal | Şikayet Sayısı | Oran |
| --- | --- | --- |
| ALO 182 Telefon | 783 | %26,1 |
| Mobil Uygulama | 744 | %24,8 |
| Chatbot | 738 | %24,6 |
| Web | 735 | %24,5 |

> **Sunum Notu:** Gerçek hayattaki gibi yazım çeşitliliği (küçük harf, noktalamasız metin, genel belirtiler) ve klinik kurallar (ör. 48 yaş üstünde hamilelik/adet belirtisi yok, erkek hastaya Kadın Doğum atanmaz) korunmuştur.

## 8. No-Show (Randevuya Gelmeme) Analizi

| Risk Sınıfı | Hasta Sayısı | Hasta Payı | Randevulardaki Gerçek 'Gelmedi' Oranı |
| --- | --- | --- | --- |
| Düşük | 515 | %51,5 | %0,0 |
| Orta | 182 | %18,2 | %7,8 |
| Yüksek | 285 | %28,5 | %53,7 |
| Veri Yok | 18 | %1,8 | — |

| Yaş Grubu | 24 Aylık No-Show Oranı |
| --- | --- |
| 18-29 | %26,9 |
| 30-44 | %19,0 |
| 45-64 | %20,6 |
| 65+ | %13,4 |

> **Sunum Notu:** Geçmiş no-show riski ile güncel randevular güçlü bir korelasyon gösterir — Yüksek riskli hastalarda gerçek `Gelmedi` oranı %53,7 iken Düşük riskli hastalarda %0,0'dır.

## 9. Poliklinik ve Çalışma Saati Kapasitesi (Çekirdek 3)

| Kapasite Kalemi | Değer |
| --- | --- |
| Poliklinik Sayısı | 12 |
| Toplam Doktor Sayısı | 24 |
| Aktif Hafta İçi Slot (Pazartesi–Cuma) | 960 |
| Pasif Hafta Sonu Slot (Cumartesi–Pazar) | 384 |

> **Sunum Notu:** Tüm randevular yalnızca `aktif_mi = 1` olan hafta içi doktor slotlarıyla eşleşir (`0` uyumsuzluk). Her slot 30 dakikalık muayene süresini temsil eder.

## 10. Veri Kalitesi ve Doğrulama

- **12/12 otomatik QA kontrolü** (`src/modul1_bonus1_qa.py`): Foreign Key bütünlüğü, CSV–SQLite satır eşleşmesi, eksik/tekrarlayan anahtar yokluğu, KVKK PII temizliği, poliklinik/doktor normalizasyonu, takvim/slot çakışmasızlığı, klinik kurallar, kronolojik ID sırası, no-show korelasyonu, il ağırlıkları ve Bonus 2 tutarlılığı.
- **Tam tekrarlanabilirlik:** `--referans-tarih 2026-12-08 --seed 42` ile hangi gün çalıştırılırsa çalıştırılsın SHA-256 düzeyinde birebir aynı çıktılar üretilir.

## 11. Hızlı Çalıştırma

```bash
python modul1_calistir.py --referans-tarih 2026-12-08 --seed 42
```
