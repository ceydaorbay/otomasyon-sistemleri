"""
Geriye dönük uyumluluk sarmalayıcısı: Bonus 1 QA modülünü (modul1_bonus1_qa.py) çağırır.
"""

try:
    from src.modul1_bonus1_qa import csv_temizle, denetle, main
except ImportError:
    from modul1_bonus1_qa import csv_temizle, denetle, main

__all__ = ["csv_temizle", "denetle", "main"]

if __name__ == "__main__":
    main()
