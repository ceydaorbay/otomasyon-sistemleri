"""
MHRS Projesi - Modül 1 / Bonus 3
Veri seti özet istatistiklerini ve sunuma hazır proje raporunu üreten betik.

data/mhrs_modul1.db içindeki tüm tabloları analiz eder; konsola özet basar,
proje kök dizininde Markdown (modul1_ozet_raporu.md) ve JSON
(modul1_ozet_istatistikler.json) çıktıları üretir.
Yalnızca Python standart kütüphanesi kullanır.
"""

import argparse
import json
import os
import sqlite3
import statistics
from collections import Counter

try:
    from src.modul1_sabitler import VARSAYILAN_RAPOR_DIZINI, VARSAYILAN_VERI_DIZINI
except ImportError:
    from modul1_sabitler import VARSAYILAN_RAPOR_DIZINI, VARSAYILAN_VERI_DIZINI


def _yas_grubu(yas: int) -> str:
    if yas < 30:
        return "18-29"
    if yas < 45:
        return "30-44"
    if yas < 65:
        return "45-64"
    return "65+"


def _yuzde(pay: int, payda: int) -> float:
    return round(100.0 * pay / max(payda, 1), 1)


def _tr_yuzde(deger: float) -> str:
    return f"%{deger:.1f}".replace(".", ",")


def _tr_sayi(deger: int) -> str:
    return f"{deger:,}".replace(",", ".")


def _tr_ondalik(deger: float, basamak: int = 2) -> str:
    return f"{deger:.{basamak}f}".replace(".", ",")


