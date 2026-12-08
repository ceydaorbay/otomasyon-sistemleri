import csv
import random
import sqlite3
from datetime import datetime, timedelta
from faker import Faker

fake = Faker("tr_TR")
random.seed(42)
Faker.seed(42)

POLIKLINIKLER = {
    "Dahiliye": ["Dr. Ahmet Yılmaz", "Dr. Elif Kaya"],
    "Kardiyoloji": ["Dr. Mehmet Demir", "Dr. Zeynep Çelik"],
    "Göz Hastalıkları": ["Dr. Canan Aydın", "Dr. Burak Şahin"],
    "Kulak Burun Boğaz": ["Dr. Selin Arslan", "Dr. Emre Koç"],
    "Ortopedi": ["Dr. Hakan Yıldız", "Dr. Merve Özdemir"],
}

SAAT_DILIMLERI = [
    ("Sabah", "09:00"),
    ("Sabah", "09:30"),
    ("Sabah", "10:30"),
    ("Sabah", "11:30"),
    ("Öğleden Sonra", "13:30"),
    ("Öğleden Sonra", "14:30"),
    ("Öğleden Sonra", "15:30"),
    ("Öğleden Sonra", "16:30"),
]

DURUMLAR_VE_ONAY = [
    ("Onaylandı", "Onaylandı"),
    ("Beklemede", "Beklemede"),
    ("İptal Edildi", "İptal - Hasta İsteği"),
    ("İptal Edildi", "İptal - 2 Saat Onay Süresi Doldu"),
    ("Tamamlandı", "Onaylandı"),
]

# Tarihe göre uygun durumlar: geçmiş randevu "Beklemede/Onaylandı" olamaz,
# gelecek randevu "Tamamlandı" olamaz.
GECMIS_DURUMLAR = [d for d in DURUMLAR_VE_ONAY if d[0] in ("Tamamlandı", "İptal Edildi")]
GELECEK_DURUMLAR = [d for d in DURUMLAR_VE_ONAY if d[0] in ("Onaylandı", "Beklemede", "İptal Edildi")]


def hasta_uret(adet=500):
    hastalar = []
    for i in range(1, adet + 1):
        cinsiyet = random.choice(["Kadın", "Erkek"])
        ad_soyad = fake.name_female() if cinsiyet == "Kadın" else fake.name_male()
        yas = random.randint(18, 85)
        telefon = fake.phone_number()
        sehir = fake.city()
        tercih_zaman = random.choice(["Sabah", "Öğleden Sonra", "Farketmez"])
        hastalar.append(
            {
                "hasta_id": i,
                "ad_soyad": ad_soyad,
                "yas": yas,
                "cinsiyet": cinsiyet,
                "telefon": telefon,
                "sehir": sehir,
                "tercih_zaman": tercih_zaman,
            }
        )
    return hastalar


def randevu_uret(hastalar, adet=1500):
    randevular = []
    bugun = datetime.now().date()
    baslangic_tarihi = bugun - timedelta(days=15)
    poliklinik_listesi = list(POLIKLINIKLER.keys())

    # İptal edilmeyen (aktif) randevuların dolu slotları
    dolu_doktor_slotlari = set()
    dolu_hasta_slotlari = set()

    r_id = 1
    while r_id <= adet:
        hasta = random.choice(hastalar)
        poliklinik = random.choice(poliklinik_listesi)
        doktor = random.choice(POLIKLINIKLER[poliklinik])
        gun_farki = random.randint(0, 30)
        randevu_gunu = baslangic_tarihi + timedelta(days=gun_farki)
        randevu_tarihi = randevu_gunu.isoformat()
        zaman_dilimi, saat = random.choice(SAAT_DILIMLERI)

        # Durum, randevunun geçmişte mi gelecekte mi olduğuna göre seçilir
        secenekler = GECMIS_DURUMLAR if randevu_gunu < bugun else GELECEK_DURUMLAR
        durum, onay_durumu = random.choice(secenekler)

        # Aktif randevularda doktor ve hasta çakışması olmamalı
        if durum != "İptal Edildi":
            doktor_slot = (doktor, randevu_tarihi, saat)
            hasta_slot = (hasta["hasta_id"], randevu_tarihi, saat)
            if doktor_slot in dolu_doktor_slotlari or hasta_slot in dolu_hasta_slotlari:
                continue  # çakışma var, yeniden dene
            dolu_doktor_slotlari.add(doktor_slot)
            dolu_hasta_slotlari.add(hasta_slot)

        randevular.append(
            {
                "randevu_id": r_id,
                "hasta_id": hasta["hasta_id"],
                "poliklinik": poliklinik,
                "doktor": doktor,
                "randevu_tarihi": randevu_tarihi,
                "saat": saat,
                "zaman_dilimi": zaman_dilimi,
                "durum": durum,
                "onay_durumu": onay_durumu,
            }
        )
        r_id += 1
    return randevular


