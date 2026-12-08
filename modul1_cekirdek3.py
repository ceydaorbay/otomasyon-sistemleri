import csv
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# modul1_cekirdek1.py ile birebir uyumlu poliklinik, doktor ve saat dilimi tanımları
POLIKLINIKLER = {
    "Dahiliye": ["Dr. Ahmet Yılmaz", "Dr. Elif Kaya"],
    "Kardiyoloji": ["Dr. Mehmet Demir", "Dr. Zeynep Çelik"],
    "Göz Hastalıkları": ["Dr. Canan Aydın", "Dr. Burak Şahin"],
    "Kulak Burun Boğaz": ["Dr. Selin Arslan", "Dr. Emre Koç"],
    "Ortopedi": ["Dr. Hakan Yıldız", "Dr. Merve Özdemir"],
}

POLIKLINIK_DETAYLARI = {
    "Dahiliye": {"blok_kat": "A Blok - 1. Kat", "varsayilan_slot_dk": 30},
    "Kardiyoloji": {"blok_kat": "A Blok - 2. Kat", "varsayilan_slot_dk": 30},
    "Göz Hastalıkları": {"blok_kat": "B Blok - 1. Kat", "varsayilan_slot_dk": 30},
    "Kulak Burun Boğaz": {"blok_kat": "B Blok - 2. Kat", "varsayilan_slot_dk": 30},
    "Ortopedi": {"blok_kat": "C Blok - Zemin Kat", "varsayilan_slot_dk": 30},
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

GUNLER = [
    (1, "Pazartesi", "Normal Poliklinik"),
    (2, "Salı", "Normal Poliklinik"),
    (3, "Çarşamba", "Normal Poliklinik"),
    (4, "Perşembe", "Normal Poliklinik"),
    (5, "Cuma", "Normal Poliklinik"),
    (6, "Cumartesi", "Hafta Sonu Polikliniği"),
    (7, "Pazar", "Hafta Sonu Polikliniği"),
]


def poliklinik_uret():
    poliklinikler = []
    sabah_saatleri = [saat for dilim, saat in SAAT_DILIMLERI if dilim == "Sabah"]
    ogleden_sonra_saatleri = [
        saat for dilim, saat in SAAT_DILIMLERI if dilim == "Öğleden Sonra"
    ]

    for p_id, (poliklinik_adi, doktorlar) in enumerate(POLIKLINIKLER.items(), start=1):
        detay = POLIKLINIK_DETAYLARI[poliklinik_adi]
        poliklinikler.append(
            {
                "poliklinik_id": p_id,
                "poliklinik": poliklinik_adi,
                "blok_kat": detay["blok_kat"],
                "sabah_baslangic": sabah_saatleri[0],
                "sabah_bitis": "12:00",
                "ogle_arasi": "12:00 - 13:30",
                "ogleden_sonra_baslangic": ogleden_sonra_saatleri[0],
                "ogleden_sonra_bitis": "17:00",
                "gunluk_slot_sayisi": len(SAAT_DILIMLERI),
                "doktor_sayisi": len(doktorlar),
                "aktif_mi": 1,
            }
        )
    return poliklinikler


def calisma_saati_uret(poliklinikler):
    calisma_saatleri = []
    poliklinik_id_haritasi = {p["poliklinik"]: p["poliklinik_id"] for p in poliklinikler}

    c_id = 1
    for poliklinik_adi, doktorlar in POLIKLINIKLER.items():
        poliklinik_id = poliklinik_id_haritasi[poliklinik_adi]
        slot_suresi_dk = POLIKLINIK_DETAYLARI[poliklinik_adi]["varsayilan_slot_dk"]

        for doktor in doktorlar:
            for gun_no, gun_adi, vardiya_turu in GUNLER:
                for zaman_dilimi, saat in SAAT_DILIMLERI:
                    calisma_saatleri.append(
                        {
                            "calisma_id": c_id,
                            "poliklinik_id": poliklinik_id,
                            "poliklinik": poliklinik_adi,
                            "doktor": doktor,
                            "gun_no": gun_no,
                            "gun_adi": gun_adi,
                            "vardiya_turu": vardiya_turu,
                            "zaman_dilimi": zaman_dilimi,
                            "saat": saat,
                            "slot_suresi_dk": slot_suresi_dk,
                            "aktif_mi": 1,
                        }
                    )
                    c_id += 1
    return calisma_saatleri


def csv_kaydet(dosya_adi, satirlar, alanlar):
    dosya_yolu = BASE_DIR / dosya_adi
    with open(dosya_yolu, mode="w", newline="", encoding="utf-8-sig") as f:
        yazici = csv.DictWriter(f, fieldnames=alanlar)
        yazici.writeheader()
        yazici.writerows(satirlar)


def sqlite_kaydet(db_adi, poliklinikler, calisma_saatleri):
    db_yolu = BASE_DIR / db_adi
    conn = sqlite3.connect(db_yolu)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    cur.execute("DROP INDEX IF EXISTS ux_doktor_gun_saat")
    cur.execute("DROP TABLE IF EXISTS doktor_calisma_saatleri")
    cur.execute("DROP TABLE IF EXISTS poliklinikler")

    cur.execute(
        """
        CREATE TABLE poliklinikler (
            poliklinik_id INTEGER PRIMARY KEY,
            poliklinik TEXT NOT NULL UNIQUE,
            blok_kat TEXT NOT NULL,
            sabah_baslangic TEXT NOT NULL,
            sabah_bitis TEXT NOT NULL,
            ogle_arasi TEXT NOT NULL,
            ogleden_sonra_baslangic TEXT NOT NULL,
            ogleden_sonra_bitis TEXT NOT NULL,
            gunluk_slot_sayisi INTEGER NOT NULL,
            doktor_sayisi INTEGER NOT NULL,
            aktif_mi INTEGER NOT NULL DEFAULT 1
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE doktor_calisma_saatleri (
            calisma_id INTEGER PRIMARY KEY,
            poliklinik_id INTEGER NOT NULL,
            poliklinik TEXT NOT NULL,
            doktor TEXT NOT NULL,
            gun_no INTEGER NOT NULL,
            gun_adi TEXT NOT NULL,
            vardiya_turu TEXT NOT NULL,
            zaman_dilimi TEXT NOT NULL,
            saat TEXT NOT NULL,
            slot_suresi_dk INTEGER NOT NULL,
            aktif_mi INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (poliklinik_id) REFERENCES poliklinikler (poliklinik_id)
        )
        """
    )

    cur.execute(
        """
        CREATE UNIQUE INDEX ux_doktor_gun_saat
        ON doktor_calisma_saatleri (doktor, gun_no, saat)
        """
    )

    cur.executemany(
        """
        INSERT INTO poliklinikler (
            poliklinik_id, poliklinik, blok_kat, sabah_baslangic, sabah_bitis,
            ogle_arasi, ogleden_sonra_baslangic, ogleden_sonra_bitis,
            gunluk_slot_sayisi, doktor_sayisi, aktif_mi
        )
        VALUES (
            :poliklinik_id, :poliklinik, :blok_kat, :sabah_baslangic, :sabah_bitis,
            :ogle_arasi, :ogleden_sonra_baslangic, :ogleden_sonra_bitis,
            :gunluk_slot_sayisi, :doktor_sayisi, :aktif_mi
        )
        """,
        poliklinikler,
    )

    cur.executemany(
        """
        INSERT INTO doktor_calisma_saatleri (
            calisma_id, poliklinik_id, poliklinik, doktor, gun_no, gun_adi,
            vardiya_turu, zaman_dilimi, saat, slot_suresi_dk, aktif_mi
        )
        VALUES (
            :calisma_id, :poliklinik_id, :poliklinik, :doktor, :gun_no, :gun_adi,
            :vardiya_turu, :zaman_dilimi, :saat, :slot_suresi_dk, :aktif_mi
        )
        """,
        calisma_saatleri,
    )

    conn.commit()
    conn.close()


def main():
    poliklinikler = poliklinik_uret()
    calisma_saatleri = calisma_saati_uret(poliklinikler)

    csv_kaydet(
        "poliklinikler.csv",
        poliklinikler,
        [
            "poliklinik_id",
            "poliklinik",
            "blok_kat",
            "sabah_baslangic",
            "sabah_bitis",
            "ogle_arasi",
            "ogleden_sonra_baslangic",
            "ogleden_sonra_bitis",
            "gunluk_slot_sayisi",
            "doktor_sayisi",
            "aktif_mi",
        ],
    )
    csv_kaydet(
        "doktor_calisma_saatleri.csv",
        calisma_saatleri,
        [
            "calisma_id",
            "poliklinik_id",
            "poliklinik",
            "doktor",
            "gun_no",
            "gun_adi",
            "vardiya_turu",
            "zaman_dilimi",
            "saat",
            "slot_suresi_dk",
            "aktif_mi",
        ],
    )
    sqlite_kaydet("mhrs_modul1.db", poliklinikler, calisma_saatleri)

    print(
        f"Tamamlandı! {len(poliklinikler)} poliklinik ve "
        f"{len(calisma_saatleri)} doktor çalışma saati kaydı üretildi."
    )
    print(
        "Çıktılar: poliklinikler.csv, doktor_calisma_saatleri.csv, mhrs_modul1.db"
    )


if __name__ == "__main__":
    main()