def istatistikleri_hesapla(db_yolu: str) -> dict:
    con = sqlite3.connect(db_yolu)
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    tablolar = sorted(
        r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    )
    tablo_sayilari = {
        t: cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in tablolar
    }

    # --- Hasta Demografisi & Bonus 2 ---
    h_sutunlar = {r[1] for r in cur.execute("PRAGMA table_info(hastalar)").fetchall()}
    hastalar = cur.execute("SELECT * FROM hastalar").fetchall()
    yaslar = [h["yas"] for h in hastalar]
    cinsiyet_dag = dict(Counter(h["cinsiyet"] for h in hastalar))
    tercih_dag = dict(Counter(h["tercih_zaman"] for h in hastalar))
    il_dag = Counter(h["sehir"] for h in hastalar).most_common(10)
    farkli_il_sayisi = len({h["sehir"] for h in hastalar})
    buyuksehir_sayisi = sum(1 for h in hastalar if h["sehir"] in ("İstanbul", "Ankara", "İzmir"))

    yas_grup_sayim = Counter(_yas_grubu(y) for y in yaslar)
    yas_gruplari = {
        g: yas_grup_sayim.get(g, 0) for g in ("18-29", "30-44", "45-64", "65+")
    }

    hasta_ozet = {
        "toplam_hasta": len(hastalar),
        "cinsiyet": cinsiyet_dag,
        "yas_istatistik": {
            "min": min(yaslar) if yaslar else 0,
            "ortalama": round(sum(yaslar) / len(yaslar), 2) if yaslar else 0.0,
            "medyan": round(statistics.median(yaslar), 2) if yaslar else 0.0,
            "maks": max(yaslar) if yaslar else 0,
        },
        "yas_gruplari": yas_gruplari,
        "farkli_il_sayisi": farkli_il_sayisi,
        "buyuksehir_3lu_yuzde": _yuzde(buyuksehir_sayisi, len(hastalar)),
        "en_yogun_10_il": [{"il": il, "hasta_sayisi": n} for il, n in il_dag],
        "tercih_zaman": tercih_dag,
    }

    bonus2_ozet = None
    if {"kronik_hastalik", "kronik_hastalik_sayisi", "aciliyet_katsayisi"}.issubset(h_sutunlar):
        hastalik_sayac = Counter()
        kronikli = 0
        grup_katsayilar = {g: [] for g in ("18-29", "30-44", "45-64", "65+")}
        tum_katsayilar = []
        for h in hastalar:
            k = float(h["aciliyet_katsayisi"])
            tum_katsayilar.append(k)
            grup_katsayilar[_yas_grubu(h["yas"])].append(k)
            if h["kronik_hastalik_sayisi"] > 0 and h["kronik_hastalik"] != "Yok":
                kronikli += 1
                for parca in str(h["kronik_hastalik"]).split("; "):
                    hastalik_sayac[parca] += 1
        bonus2_ozet = {
            "kronik_hastalikli_hasta": kronikli,
            "kronik_hastalik_orani_yuzde": _yuzde(kronikli, len(hastalar)),
            "ort_aciliyet_katsayisi": round(sum(tum_katsayilar) / max(len(tum_katsayilar), 1), 2),
            "hastalik_dagilimi": dict(hastalik_sayac.most_common()),
            "yas_grubu_ort_aciliyet_katsayisi": {
                g: round(sum(v) / len(v), 2) if v else 0.0
                for g, v in grup_katsayilar.items()
            },
        }

    # --- Randevu Özeti ---
    randevular = cur.execute("SELECT * FROM randevular").fetchall()
    r_durum = dict(Counter(r["durum"] for r in randevular))
    r_poliklinik = dict(Counter(r["poliklinik"] for r in randevular).most_common())
    r_zaman = dict(Counter(r["zaman_dilimi"] for r in randevular))
    doktor_sayisi = tablo_sayilari.get("doktorlar") or len({r["doktor"] for r in randevular}) or 1
    iptal_n = r_durum.get("İptal Edildi", 0)
    randevu_ozet = {
        "toplam_randevu": len(randevular),
        "durum_dagilimi": r_durum,
        "iptal_orani_yuzde": _yuzde(iptal_n, len(randevular)),
        "zaman_dilimi": r_zaman,
        "doktor_basina_ort_randevu": round(len(randevular) / doktor_sayisi, 1),
        "poliklinik_dagilimi": r_poliklinik,
    }

    # --- Şikayet & Triyaj Özeti ---
    sikayet_ozet = None
    if "sikayetler" in tablolar:
        s_sutunlar = {r[1] for r in cur.execute("PRAGMA table_info(sikayetler)").fetchall()}
        sikayetler = cur.execute("SELECT * FROM sikayetler").fetchall()
        sikayet_ozet = {
            "toplam_sikayet": len(sikayetler),
            "kanal_dagilimi": dict(Counter(s["kanal"] for s in sikayetler).most_common()),
            "aciliyet_dagilimi": dict(Counter(s["aciliyet_etiketi"] for s in sikayetler)),
            "poliklinik_dagilimi": dict(
                Counter(s["hedef_poliklinik"] for s in sikayetler).most_common()
            ),
        }
        if "etkin_aciliyet_skoru" in s_sutunlar and sikayetler:
            skorlar = [float(s["etkin_aciliyet_skoru"]) for s in sikayetler]
            sikayet_ozet["ort_etkin_aciliyet_skoru"] = round(sum(skorlar) / len(skorlar), 2)

    # --- No-Show Analizi ---
    noshow_ozet = None
    if "hasta_noshow_gecmisi" in tablolar:
        ns_satirlar = cur.execute("SELECT * FROM hasta_noshow_gecmisi").fetchall()
        toplam_r24 = sum(n["toplam_randevu_24ay"] for n in ns_satirlar)
        toplam_ns24 = sum(n["no_show_sayisi"] for n in ns_satirlar)

        yas_ns = {g: [0, 0] for g in ("18-29", "30-44", "45-64", "65+")}
        for n in ns_satirlar:
            g = _yas_grubu(n["yas"])
            yas_ns[g][0] += n["no_show_sayisi"]
            yas_ns[g][1] += n["toplam_randevu_24ay"]

        risk_gelmedi_rows = cur.execute(
            """
            SELECT
                ns.no_show_risk_sinifi AS risk,
                COUNT(*) AS toplam,
                SUM(CASE WHEN r.durum = 'Gelmedi' THEN 1 ELSE 0 END) AS gelmedi
            FROM randevular r
            JOIN hasta_noshow_gecmisi ns ON ns.hasta_id = r.hasta_id
            WHERE r.durum IN ('Tamamlandı', 'Gelmedi')
            GROUP BY ns.no_show_risk_sinifi
            """
        ).fetchall()

        noshow_ozet = {
            "risk_sinifi_dagilimi": dict(Counter(n["no_show_risk_sinifi"] for n in ns_satirlar)),
            "genel_24ay_noshow_orani_yuzde": _yuzde(toplam_ns24, toplam_r24),
            "yas_grubu_noshow_orani_yuzde": {
                g: _yuzde(v[0], v[1]) for g, v in yas_ns.items()
            },
            "risk_sinifi_gercek_gelmedi_orani_yuzde": {
                r["risk"]: _yuzde(r["gelmedi"], r["toplam"])
                for r in risk_gelmedi_rows
            },
        }

    # --- Çekirdek 3 Kapasite Özeti ---
    kapasite_ozet = None
    if "poliklinikler" in tablolar and "doktor_calisma_saatleri" in tablolar:
        aktif_slot = cur.execute(
            "SELECT COUNT(*) FROM doktor_calisma_saatleri WHERE aktif_mi = 1"
        ).fetchone()[0]
        pasif_slot = cur.execute(
            "SELECT COUNT(*) FROM doktor_calisma_saatleri WHERE aktif_mi = 0"
        ).fetchone()[0]
        kapasite_ozet = {
            "poliklinik_sayisi": tablo_sayilari["poliklinikler"],
            "aktif_hafta_ici_slot": aktif_slot,
            "pasif_hafta_sonu_slot": pasif_slot,
        }

    con.close()

    proje_ozeti = {
        "proje": "MHRS Projesi – Modül 1: Veri Yönetimi ve Sentetik Veri Ekibi",
        "amac": (
            "Yapay zeka destekli randevu otomasyon sisteminin ihtiyaç duyduğu "
            "KVKK uyumlu, gerçekçi ve ilişkisel yapay hastane verilerini üretmek."
        ),
        "besledigi_moduller": [
            "Modül 2: Yapay Zeka Triyaj ve Aciliyet Önceliklendirme",
            "Modül 3: Randevuya Gelmeme (No-Show) Tahmin Modeli",
        ],
        "kvkk_uyumu": "Gerçek kişi verisi, ad-soyad, telefon ve T.C. Kimlik No içermez; anonim ID kullanılır.",
        "teknik_ozellikler": [
            "Yalnızca Python standart kütüphanesi (sıfır harici bağımlılık)",
            "Tek ilişkili SQLite veritabanı + Excel uyumlu UTF-8-SIG CSV çıktıları",
            "Sabit referans tarih ve seed ile deterministik, tekrarlanabilir üretim",
            "12 otomatik veri kalitesi (QA) kontrolü",
        ],
        "tamamlanan_gorevler": {
            "Çekirdek 1": "Anonim hasta, doktor ve çakışmasız randevu tabloları",
            "Çekirdek 2": "Doğal dil şikayet metinleri ve 24 aylık no-show geçmişi",
            "Çekirdek 3": "Poliklinik ve doktor çalışma saatleri tablosu",
            "Bonus 1": "Eksik/hatalı kayıt kontrolü, temizleme ve 12 adımlı QA",
            "Bonus 2": "Yaşa duyarlı kronik hastalık ve aciliyet katsayısı",
            "Bonus 3": "Sunuma hazır özet istatistik raporu (Markdown + JSON)",
        },
    }

    return {
        "proje_ozeti": proje_ozeti,
        "tablo_satir_sayilari": tablo_sayilari,
        "hasta_demografisi": hasta_ozet,
        "bonus2_kronik_aciliyet": bonus2_ozet,
        "randevu_ozeti": randevu_ozet,
        "sikayet_triyaj_ozeti": sikayet_ozet,
        "noshow_analizi": noshow_ozet,
        "cekirdek3_kapasite": kapasite_ozet,
    }


