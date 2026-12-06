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
    baslangic_tarihi = datetime.now().date() - timedelta(days=15)
    poliklinik_listesi = list(POLIKLINIKLER.keys())

    for r_id in range(1, adet + 1):
        hasta = random.choice(hastalar)
        poliklinik = random.choice(poliklinik_listesi)
        doktor = random.choice(POLIKLINIKLER[poliklinik])
        gun_farki = random.randint(0, 30)
        randevu_tarihi = (baslangic_tarihi + timedelta(days=gun_farki)).isoformat()
        zaman_dilimi, saat = random.choice(SAAT_DILIMLERI)
        durum, onay_durumu = random.choice(DURUMLAR_VE_ONAY)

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
    return randevular


def csv_kaydet(dosya_adi, satirlar, alanlar):
    with open(dosya_adi, mode="w", newline="", encoding="utf-8-sig") as f:
        yazici = csv.DictWriter(f, fieldnames=alanlar)
        yazici.writeheader()
        yazici.writerows(satirlar)


def sqlite_kaydet(db_adi, hastalar, randevular):
    conn = sqlite3.connect(db_adi)
    cur = conn.cursor()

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