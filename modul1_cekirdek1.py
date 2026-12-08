"""
MHRS Projesi - Modül 1: Veri Yönetimi ve Sentetik Veri Ekibi
Çekirdek 1: Hasta ve randevu tablosunu (CSV / SQLite) üreten temel Python kodu.

KVKK uyumlu: Gerçek kişi verisi kullanılmaz; ad-soyad ve telefon gibi doğrudan
tanımlayıcılar tutulmaz. Hastalar yalnızca anonim kimliklerle (H00001, ...) temsil edilir.
Yalnızca Python standart kütüphanesi kullanır.
"""

import argparse
import csv
import os
import random
import sqlite3
from datetime import datetime, timedelta

ILLER = [
    "Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Amasya", "Ankara", "Antalya",
    "Artvin", "Aydın", "Balıkesir", "Bilecik", "Bingöl", "Bitlis", "Bolu",
    "Burdur", "Bursa", "Çanakkale", "Çankırı", "Çorum", "Denizli", "Diyarbakır",
    "Edirne", "Elazığ", "Erzincan", "Erzurum", "Eskişehir", "Gaziantep", "Giresun",
    "Gümüşhane", "Hakkari", "Hatay", "Isparta", "Mersin", "İstanbul", "İzmir",
    "Kars", "Kastamonu", "Kayseri", "Kırklareli", "Kırşehir", "Kocaeli", "Konya",
    "Kütahya", "Malatya", "Manisa", "Kahramanmaraş", "Mardin", "Muğla", "Muş",
    "Nevşehir", "Niğde", "Ordu", "Rize", "Sakarya", "Samsun", "Siirt", "Sinop",
    "Sivas", "Tekirdağ", "Tokat", "Trabzon", "Tunceli", "Şanlıurfa", "Uşak",
    "Van", "Yozgat", "Zonguldak", "Aksaray", "Bayburt", "Karaman", "Kırıkkale",
    "Batman", "Şırnak", "Bartın", "Ardahan", "Iğdır", "Yalova", "Karabük",
    "Kilis", "Osmaniye", "Düzce",
]

