"""
MHRS Projesi - Modül 1 Birleşik Çalıştırıcı
Çekirdek 1 ve Çekirdek 2 betiklerini uyumlu kimliklerle sırayla çalıştırır
ve 4 tablonun tamamını tek bir SQLite veritabanında (mhrs_modul1.db) birleştirir.
"""

import argparse
import os
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser(description="MHRS Modül 1 - Çekirdek 1 ve Çekirdek 2 birleşik çalıştırıcı")
    ap.add_argument("--hasta-sayisi", type=int, default=1000, help="Üretilecek hasta sayısı (varsayılan: 1000)")
    ap.add_argument("--randevu-sayisi", type=int, default=2000, help="Üretilecek randevu sayısı (varsayılan: 2000)")
    ap.add_argument("--sikayet-sayisi", type=int, default=3000, help="Üretilecek şikayet sayısı (varsayılan: 3000)")
    ap.add_argument("--seed", type=int, default=42, help="Rastgelelik tohumu (varsayılan: 42)")
    ap.add_argument("--cikti", default=".", help="Çıktı klasörü (varsayılan: .)")
    args = ap.parse_args()

    kok_dizin = os.path.dirname(os.path.abspath(__file__))
    c1_betik = os.path.join(kok_dizin, "modul1_cekirdek1.py")
    c2_betik = os.path.join(kok_dizin, "modul1_cekirdek2.py")

    cikti_dizini = os.path.abspath(args.cikti)
    os.makedirs(cikti_dizini, exist_ok=True)
    hastalar_csv = os.path.join(cikti_dizini, "hastalar.csv")
    db_yolu = os.path.join(cikti_dizini, "mhrs_modul1.db")

    print("=== [1/2] Çekirdek 1 çalıştırılıyor ===")
    subprocess.run(
        [
            sys.executable,
            c1_betik,
            "--hasta-sayisi", str(args.hasta_sayisi),
            "--randevu-sayisi", str(args.randevu_sayisi),
            "--seed", str(args.seed),
            "--cikti", cikti_dizini,
            "--db", db_yolu,
        ],
        check=True,
    )

    print("\n=== [2/2] Çekirdek 2 çalıştırılıyor ===")
    subprocess.run(
        [
            sys.executable,
            c2_betik,
            "--hastalar", hastalar_csv,
            "--sikayet-sayisi", str(args.sikayet_sayisi),
            "--seed", str(args.seed),
            "--cikti", cikti_dizini,
            "--db", db_yolu,
        ],
        check=True,
    )

    print(f"\nTamamlandı! Tüm Modül 1 çıktıları hazır: {cikti_dizini}")


if __name__ == "__main__":
    main()