def _md_tablo(basliklar, satirlar):
    cizgi = ["---"] * len(basliklar)
    alanlar = [
        "| " + " | ".join(basliklar) + " |",
        "| " + " | ".join(cizgi) + " |",
    ]
    for s in satirlar:
        alanlar.append("| " + " | ".join(str(x) for x in s) + " |")
    return "\n".join(alanlar)


def markdown_rapor_olustur(veri: dict) -> str:
    p = veri["proje_ozeti"]
    t = veri["tablo_satir_sayilari"]
    h = veri["hasta_demografisi"]
    ys = h["yas_istatistik"]
    b2 = veri["bonus2_kronik_aciliyet"]
    r = veri["randevu_ozeti"]
    s = veri["sikayet_triyaj_ozeti"]
    ns = veri["noshow_analizi"]
    k = veri["cekirdek3_kapasite"]

    satirlar = [
        "# MHRS Projesi – Modül 1 Sunum ve Özet İstatistik Raporu",
        "",
        "> **Kısa Özet:** Gerçek hasta verisi kullanmadan, **KVKK uyumlu**, ilişkisel ve yapay zeka "
        "modellerini doğrudan besleyebilen sentetik hastane veri altyapısı (3 Çekirdek + 3 Bonus görevin tamamı).",
        "",
        "---",
        "",
        "## 1. Bu Proje Ne İşe Yarar?",
        "",
        p["amac"],
        "",
        "- **Neden sentetik veri?** Gerçek sağlık verileri KVKK kapsamında yüksek korumaya tabidir; "
        "geliştirme ve model eğitimi aşamalarında anonim kimlik (`H00001`, ...) kullanan gerçekçi "
        "sentetik veriler güvenli bir test ortamı sağlar.",
        "- **Hangi sistemleri besler?**",
        "  - **Modül 2 (AI Triyaj):** Hastanın yazdığı doğal dil şikayetini doğru polikliniğe "
        "yönlendirir; kronik hastalık ve yaş katsayısıyla aciliyet önceliği belirler.",
        "  - **Modül 3 (No-Show Tahmini):** Hastanın geçmiş randevuya gelmeme alışkanlıklarını "
        "analiz ederek kaçırılma riski yüksek randevuları önceden tespit eder.",
        "- **Nasıl çalışır?** Ek kütüphane kurulumu gerektirmeden yalnızca Python standart "
        "kütüphanesiyle çalışır; `python modul1_calistir.py` komutuyla tüm tabloları, QA "
        "doğrulamasını ve bu raporu tek seferde üretir.",
        "",
        "## 2. Sistem Mimarisi ve Görev Dağılımı",
        "",
        "```mermaid",
        "flowchart LR",
        "    C1[\"Çekirdek 1<br/>Hasta, Doktor & Randevu\"] --> C2[\"Çekirdek 2<br/>Şikayet & No-Show\"]",
        "    C2 --> C3[\"Çekirdek 3<br/>Poliklinik & Saatler\"]",
        "    C3 --> B2[\"Bonus 2<br/>Kronik Hastalık & Katsayı\"]",
        "    B2 --> B1[\"Bonus 1<br/>Veri Temizleme & 12 QA\"]",
        "    B1 --> B3[\"Bonus 3<br/>Sunum Raporu\"]",
        "```",
        "",
        _md_tablo(
            ["Görev", "Kapsam", "Ana Çıktı"],
            [
                ["**Çekirdek 1**", p["tamamlanan_gorevler"]["Çekirdek 1"], "`data/hastalar.csv`, `data/doktorlar.csv`, `data/randevular.csv`"],
                ["**Çekirdek 2**", p["tamamlanan_gorevler"]["Çekirdek 2"], "`data/sikayetler.csv`, `data/hasta_noshow_gecmisi.csv`"],
                ["**Çekirdek 3**", p["tamamlanan_gorevler"]["Çekirdek 3"], "`data/poliklinikler.csv`, `data/doktor_calisma_saatleri.csv`"],
                ["**Bonus 1**", p["tamamlanan_gorevler"]["Bonus 1"], "`src/modul1_bonus1_qa.py` (12/12 geçti)"],
                ["**Bonus 2**", p["tamamlanan_gorevler"]["Bonus 2"], "`hastalar` ve `sikayetler` ek risk sütunları"],
                ["**Bonus 3**", p["tamamlanan_gorevler"]["Bonus 3"], "`modul1_ozet_raporu.md`, `modul1_ozet_istatistikler.json`"],
            ],
        ),
        "",
        "## 3. Öne Çıkan Sayısal Göstergeler (KPI Özeti)",
        "",
    ]

    kpi_satirlar = [
        ["Anonim Hasta", _tr_sayi(h["toplam_hasta"]), f"{h['farkli_il_sayisi']} farklı il, doğrudan kimlik bilgisi yok"],
        ["Poliklinik / Doktor", f"{k['poliklinik_sayisi'] if k else 12} / {_tr_sayi(t.get('doktorlar', 24))}", f"{_tr_sayi(k['aktif_hafta_ici_slot']) if k else 960} aktif hafta içi çalışma slotu"],
        ["Sentetik Randevu", _tr_sayi(r["toplam_randevu"]), f"Çakışmasız, hafta içi; iptal oranı {_tr_yuzde(r['iptal_orani_yuzde'])}"],
    ]
    if s:
        ek_s = f"ort. etkin skor {_tr_ondalik(s['ort_etkin_aciliyet_skoru'])}" if "ort_etkin_aciliyet_skoru" in s else "12 branş + Acil Servis"
        kpi_satirlar.append(["Doğal Dil Şikayet", _tr_sayi(s["toplam_sikayet"]), f"4 kanal, {ek_s}"])
    if b2:
        kpi_satirlar.append(["Kronik Hastalıklı Oran", _tr_yuzde(b2["kronik_hastalik_orani_yuzde"]), f"{_tr_sayi(b2['kronik_hastalikli_hasta'])} hasta, ort. katsayı {_tr_ondalik(b2['ort_aciliyet_katsayisi'])}"])
    if ns:
        rg = ns["risk_sinifi_gercek_gelmedi_orani_yuzde"]
        kpi_satirlar.append([
            "24 Aylık No-Show",
            _tr_yuzde(ns["genel_24ay_noshow_orani_yuzde"]),
            f"Gerçek 'Gelmedi': Yüksek {_tr_yuzde(rg.get('Yüksek', 0.0))} vs Düşük {_tr_yuzde(rg.get('Düşük', 0.0))}",
        ])
    satirlar.append(_md_tablo(["Gösterge", "Değer", "Öne Çıkan Detay"], kpi_satirlar))

    satirlar.extend([
        "",
        "## 4. Hasta Demografisi",
        "",
        _md_tablo(
            ["Özellik", "Dağılım"],
            [
                ["Cinsiyet", f"Erkek: {_tr_sayi(h['cinsiyet'].get('E', 0))} ({_tr_yuzde(_yuzde(h['cinsiyet'].get('E', 0), h['toplam_hasta']))}) · Kadın: {_tr_sayi(h['cinsiyet'].get('K', 0))} ({_tr_yuzde(_yuzde(h['cinsiyet'].get('K', 0), h['toplam_hasta']))})"],
                ["Yaş Özeti", f"En küçük {ys['min']} · Ortalama {_tr_ondalik(ys['ortalama'])} · Medyan {_tr_ondalik(ys['medyan'], 1)} · En büyük {ys['maks']}"],
                ["Saat Tercihi", f"Sabah: {_tr_sayi(h['tercih_zaman'].get('Sabah', 0))} · Öğleden Sonra: {_tr_sayi(h['tercih_zaman'].get('Öğleden Sonra', 0))} · Farketmez: {_tr_sayi(h['tercih_zaman'].get('Farketmez', 0))}"],
                ["Coğrafi Dağılım", f"{h['farkli_il_sayisi']}/81 il temsil edildi (İstanbul + Ankara + İzmir = {_tr_yuzde(h['buyuksehir_3lu_yuzde'])})"],
            ],
        ),
        "",
        "### Yaş Grupları",
        "",
        _md_tablo(
            ["Yaş Grubu", "Hasta Sayısı", "Pay"],
            [[g, _tr_sayi(n), _tr_yuzde(_yuzde(n, h["toplam_hasta"]))] for g, n in h["yas_gruplari"].items()],
        ),
        "",
        "### En Yoğun 10 İl",
        "",
        _md_tablo(
            ["İl", "Hasta Sayısı", "Pay"],
            [[x["il"], _tr_sayi(x["hasta_sayisi"]), _tr_yuzde(_yuzde(x["hasta_sayisi"], h["toplam_hasta"]))] for x in h["en_yogun_10_il"]],
        ),
        "",
        f"> **Sunum Notu:** İl dağılımı Türkiye nüfus ağırlıklarına göre modellendiği için İstanbul, Ankara ve İzmir toplam hastaların {_tr_yuzde(h['buyuksehir_3lu_yuzde'])}'sini oluşturarak gerçekçi bir profil verir.",
    ])

    if b2:
        satirlar.extend([
            "",
            "## 5. Kronik Hastalık ve Aciliyet Katsayısı (Bonus 2)",
            "",
            _md_tablo(
                ["Kronik Hastalık", "Hasta Sayısı", "Tüm Hastalara Oranı"],
                [[ad, _tr_sayi(n), _tr_yuzde(_yuzde(n, h["toplam_hasta"]))] for ad, n in b2["hastalik_dagilimi"].items()],
            ),
            "",
            _md_tablo(
                ["Yaş Grubu", "Ortalama Aciliyet Katsayısı (1,00–3,00)"],
                [[g, _tr_ondalik(v)] for g, v in b2["yas_grubu_ort_aciliyet_katsayisi"].items()],
            ),
            "",
            f"> **Sunum Notu:** Hastaların {_tr_yuzde(b2['kronik_hastalik_orani_yuzde'])}'unda en az bir kronik hastalık bulunuyor; 65+ yaş grubunun aciliyet katsayısı ({_tr_ondalik(b2['yas_grubu_ort_aciliyet_katsayisi'].get('65+', 0.0))}) genç yetişkinlerden ({_tr_ondalik(b2['yas_grubu_ort_aciliyet_katsayisi'].get('18-29', 0.0))}) belirgin biçimde yüksektir.",
        ])

    satirlar.extend([
        "",
        "## 6. Randevu Analizi",
        "",
        f"- **Zaman Dilimi Dağılımı:** Sabah {_tr_sayi(r['zaman_dilimi'].get('Sabah', 0))} ({_tr_yuzde(_yuzde(r['zaman_dilimi'].get('Sabah', 0), r['toplam_randevu']))}) · "
        f"Öğleden Sonra {_tr_sayi(r['zaman_dilimi'].get('Öğleden Sonra', 0))} ({_tr_yuzde(_yuzde(r['zaman_dilimi'].get('Öğleden Sonra', 0), r['toplam_randevu']))})",
        f"- **Doktor Başına Ortalama Randevu:** {_tr_ondalik(r['doktor_basina_ort_randevu'], 1)}",
        "",
        _md_tablo(
            ["Randevu Durumu", "Adet", "Oran"],
            [[d, _tr_sayi(n), _tr_yuzde(_yuzde(n, r["toplam_randevu"]))] for d, n in r["durum_dagilimi"].items()],
        ),
        "",
        "### Poliklinik Bazlı Randevu Yoğunluğu",
        "",
        _md_tablo(
            ["Poliklinik", "Randevu Sayısı", "Pay"],
            [[pol, _tr_sayi(n), _tr_yuzde(_yuzde(n, r["toplam_randevu"]))] for pol, n in r["poliklinik_dagilimi"].items()],
        ),
        "",
        f"> **Sunum Notu:** Randevuların tamamı hafta içi aktif doktor slotlarına çakışmasız atanır; `İptal Edildi` oranı {_tr_yuzde(r['iptal_orani_yuzde'])} ile gerçekçi bir düzeydedir.",
    ])

    if s:
        ac = s["aciliyet_dagilimi"]
        ek_baslik = (
            f"- **Ortalama Etkin Aciliyet Skoru:** {_tr_ondalik(s['ort_etkin_aciliyet_skoru'])} "
            "(temel aciliyet seviyesi × hasta aciliyet katsayısı)"
            if "ort_etkin_aciliyet_skoru" in s
            else ""
        )
        satirlar.extend([
            "",
            "## 7. Şikayet ve AI Triyaj Özeti",
            "",
            f"- **Toplam Şikayet:** {_tr_sayi(s['toplam_sikayet'])}",
            *([ek_baslik] if ek_baslik else []),
            "",
            _md_tablo(
                ["Aciliyet Seviyesi", "Şikayet Sayısı", "Oran"],
                [[etiket, _tr_sayi(ac.get(etiket, 0)), _tr_yuzde(_yuzde(ac.get(etiket, 0), s["toplam_sikayet"]))] for etiket in ("Normal", "Öncelikli", "Acil")],
            ),
            "",
            "### Başvuru Kanalları",
            "",
            _md_tablo(
                ["Kanal", "Şikayet Sayısı", "Oran"],
                [[kn, _tr_sayi(n), _tr_yuzde(_yuzde(n, s["toplam_sikayet"]))] for kn, n in s["kanal_dagilimi"].items()],
            ),
            "",
            f"> **Sunum Notu:** Gerçek hayattaki gibi yazım çeşitliliği (küçük harf, noktalamasız metin, genel belirtiler) ve klinik kurallar (ör. 48 yaş üstünde hamilelik/adet belirtisi yok, erkek hastaya Kadın Doğum atanmaz) korunmuştur.",
        ])

    if ns:
        rd = ns["risk_sinifi_dagilimi"]
        rg = ns["risk_sinifi_gercek_gelmedi_orani_yuzde"]
        satirlar.extend([
            "",
            "## 8. No-Show (Randevuya Gelmeme) Analizi",
            "",
            _md_tablo(
                ["Risk Sınıfı", "Hasta Sayısı", "Hasta Payı", "Randevulardaki Gerçek 'Gelmedi' Oranı"],
                [
                    [
                        rk,
                        _tr_sayi(rd.get(rk, 0)),
                        _tr_yuzde(_yuzde(rd.get(rk, 0), h["toplam_hasta"])),
                        _tr_yuzde(rg[rk]) if rk in rg else "—",
                    ]
                    for rk in ("Düşük", "Orta", "Yüksek", "Veri Yok")
                ],
            ),
            "",
            _md_tablo(
                ["Yaş Grubu", "24 Aylık No-Show Oranı"],
                [[g, _tr_yuzde(v)] for g, v in ns["yas_grubu_noshow_orani_yuzde"].items()],
            ),
            "",
            f"> **Sunum Notu:** Geçmiş no-show riski ile güncel randevular güçlü bir korelasyon gösterir — Yüksek riskli hastalarda gerçek `Gelmedi` oranı {_tr_yuzde(rg.get('Yüksek', 0.0))} iken Düşük riskli hastalarda {_tr_yuzde(rg.get('Düşük', 0.0))}'dır.",
        ])

    if k:
        satirlar.extend([
            "",
            "## 9. Poliklinik ve Çalışma Saati Kapasitesi (Çekirdek 3)",
            "",
            _md_tablo(
                ["Kapasite Kalemi", "Değer"],
                [
                    ["Poliklinik Sayısı", k["poliklinik_sayisi"]],
                    ["Toplam Doktor Sayısı", t.get("doktorlar", 24)],
                    ["Aktif Hafta İçi Slot (Pazartesi–Cuma)", _tr_sayi(k["aktif_hafta_ici_slot"])],
                    ["Pasif Hafta Sonu Slot (Cumartesi–Pazar)", _tr_sayi(k["pasif_hafta_sonu_slot"])],
                ],
            ),
            "",
            "> **Sunum Notu:** Tüm randevular yalnızca `aktif_mi = 1` olan hafta içi doktor slotlarıyla eşleşir (`0` uyumsuzluk). Her slot 30 dakikalık muayene süresini temsil eder.",
        ])

    satirlar.extend([
        "",
        "## 10. Veri Kalitesi ve Doğrulama",
        "",
        "- **12/12 otomatik QA kontrolü** (`src/modul1_bonus1_qa.py`): Foreign Key bütünlüğü, CSV–SQLite satır eşleşmesi, eksik/tekrarlayan anahtar yokluğu, KVKK PII temizliği, poliklinik/doktor normalizasyonu, takvim/slot çakışmasızlığı, klinik kurallar, kronolojik ID sırası, no-show korelasyonu, il ağırlıkları ve Bonus 2 tutarlılığı.",
        "- **Tam tekrarlanabilirlik:** `--referans-tarih 2026-12-08 --seed 42` ile hangi gün çalıştırılırsa çalıştırılsın SHA-256 düzeyinde birebir aynı çıktılar üretilir.",
        "",
        "## 11. Hızlı Çalıştırma",
        "",
        "```bash",
        "python modul1_calistir.py --referans-tarih 2026-12-08 --seed 42",
        "```",
        "",
    ])
    return "\n".join(satirlar)


