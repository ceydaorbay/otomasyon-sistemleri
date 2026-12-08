# MHRS Projesi – Modül 1: Veri Yönetimi ve Sentetik Veri Ekibi

Bu proje, MHRS otomasyon sistemi için **KVKK uyumlu** sentetik hasta, randevu, şikayet ve geçmiş no-show verilerini üretir. Yalnızca Python standart kütüphanesi kullanır; ek paket kurulumu gerektirmez (Python 3.8+).

## KVKK Uyumluluğu

- Gerçek kişi verisi kullanılmaz.
- Ad-soyad, telefon ve T.C. Kimlik No gibi doğrudan tanımlayıcı alanlar tutulmaz.
- Hastalar yalnızca anonim kimliklerle (`H00001`, `H00002`, ...) temsil edilir.

## Dosya Yapısı

- `modul1_cekirdek1.py` — **Çekirdek 1:** Anonim hasta ve hafta içi çakışmasız randevu tablolarını (`hastalar.csv`, `randevular.csv`, `mhrs_modul1.db`) üretir.
- `modul1_cekirdek2.py` — **Çekirdek 2:** Şikayet metinleri ve hasta bazlı geçmiş no-show verilerini (`sikayetler.csv`, `hasta_noshow_gecmisi.csv`) üretir. Tek başına veya `--hastalar` / `--db` ile Çekirdek 1'e bağlı çalışabilir.
- `modul1_calistir.py` — Çekirdek 1 ve Çekirdek 2'yi ortak `hasta_id` ile sırayla çalıştırıp 4 tabloyu tek bir `mhrs_modul1.db` veritabanında birleştirir.

## Çalıştırma

### 1. Birleşik Çalıştırma (Önerilen)

1000 hasta, 2000 randevu ve 3000 şikayet üretir; tüm tabloları CSV olarak ve `mhrs_modul1.db` içinde oluşturur:

```bash
python modul1_calistir.py
```

İsteğe bağlı parametreler:

```bash
python modul1_calistir.py --hasta-sayisi 1000 --randevu-sayisi 2000 --sikayet-sayisi 3000 --seed 42
```

### 2. Bağımsız Çalıştırma (Bağımsızlık İlkesi)

Her görev kendi başına da çalıştırılabilir:

```bash
python modul1_cekirdek1.py
python modul1_cekirdek2.py --sqlite
```

Çekirdek 2'yi Çekirdek 1 çıktısına bağlamak için:

```bash
python modul1_cekirdek2.py --hastalar hastalar.csv --db mhrs_modul1.db
```

## Üretilen Tablolar ve Şema

| Dosya / SQLite Tablosu | Açıklama |
|---|---|
| `hastalar.csv` / `hastalar` | Anonim hasta profili (`hasta_id`, `yas`, `cinsiyet`, `sehir`, `tercih_zaman`) |
| `randevular.csv` / `randevular` | 12 poliklinik için hafta içi çakışmasız randevular (`randevu_id`, `hasta_id`, `poliklinik`, `doktor`, `randevu_tarihi`, `saat`, `zaman_dilimi`, `durum`, `onay_durumu`) |
| `sikayetler.csv` / `sikayetler` | AI Triyaj için şikayet metinleri ve aciliyet etiketleri (12 poliklinik + `Acil Servis`) |
| `hasta_noshow_gecmisi.csv` / `hasta_noshow_gecmisi` | No-show tahmin modeli için hasta başına 24 aylık randevu, iptal ve gelmeme özetleri |