POLIKLINIKLER = {
    "Dahiliye": ["Dr. Ahmet Yılmaz", "Dr. Elif Kaya"],
    "Kardiyoloji": ["Dr. Mehmet Demir", "Dr. Zeynep Çelik"],
    "Gastroenteroloji": ["Dr. Kemal Öztürk", "Dr. Seda Aksoy"],
    "Göz Hastalıkları": ["Dr. Canan Aydın", "Dr. Burak Şahin"],
    "Kulak Burun Boğaz": ["Dr. Selin Arslan", "Dr. Emre Koç"],
    "Ortopedi": ["Dr. Hakan Yıldız", "Dr. Merve Özdemir"],
    "Nöroloji": ["Dr. Tarık Güneş", "Dr. Deniz Polat"],
    "Dermatoloji": ["Dr. İrem Kılıç", "Dr. Ozan Kurt"],
    "Göğüs Hastalıkları": ["Dr. Murat Erdoğan", "Dr. Aslı Çetin"],
    "Üroloji": ["Dr. Serkan Taş", "Dr. Cenk Acar"],
    "Kadın Hastalıkları ve Doğum": ["Dr. Yasemin Doğan", "Dr. Pınar Bulut"],
    "Psikiyatri": ["Dr. Barış Yüksel", "Dr. Meltem Eren"],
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

SABAH_SAATLERI = [s for s in SAAT_DILIMLERI if s[0] == "Sabah"]
OGLEDEN_SONRA_SAATLERI = [s for s in SAAT_DILIMLERI if s[0] == "Öğleden Sonra"]

GECMIS_DURUMLAR = [
    ("Tamamlandı", "Onaylandı"),
    ("İptal Edildi", "İptal - Hasta İsteği"),
    ("İptal Edildi", "İptal - 2 Saat Onay Süresi Doldu"),
]
GECMIS_AGIRLIKLAR = [0.75, 0.15, 0.10]

GELECEK_DURUMLAR = [
    ("Onaylandı", "Onaylandı"),
    ("Beklemede", "Beklemede"),
    ("İptal Edildi", "İptal - Hasta İsteği"),
    ("İptal Edildi", "İptal - 2 Saat Onay Süresi Doldu"),
]
GELECEK_AGIRLIKLAR = [0.50, 0.30, 0.12, 0.08]

HASTA_ALANLARI = ["hasta_id", "yas", "cinsiyet", "sehir", "tercih_zaman"]
RANDEVU_ALANLARI = [
    "randevu_id",
    "hasta_id",
    "poliklinik",
    "doktor",
    "randevu_tarihi",
    "saat",
    "zaman_dilimi",
    "durum",
    "onay_durumu",
]


def hasta_uret(adet=1000, rng=None):
    """KVKK uyumlu anonim hasta kayıtları üretir."""
    rng = rng or random.Random(42)
    hastalar = []
    for i in range(1, adet + 1):
        yas = int(min(90, max(18, round(rng.gauss(47, 17)))))
        cinsiyet = rng.choice(["K", "E"])
        sehir = rng.choice(ILLER)
        tercih_zaman = rng.choice(["Sabah", "Öğleden Sonra", "Farketmez"])
        hastalar.append(
            {
                "hasta_id": f"H{i:05d}",
                "yas": yas,
                "cinsiyet": cinsiyet,
                "sehir": sehir,
                "tercih_zaman": tercih_zaman,
            }
        )
    return hastalar


def _saat_sec(tercih_zaman, rng):
    if tercih_zaman == "Sabah" and rng.random() < 0.80:
        return rng.choice(SABAH_SAATLERI)
    if tercih_zaman == "Öğleden Sonra" and rng.random() < 0.80:
        return rng.choice(OGLEDEN_SONRA_SAATLERI)
    return rng.choice(SAAT_DILIMLERI)


def randevu_uret(hastalar, adet=2000, rng=None):
    """Hafta içi günler için çakışmasız ve tutarlı sentetik randevular üretir."""
    rng = rng or random.Random(42)
    if adet <= 0 or not hastalar:
        return []

    simdi = datetime.now()
    bugun = simdi.date()
    baslangic = bugun - timedelta(days=15)
    musait_gunler = [
        baslangic + timedelta(days=g)
        for g in range(31)
        if (baslangic + timedelta(days=g)).weekday() < 5
    ]

    tum_poliklinikler = list(POLIKLINIKLER.keys())
    erkek_poliklinikler = [p for p in tum_poliklinikler if p != "Kadın Hastalıkları ve Doğum"]

    dolu_doktor_slotlari = set()
    dolu_hasta_slotlari = set()
    gecici_randevular = []

    deneme = 0
    max_deneme = max(adet * 20, 10000)

    while len(gecici_randevular) < adet:
        deneme += 1
        if deneme > max_deneme:
            raise RuntimeError(
                f"Slot kapasitesi doldu: {adet} randevu için {max_deneme} denemede "
                f"yalnızca {len(gecici_randevular)} randevu üretilebildi."
            )

        hasta = rng.choice(hastalar)
        uygun_poliklinikler = erkek_poliklinikler if hasta["cinsiyet"] == "E" else tum_poliklinikler
        poliklinik = rng.choice(uygun_poliklinikler)
        doktor = rng.choice(POLIKLINIKLER[poliklinik])

        randevu_gunu = rng.choice(musait_gunler)
        randevu_tarihi = randevu_gunu.isoformat()
        zaman_dilimi, saat = _saat_sec(hasta["tercih_zaman"], rng)

        randevu_dt = datetime.strptime(f"{randevu_tarihi} {saat}", "%Y-%m-%d %H:%M")
        if randevu_dt < simdi:
            durum, onay_durumu = rng.choices(GECMIS_DURUMLAR, weights=GECMIS_AGIRLIKLAR, k=1)[0]
        else:
            durum, onay_durumu = rng.choices(GELECEK_DURUMLAR, weights=GELECEK_AGIRLIKLAR, k=1)[0]

        if durum != "İptal Edildi":
            doktor_slot = (doktor, randevu_tarihi, saat)
            hasta_slot = (hasta["hasta_id"], randevu_tarihi, saat)
            if doktor_slot in dolu_doktor_slotlari or hasta_slot in dolu_hasta_slotlari:
                continue
            dolu_doktor_slotlari.add(doktor_slot)
            dolu_hasta_slotlari.add(hasta_slot)

        gecici_randevular.append(
            {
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

    gecici_randevular.sort(key=lambda r: (r["randevu_tarihi"], r["saat"]))
    randevular = []
    for i, r in enumerate(gecici_randevular, start=1):
        randevular.append({"randevu_id": f"R{i:06d}", **r})
    return randevular


def csv_kaydet(dosya_adi, satirlar, alanlar):
    with open(dosya_adi, mode="w", newline="", encoding="utf-8-sig") as f:
        yazici = csv.DictWriter(f, fieldnames=alanlar)
        yazici.writeheader()
        if satirlar:
            yazici.writerows(satirlar)


def sqlite_kaydet(db_adi, hastalar, randevular):
    conn = sqlite3.connect(db_adi)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    cur.execute("DROP INDEX IF EXISTS ux_doktor_slot")
    cur.execute("DROP INDEX IF EXISTS ux_hasta_slot")
    cur.execute("DROP TABLE IF EXISTS randevular")
    cur.execute("DROP TABLE IF EXISTS sikayetler")
    cur.execute("DROP TABLE IF EXISTS hasta_noshow_gecmisi")
    cur.execute("DROP TABLE IF EXISTS hastalar")

    cur.execute(
        """
        CREATE TABLE hastalar (
            hasta_id TEXT PRIMARY KEY,
            yas INTEGER NOT NULL,
            cinsiyet TEXT NOT NULL CHECK (cinsiyet IN ('K', 'E')),
            sehir TEXT NOT NULL,
            tercih_zaman TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE randevular (
            randevu_id TEXT PRIMARY KEY,
            hasta_id TEXT NOT NULL,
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

    if hastalar:
        cur.executemany(
            """
            INSERT INTO hastalar (hasta_id, yas, cinsiyet, sehir, tercih_zaman)
            VALUES (:hasta_id, :yas, :cinsiyet, :sehir, :tercih_zaman)
            """,
            hastalar,
        )

    if randevular:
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
    ap = argparse.ArgumentParser(description="MHRS Çekirdek 1 - Anonim hasta ve randevu veri seti üretici")
    ap.add_argument("--hasta-sayisi", type=int, default=1000, help="Üretilecek hasta sayısı")
    ap.add_argument("--randevu-sayisi", type=int, default=2000, help="Üretilecek randevu sayısı")
    ap.add_argument("--seed", type=int, default=42, help="Tekrarlanabilirlik için rastgelelik tohumu")
    ap.add_argument("--cikti", default=".", help="Çıktı klasörü")
    ap.add_argument("--db", default="mhrs_modul1.db", help="SQLite veritabanı dosya adı veya yolu")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    os.makedirs(args.cikti, exist_ok=True)

    hastalar = hasta_uret(adet=args.hasta_sayisi, rng=rng)
    randevular = randevu_uret(hastalar, adet=args.randevu_sayisi, rng=rng)

    hastalar_csv = os.path.join(args.cikti, "hastalar.csv")
    randevular_csv = os.path.join(args.cikti, "randevular.csv")
    db_yolu = args.db if os.path.isabs(args.db) or os.path.dirname(args.db) else os.path.join(args.cikti, args.db)
    db_dir = os.path.dirname(db_yolu)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    csv_kaydet(hastalar_csv, hastalar, HASTA_ALANLARI)
    csv_kaydet(randevular_csv, randevular, RANDEVU_ALANLARI)
    sqlite_kaydet(db_yolu, hastalar, randevular)

    print(f"Çekirdek 1 tamamlandı: {len(hastalar)} hasta, {len(randevular)} randevu üretildi.")
    print(f"Çıktılar: {hastalar_csv}, {randevular_csv}, {db_yolu}")


if __name__ == "__main__":
    main()