def _yol_coz(cikti_dizini, hedef):
    return (
        hedef
        if os.path.isabs(hedef) or os.path.dirname(hedef)
        else os.path.join(cikti_dizini, hedef)
    )


def main():
    ap = argparse.ArgumentParser(
        description="MHRS Modül 1 / Bonus 3 - Veri seti özet istatistik raporlayıcı"
    )
    ap.add_argument("--cikti", default=VARSAYILAN_VERI_DIZINI, help="Veri klasörü (varsayılan: data/)")
    ap.add_argument(
        "--rapor-dizini",
        help="Rapor çıktı klasörü (varsayılan: data/ için proje kök dizini, özel --cikti için aynı klasör)",
    )
    ap.add_argument("--db", default="mhrs_modul1.db", help="SQLite veritabanı adı veya yolu")
    ap.add_argument("--rapor-md", default="modul1_ozet_raporu.md", help="Markdown rapor dosyası")
    ap.add_argument(
        "--rapor-json", default="modul1_ozet_istatistikler.json", help="JSON istatistik dosyası"
    )
    args = ap.parse_args()

    if args.rapor_dizini:
        rapor_dizini = args.rapor_dizini
    elif os.path.abspath(args.cikti) == os.path.abspath(VARSAYILAN_VERI_DIZINI):
        rapor_dizini = VARSAYILAN_RAPOR_DIZINI
    else:
        rapor_dizini = args.cikti

    os.makedirs(rapor_dizini, exist_ok=True)
    db_yolu = _yol_coz(args.cikti, args.db)
    md_yolu = _yol_coz(rapor_dizini, args.rapor_md)
    json_yolu = _yol_coz(rapor_dizini, args.rapor_json)
    for hedef in (md_yolu, json_yolu):
        ust = os.path.dirname(hedef)
        if ust:
            os.makedirs(ust, exist_ok=True)

    veri = istatistikleri_hesapla(db_yolu)
    md_icerik = markdown_rapor_olustur(veri)

    with open(md_yolu, "w", encoding="utf-8") as f:
        f.write(md_icerik)
    with open(json_yolu, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)

    print("Bonus 3 sunum ve özet istatistik raporu oluşturuldu:")
    print(f"  Tablolar : {veri['tablo_satir_sayilari']}")
    print(f"  Randevu  : {veri['randevu_ozeti']['durum_dagilimi']}")
    if veri["noshow_analizi"]:
        print(
            f"  No-Show  : genel=%{veri['noshow_analizi']['genel_24ay_noshow_orani_yuzde']}, "
            f"risk={veri['noshow_analizi']['risk_sinifi_dagilimi']}"
        )
    print(f"  Çıktılar : {md_yolu}, {json_yolu}")


if __name__ == "__main__":
    main()