def csv_kaydet(dosya_adi, satirlar, alanlar):
    with open(dosya_adi, mode="w", newline="", encoding="utf-8-sig") as f:
        yazici = csv.DictWriter(f, fieldnames=alanlar)
        yazici.writeheader()
        yazici.writerows(satirlar)


def sqlite_kaydet(db_adi, hastalar, randevular):
    conn = sqlite3.connect(db_adi)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    cur.execute("DROP INDEX IF EXISTS ux_doktor_slot")
    cur.execute("DROP INDEX IF EXISTS ux_hasta_slot")
    cur.execute("DROP TABLE IF EXISTS randevular")
    cur.execute("DROP TABLE IF EXISTS hastalar")

    cur.execute(
        """
        CREATE TABLE hastalar (
            hasta_id INTEGER PRIMARY KEY,
            ad_soyad TEXT NOT NULL,
            yas INTEGER NOT NULL,
            cinsiyet TEXT NOT NULL,
            telefon TEXT,
            sehir TEXT,
            tercih_zaman TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE randevular (
            randevu_id INTEGER PRIMARY KEY,
            hasta_id INTEGER NOT NULL,
            poliklinik TEXT NOT NULL,
            doktor TEXT NOT NULL,
            randevu_tarihi TEXT NOT NULL,
            saat TEXT NOT NULL,
            zaman_dilimi TEXT NOT NULL,
            durum TEXT NOT NULL,
            onay_durumu TEXT NOT NULL,
            FOREIGN KEY (hasta_id) REFERENCES hastalar (hasta_id)
        )
        """
    )

    # Aktif (iptal edilmemiş) randevularda aynı doktor/hasta aynı slota birden fazla kez yazılamaz
    cur.execute(
        """
        CREATE UNIQUE INDEX ux_doktor_slot
        ON randevular (doktor, randevu_tarihi, saat)
        WHERE durum != 'İptal Edildi'
        """
    )
    cur.execute(
        """
        CREATE UNIQUE INDEX ux_hasta_slot
        ON randevular (hasta_id, randevu_tarihi, saat)
        WHERE durum != 'İptal Edildi'
        """
    )

    cur.executemany(
        """
        INSERT INTO hastalar (hasta_id, ad_soyad, yas, cinsiyet, telefon, sehir, tercih_zaman)
        VALUES (:hasta_id, :ad_soyad, :yas, :cinsiyet, :telefon, :sehir, :tercih_zaman)
        """,
        hastalar,
    )

    cur.executemany(
        """
        INSERT INTO randevular (
            randevu_id, hasta_id, poliklinik, doktor,
            randevu_tarihi, saat, zaman_dilimi, durum, onay_durumu
        )
        VALUES (
            :randevu_id, :hasta_id, :poliklinik, :doktor,
            :randevu_tarihi, :saat, :zaman_dilimi, :durum, :onay_durumu
        )
        """,
        randevular,
    )

    conn.commit()
    conn.close()


def main():
    hastalar = hasta_uret(adet=500)
    randevular = randevu_uret(hastalar, adet=1500)

    csv_kaydet(
        "hastalar.csv",
        hastalar,
        ["hasta_id", "ad_soyad", "yas", "cinsiyet", "telefon", "sehir", "tercih_zaman"],
    )
    csv_kaydet(
        "randevular.csv",
        randevular,
        [
            "randevu_id",
            "hasta_id",
            "poliklinik",
            "doktor",
            "randevu_tarihi",
            "saat",
            "zaman_dilimi",
            "durum",
            "onay_durumu",
        ],
    )
    sqlite_kaydet("mhrs_modul1.db", hastalar, randevular)

    print(f"Tamamlandı! {len(hastalar)} hasta ve {len(randevular)} randevu üretildi.")
    print("Çıktılar: hastalar.csv, randevular.csv, mhrs_modul1.db")


if __name__ == "__main__":
    main()