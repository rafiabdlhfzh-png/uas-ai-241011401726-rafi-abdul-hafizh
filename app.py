"""Sistem Pakar Deteksi Dini Penyakit Musiman (Forward Chaining + Certainty Factor).

Jalankan:  streamlit run app.py
Seluruh pengetahuan (gejala, aturan, penyakit) dibaca dari folder data/*.csv,
sehingga bidan atau dokter dapat memvalidasi dan mengubah aturan tanpa menyentuh kode.
"""
from datetime import date
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA = Path(__file__).parent / "data"
KEPARAHAN = {"Ringan": 0.4, "Sedang": 0.7, "Berat": 1.0}  # CF dari pengguna
KEBALIK = {0.4: "Ringan", 0.7: "Sedang", 1.0: "Berat"}
USIA = ["Balita (<5 th)", "Anak (5-17 th)", "Dewasa (18-59 th)", "Lansia (60+ th)", "Ibu hamil"]
RISIKO_TINGGI = {"Balita (<5 th)", "Lansia (60+ th)", "Ibu hamil"}
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
URGENSI = {
    "darurat": ("bahaya", "Segera ke IGD atau puskesmas terdekat",
                "Gejala yang dipilih memuat tanda bahaya (misalnya kejang, sesak, syok, atau perdarahan). Jangan menunggu di rumah."),
    "periksa": ("waspada", "Periksakan ke puskesmas hari ini",
                "Pola gejala atau kelompok usia ini perlu dinilai tenaga kesehatan, termasuk tes darah bila diperlukan."),
    "mandiri": ("aman", "Rawat di rumah sambil dipantau",
                "Gejala tergolong ringan. Lakukan penanganan awal di bawah dan pantau 2-3 hari. Ke puskesmas bila memburuk."),
}
IKON_URGENSI = {"bahaya": "🚨", "waspada": "🏥", "aman": "🏠"}
IKON_KATEGORI = {"Demam & kondisi umum": "🌡️", "Pernapasan": "🫁", "Nyeri tubuh": "💪",
                 "Kulit & perdarahan": "🩸", "Pencernaan": "🍽️", "Tanda bahaya": "🚨"}
IKON_P = {"P01": "🤒", "P05": "🤧", "P02": "🦟", "P03": "🥣", "P04": "💧"}
WARNA_P = {"P01": "#1F7A8C", "P05": "#6FA85A", "P02": "#E4572E", "P03": "#D99A00", "P04": "#7B4B94"}
PENDEK_P = {"P01": "Flu", "P05": "Pilek", "P02": "DBD", "P03": "Tifus", "P04": "Diare"}


# ============================ MESIN INFERENSI ============================
def siapkan_aturan(df):
    """CSV aturan -> daftar (kode, level, premis, hasil, cf) terurut menurut level."""
    return sorted(((r.kode, int(r.level), tuple(r.premis.split("&")), r.hasil, float(r.cf))
                   for r in df.itertuples()), key=lambda a: a[1])


def forward_chaining(fakta, aturan):
    """Forward chaining berlapis: gejala -> kondisi -> penyakit -> urgensi.

    Satu level diproses tuntas sebelum level berikutnya, sehingga CF tiap fakta
    sudah final (semua bukti terakumulasi) saat dipakai sebagai premis.
    CF aturan = min(CF premis) x CF pakar; beberapa aturan ke hasil yang sama digabung
    dengan CF baru = CF lama + CF aturan x (1 - CF lama).
    """
    memori, jejak = dict(fakta), []
    for level in sorted({a[1] for a in aturan}):
        baru = {}
        for kode, lv, premis, hasil, cf in aturan:
            if lv != level or not all(p in memori for p in premis):
                continue
            nilai = min(memori[p] for p in premis) * cf
            lama = baru.get(hasil, 0.0)
            baru[hasil] = lama + nilai * (1 - lama)
            jejak.append((level, kode, " & ".join(premis), hasil, nilai, baru[hasil]))
        memori.update(baru)
    return memori, jejak


def diagnosa(fakta, aturan):
    memori, jejak = forward_chaining(fakta, aturan)
    ranking = sorted(((k, v) for k, v in memori.items() if k.startswith("P")), key=lambda x: -x[1])
    return memori, jejak, ranking


def tentukan_urgensi(memori, ranking, usia):
    teratas = ranking[0][1] if ranking else 0
    if memori.get("U01", 0) >= 0.5:
        return "darurat"
    if memori.get("U02", 0) >= 0.45 or (usia in RISIKO_TINGGI and teratas >= 0.4):
        return "periksa"
    return "mandiri"


def parse_fakta(teks):
    return {k: float(v) for k, v in (s.split("=") for s in teks.split(";"))}


def evaluasi(kasus, aturan):
    baris = []
    for r in kasus.itertuples():
        _, _, ranking = diagnosa(parse_fakta(r.gejala), aturan)
        pred = ranking[0][0] if ranking else "-"
        baris.append({"id": r.id, "gejala": r.gejala, "acuan": r.diagnosis_acuan, "prediksi": pred,
                      "benar": pred == r.diagnosis_acuan})
    return pd.DataFrame(baris)


@st.cache_data
def muat():
    nama = ["gejala", "kondisi", "penyakit", "aturan", "kasus_uji", "tren_musiman"]
    return {n: pd.read_csv(DATA / f"{n}.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig") for n in nama}


# ============================ GAYA TAMPILAN ============================
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');
:root{--ink:#12302E;--soft:#4C6B66;--teal:#0E7C7B;--deep:#0A4A49;--cream:#FBF6EA;--line:#E8E0CC;--sun:#F6B93B;
--coral:#F26B4F;--mint:#DCEFE7;--bahaya:#C8372D;--waspada:#C27A12;--aman:#2F855A;
--disp:'Bricolage Grotesque','Poppins','Inter',sans-serif}
html,body,.stApp,.stApp p,.stApp label,.stApp li,.stApp button,.stApp input,.stApp [data-testid="stMarkdownContainer"]{
 font-family:'Plus Jakarta Sans','Inter','Poppins',sans-serif}
.stApp{color:var(--ink);background:var(--cream);background-image:radial-gradient(rgba(14,124,123,.08) 1.2px,transparent 1.5px);background-size:22px 22px}
#MainMenu,footer,header[data-testid="stHeader"]{visibility:hidden;height:0}
.block-container{padding-top:1.2rem;max-width:1200px}

/* ---------- hero ---------- */
.hero{position:relative;overflow:hidden;display:grid;grid-template-columns:1.2fr .95fr;gap:24px;align-items:center;
 background:linear-gradient(135deg,#0A4A49 0%,#0E7C7B 100%);color:#EAF6F2;border-radius:30px;padding:42px 46px;margin-bottom:16px;
 box-shadow:0 22px 44px -22px rgba(10,74,73,.7)}
.hero::before{content:"";position:absolute;right:-80px;top:-120px;width:380px;height:380px;border-radius:50%;
 background:radial-gradient(circle,rgba(246,185,59,.38),transparent 65%)}
.hero::after{content:"";position:absolute;left:-70px;bottom:-130px;width:300px;height:300px;border-radius:50%;border:46px solid rgba(255,255,255,.05)}
.hero>div{position:relative;z-index:1}
.eyebrow{display:inline-flex;gap:8px;align-items:center;font-size:.74rem;font-weight:700;letter-spacing:.09em;text-transform:uppercase;
 color:#C6EEE2;background:rgba(255,255,255,.11);padding:6px 14px;border-radius:999px;margin-bottom:18px}
.eyebrow i{width:8px;height:8px;border-radius:50%;background:var(--sun);display:inline-block}
.jh{font:800 2.85rem/1.06 var(--disp);letter-spacing:-.03em;color:#fff;margin:0 0 14px;max-width:560px}
.jh em{font-style:normal;color:var(--deep);background:var(--sun);padding:0 .2em;border-radius:12px;
 -webkit-box-decoration-break:clone;box-decoration-break:clone}
.hp{color:#BFE3D9;line-height:1.6;max-width:520px;margin:0 0 22px;font-size:1rem}
.stat{display:inline-flex;align-items:baseline;gap:7px;margin:0 8px 8px 0;padding:8px 16px;border-radius:999px;
 background:rgba(255,255,255,.1);font-size:.85rem;color:#D9F1EA;border:1px solid rgba(255,255,255,.12)}
.stat b{color:var(--sun);font:800 1.2rem var(--disp)}
.art{position:relative;height:262px}
.art svg{position:absolute;left:-10px;top:58px;width:105%;height:120px;opacity:.55}
.mini{position:absolute;display:flex;align-items:center;gap:12px;background:#fff;color:var(--ink);border-radius:18px;padding:12px 16px;
 width:276px;box-shadow:0 16px 34px -12px rgba(0,0,0,.45)}
.mini .ic{font-size:1.7rem}.mini b{display:block;font-size:.86rem}
.mini .bar{height:7px;border-radius:5px;background:#E6EFEB;margin-top:7px;width:128px;overflow:hidden}
.mini .bar u{display:block;height:100%;border-radius:5px}
.mini em{font:800 1.3rem var(--disp);font-style:normal;margin-left:auto}
.m1{top:4px;left:8px;transform:rotate(-3deg)}.m2{top:92px;right:-6px;transform:rotate(2.5deg)}
.m3{top:178px;left:30px;transform:rotate(-1.5deg);background:var(--bahaya);color:#fff}
.m3 b{font-size:.92rem}.m3 small{opacity:.85;font-size:.74rem}
.ilus{position:absolute;right:4px;bottom:-4px;font-size:.66rem;letter-spacing:.1em;text-transform:uppercase;color:#9CCFC3}

/* ---------- strip ---------- */
.strip{display:grid;grid-template-columns:1fr 1.4fr;gap:12px;margin-bottom:18px}
.musim,.catatan{border-radius:18px;padding:13px 18px;font-size:.88rem;line-height:1.5;display:flex;gap:12px;align-items:center}
.musim{background:#fff;border:1px solid var(--line)}
.musim .ic,.catatan .ic{font-size:1.5rem}
.musim b{color:var(--coral)}
.catatan{background:#FFF3D1;border:1px solid #F3DC9A;color:#5C4510}

/* ---------- tab ---------- */
[role="tablist"],.stTabs [data-baseweb="tab-list"]{gap:6px !important;background:#fff !important;padding:6px !important;border-radius:999px !important;
 border:1px solid var(--line) !important;width:fit-content !important;margin-bottom:12px}
[role="tab"],.stTabs [data-baseweb="tab"]{height:auto !important;padding:9px 20px !important;border-radius:999px !important;font-weight:700;color:var(--soft);background:transparent}
[role="tab"][aria-selected="true"]{background:var(--deep) !important;color:#fff !important}
[role="tab"][aria-selected="true"] *{color:#fff !important}
[role="tab"]{border:0 !important;box-shadow:none !important;outline:0}
.react-aria-SelectionIndicator{display:none !important}
[role="tab"]::after,[role="tab"]::before,[role="tablist"]::after,[role="tablist"]::before{display:none !important}
[role="tablist"] [aria-hidden="true"],[data-baseweb="tab-highlight"],[data-baseweb="tab-border"]{display:none !important}

/* ---------- kontrol ---------- */
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:24px;border-color:var(--line);background:#fff;box-shadow:0 14px 34px -22px rgba(18,48,46,.45)}
button[data-variant="pills"],button[data-testid="stBaseButton-pills"],button[data-testid="stBaseButton-pillsActive"]{border-radius:999px !important;border:1.5px solid var(--line) !important;
 background:#fff;font-weight:600;padding:.28rem .95rem;transition:all .15s}
button[data-variant="pills"]:hover{border-color:var(--teal) !important;color:var(--teal);transform:translateY(-1px)}
button[data-variant="pills"][data-selected="true"],button[data-testid="stBaseButton-pillsActive"]{background:var(--teal) !important;border-color:var(--teal) !important;
 box-shadow:0 6px 14px -6px rgba(14,124,123,.7)}
button[data-variant="pills"][data-selected="true"] *,button[data-testid="stBaseButton-pillsActive"] *{color:#fff !important}
button[data-variant="segmented_control"],button[data-testid="stBaseButton-segmented_control"]{font-weight:600}
button[data-variant="segmented_control"][data-selected="true"],button[data-testid="stBaseButton-segmented_controlActive"]{background:var(--deep) !important;border-color:var(--deep) !important}
button[data-variant="segmented_control"][data-selected="true"] *,button[data-testid="stBaseButton-segmented_controlActive"] *{color:#fff !important}
div.stButton>button,div.stDownloadButton>button{border-radius:999px;font-weight:700;border:1.5px dashed var(--teal);background:#F4FAF7;color:var(--deep)}
div.stButton>button:hover,div.stDownloadButton>button:hover{background:var(--teal);color:#fff;border-style:solid}
div.stButton>button:hover p{color:#fff}
[data-testid="stExpander"]{border-radius:18px;border:1px solid var(--line);background:#fff;overflow:hidden}

/* ---------- langkah ---------- */
.stepper{display:flex;align-items:center;gap:10px;margin:2px 0 16px;flex-wrap:wrap}
.stp{display:flex;align-items:center;gap:10px;background:#fff;border:1.5px solid var(--line);border-radius:999px;padding:6px 18px 6px 6px;
 font-weight:700;font-size:.85rem;color:var(--soft)}
.stp i{font-style:normal;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;background:var(--mint);color:var(--deep);font-weight:800}
.stp.on{border-color:var(--teal);color:var(--ink)}.stp.on i{background:var(--teal);color:#fff}
.stp.ok i{background:var(--aman);color:#fff}.stp.ok{color:var(--ink)}
.sl{flex:none;width:34px;height:2px;background:repeating-linear-gradient(90deg,#CDBF9B 0 6px,transparent 6px 12px)}
.langkah{display:flex;gap:12px;align-items:center;margin:8px 0 12px}
.langkah .no{width:36px;height:36px;border-radius:13px;background:var(--deep);color:var(--sun);display:grid;place-items:center;font:800 1.05rem var(--disp);flex:none}
.langkah b{display:block;font:700 1.12rem var(--disp);letter-spacing:-.01em}
.langkah small{color:var(--soft);font-size:.82rem}
.kat{display:flex;align-items:center;gap:8px;margin:16px 0 6px;font-weight:700;font-size:.78rem;color:var(--deep);text-transform:uppercase;letter-spacing:.08em}
.kat .n{margin-left:auto;background:var(--teal);color:#fff;border-radius:999px;font-size:.72rem;padding:1px 10px;letter-spacing:0}
.kat.bhy{color:var(--bahaya)}
.kecil{font-size:.82rem;color:var(--soft);margin:2px 0 8px}

/* ---------- hasil ---------- */
.banner{display:flex;gap:16px;align-items:center;border-radius:22px;padding:18px 22px;margin-bottom:14px;color:#fff;box-shadow:0 18px 30px -20px rgba(0,0,0,.6)}
.banner .ico{font-size:2.1rem;background:rgba(255,255,255,.2);width:62px;height:62px;border-radius:19px;display:grid;place-items:center;flex:none}
.banner small{opacity:.85;text-transform:uppercase;letter-spacing:.1em;font-size:.68rem;font-weight:700}
.banner .t{font:800 1.3rem/1.2 var(--disp);margin:2px 0 4px}.banner .d{opacity:.95;line-height:1.5;font-size:.9rem}
.banner.bahaya{background:linear-gradient(120deg,#B92D24,#E5583F)}
.banner.waspada{background:linear-gradient(120deg,#B5700C,#E3A12B)}
.banner.aman{background:linear-gradient(120deg,#1F7653,#3BA67A)}
.kartu{background:#fff;border:1px solid var(--line);border-radius:22px;padding:20px 22px;margin-bottom:14px;box-shadow:0 12px 28px -22px rgba(18,48,46,.6)}
.utama{display:flex;gap:22px;align-items:center}
.ring{--p:0;--c:var(--teal);flex:none;width:122px;height:122px;border-radius:50%;display:grid;place-items:center;
 background:conic-gradient(var(--c) calc(var(--p)*1%),#E8EFEB 0)}
.ring::before{content:"";grid-area:1/1;width:94px;height:94px;border-radius:50%;background:#fff}
.ring span{grid-area:1/1;font:800 1.55rem var(--disp)}
.lbl{font-size:.7rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--soft)}
.nm{font:800 1.5rem/1.15 var(--disp);letter-spacing:-.02em;margin:3px 0 6px}
.rg{color:#3C5B56;line-height:1.5;font-size:.92rem}
.chip{display:inline-block;background:var(--mint);color:var(--deep);border-radius:12px;padding:6px 11px;font-size:.82rem;margin-top:9px;line-height:1.45}
.rk{display:grid;grid-template-columns:34px 1fr 52px;gap:4px 10px;align-items:center;margin-top:12px}
.rk .ik{font-size:1.3rem;grid-row:1/3;text-align:center}.rk .n{font-weight:600;font-size:.9rem}.rk .v{font:800 1rem var(--disp);text-align:right}
.rk .bt{grid-column:2/4;height:9px;background:#EEF2EF;border-radius:6px;overflow:hidden}.rk .bt i{display:block;height:100%;border-radius:6px}
.kt{display:flex;align-items:center;gap:9px;font:700 1.05rem var(--disp);margin-bottom:6px}
.kt .b{width:30px;height:30px;border-radius:10px;display:grid;place-items:center;background:var(--mint);font-size:1rem}
.cek{list-style:none;padding:0;margin:0}
.cek li{position:relative;padding:8px 0 8px 34px;border-bottom:1px dashed var(--line);line-height:1.45;font-size:.9rem}
.cek li:last-child{border:0}
.cek li::before{content:"✓";position:absolute;left:0;top:8px;width:23px;height:23px;border-radius:50%;display:grid;place-items:center;
 font-size:.74rem;font-weight:800;background:var(--mint);color:var(--aman)}
.cek.no li::before{content:"✕";background:#FBE3DF;color:var(--bahaya)}
.cek.go li::before{content:"➜";background:#FCEFD0;color:var(--waspada)}
.dua{display:grid;grid-template-columns:1fr 1fr;gap:14px}.dua .kartu{margin-bottom:0}
.kosong{background:#fff;border:2px dashed #CBDDD4;border-radius:26px;padding:34px 28px 26px;text-align:center}
.kosong .big{font-size:2.8rem}.kosong .t{font:800 1.45rem var(--disp);letter-spacing:-.02em;margin:6px 0 6px}
.kosong .s{color:var(--soft);line-height:1.55;max-width:420px;margin:0 auto}
.galeri{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:20px;text-align:left}
.gk{border-radius:16px;padding:12px 14px;background:var(--cream);border-left:6px solid var(--c);font-size:.8rem;line-height:1.4;color:var(--soft)}
.gk b{display:block;color:var(--ink);font-size:.9rem;margin-bottom:2px}

/* ---------- tab musim ---------- */
.judul-s{font:800 1.5rem var(--disp);letter-spacing:-.02em;margin:6px 0 2px}.sub-s{color:var(--soft);margin-bottom:14px;font-size:.92rem}
.waspada3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:16px}
.wk{background:#fff;border:1px solid var(--line);border-top:7px solid var(--c);border-radius:20px;padding:16px 18px;box-shadow:0 12px 28px -22px rgba(18,48,46,.6)}
.wk .r{font:800 .72rem var(--disp);letter-spacing:.1em;color:var(--c);text-transform:uppercase}
.wk .n{font:800 1.18rem var(--disp);margin:4px 0}.wk .k{color:var(--soft);font-size:.82rem;line-height:1.45}
.wk .big{font:800 2rem var(--disp);color:var(--c)}
.hm{background:#fff;border:1px solid var(--line);border-radius:22px;padding:18px 20px;margin-bottom:16px;overflow-x:auto}
.hm-row{display:grid;grid-template-columns:190px repeat(12,minmax(34px,1fr)) 74px;gap:5px;align-items:center;margin-bottom:5px;min-width:760px}
.hm-row .nm2{font-weight:700;font-size:.86rem;display:flex;gap:8px;align-items:center}
.hm-row .cell{height:38px;border-radius:10px;display:grid;place-items:center;font-weight:700;font-size:.8rem}
.hm-row .cell.now{box-shadow:0 0 0 2.5px var(--ink)}
.hm-head span{text-align:center;font-size:.74rem;font-weight:700;color:var(--soft);text-transform:uppercase;letter-spacing:.06em}
.hm-head span.now{background:var(--ink);color:#fff;border-radius:999px;padding:3px 0}
.hm-row .pk{font-size:.74rem;font-weight:700;text-align:center;border-radius:999px;background:var(--cream);padding:5px 0}

/* ---------- tab akurasi ---------- */
.kpi{display:grid;grid-template-columns:1.1fr 1fr 1fr 1fr;gap:14px;margin-bottom:16px}
.k1{background:linear-gradient(135deg,#0A4A49,#0E7C7B);color:#fff;border-radius:24px;padding:20px 22px;display:flex;gap:18px;align-items:center}
.k1 .ring{width:104px;height:104px;background:conic-gradient(var(--sun) calc(var(--p)*1%),rgba(255,255,255,.18) 0)}
.k1 .ring::before{width:78px;height:78px;background:#0B5655}.k1 .ring span{color:#fff;font-size:1.3rem}
.k1 .l{font-size:.7rem;letter-spacing:.1em;text-transform:uppercase;opacity:.8;font-weight:700}.k1 .t{font:800 1.3rem var(--disp)}
.k2{background:#fff;border:1px solid var(--line);border-radius:24px;padding:20px 22px}
.k2 .l{font-size:.7rem;letter-spacing:.1em;text-transform:uppercase;color:var(--soft);font-weight:700}
.k2 .v{font:800 2.5rem/1.1 var(--disp);margin-top:6px}.k2 small{color:var(--soft)}
.dua-s{display:grid;grid-template-columns:1.25fr 1fr;gap:14px;margin-bottom:14px}.dua-s .kartu{margin-bottom:0}
.cm{display:grid;gap:5px;align-items:center;font-size:.8rem}
.cm .h{font-weight:700;text-align:center;color:var(--soft);font-size:.72rem;line-height:1.2}
.cm .rw{font-weight:700;font-size:.8rem}
.cm .c{height:40px;border-radius:10px;display:grid;place-items:center;font-weight:800}
.tbl{width:100%;border-collapse:collapse;font-size:.84rem}
.tbl th{text-align:left;color:var(--soft);font-size:.7rem;letter-spacing:.08em;text-transform:uppercase;padding:6px 8px;border-bottom:2px solid var(--line)}
.tbl td{padding:9px 8px;border-bottom:1px dashed var(--line);vertical-align:top}
.tag{display:inline-block;border-radius:999px;padding:2px 10px;font-weight:700;font-size:.76rem;color:#fff}

/* ---------- tab basis pengetahuan ---------- */
.flow{display:grid;grid-template-columns:1fr 70px 1fr 70px 1fr 70px 1fr;align-items:stretch;margin:8px 0 18px}
.node{background:#fff;border:1.5px solid var(--line);border-radius:22px;padding:16px;text-align:center;box-shadow:0 12px 26px -20px rgba(18,48,46,.7)}
.node .e{font-size:1.9rem}.node .nn{font:800 1.8rem var(--disp);color:var(--teal);line-height:1.1}.node b{display:block;font-size:.92rem}.node small{color:var(--soft);font-size:.76rem}
.arrow{text-align:center;color:var(--soft);font-size:.7rem;font-weight:700;line-height:1.3}.arrow i{display:block;font-style:normal;font-size:1.5rem;color:var(--sun)}
.rumus{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;margin-bottom:16px}
.rm{background:var(--deep);color:#DDF3EC;border-radius:20px;padding:18px 20px;font-size:.84rem;line-height:1.55}
.rm b{display:block;color:var(--sun);font:700 .74rem var(--disp);letter-spacing:.1em;text-transform:uppercase;margin-bottom:6px}
.rm code{display:block;background:rgba(255,255,255,.1);color:#fff;border-radius:10px;padding:8px 10px;margin-top:6px;font-size:.78rem;white-space:normal}
.urg3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:18px}
.ug{border-radius:20px;padding:16px 18px;color:#fff;font-size:.84rem;line-height:1.5}
.ug b{display:block;font:800 1.05rem var(--disp);margin-bottom:4px}
.ug.bahaya{background:var(--bahaya)}.ug.waspada{background:var(--waspada)}.ug.aman{background:var(--aman)}
.foot{text-align:center;color:var(--soft);font-size:.8rem;margin:24px 0 8px}
@media(max-width:900px){.hero,.strip,.kpi,.dua-s,.rumus,.urg3,.waspada3,.dua,.galeri{grid-template-columns:1fr}.art{display:none}
 .jh{font-size:2rem}.hero{padding:28px 24px}.flow{grid-template-columns:1fr}.arrow{padding:6px 0}.utama{flex-direction:column;align-items:flex-start}}
</style>
"""


# ============================ KOMPONEN HTML ============================
def esc(x):
    return escape(str(x), quote=True)


def rgba(hex_, a):
    h = hex_.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{a})"


def html(teks):
    st.markdown(teks, unsafe_allow_html=True)


def daftar(teks, kelas=""):
    return f'<ul class="cek {kelas}">' + "".join(f"<li>{esc(t)}</li>" for t in teks.split("|")) + "</ul>"


def langkah(no, judul, sub):
    html(f'<div class="langkah"><span class="no">{no}</span><div><b>{esc(judul)}</b><small>{esc(sub)}</small></div></div>')


def hero(n_gejala, n_aturan, n_penyakit, bulan_teratas):
    html(f"""<div class="hero"><div>
<div class="eyebrow"><i></i>Sistem pakar · Forward Chaining + Certainty Factor</div>
<div class="jh">Kenali gejala <em>penyakit musiman</em> lebih dini, bertindak lebih tepat.</div>
<div class="hp">Pilih gejala yang dialami, lalu sistem menelusuri aturan pakar dan menunjukkan dugaan penyakit, penanganan awal di rumah, serta kapan harus ke puskesmas.</div>
<span class="stat"><b>{n_gejala}</b>gejala</span><span class="stat"><b>{n_aturan}</b>aturan pakar</span><span class="stat"><b>{n_penyakit}</b>penyakit</span><span class="stat"><b>3</b>level inferensi</span>
</div><div class="art">
<svg viewBox="0 0 400 120" fill="none"><path d="M0 62 H70 L84 62 L96 18 L112 106 L126 40 L136 62 H215 L229 62 L241 26 L257 100 L271 44 L281 62 H400" stroke="#F6B93B" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>
<div class="mini m1"><span class="ic">🦟</span><div><b>Demam Berdarah</b><div class="bar"><u style="width:91%;background:#E4572E"></u></div></div><em>91%</em></div>
<div class="mini m2"><span class="ic">🤒</span><div><b>Influenza</b><div class="bar"><u style="width:64%;background:#1F7A8C"></u></div></div><em>64%</em></div>
<div class="mini m3"><span class="ic">🚨</span><div><b>Segera ke IGD</b><small>Tanda bahaya terdeteksi</small></div></div>
<div class="ilus">ilustrasi tampilan hasil</div></div></div>
<div class="strip"><div class="musim"><span class="ic">📅</span><div>Bulan <b>{BULAN[date.today().month - 1]}</b>: penyakit paling sering muncul adalah <b>{esc(bulan_teratas)}</b>. Lihat tab <i>Pola musiman</i>.</div></div>
<div class="catatan"><span class="ic">⚠️</span><div>Membantu deteksi dini, <b>bukan pengganti dokter</b>. Aturan masih perlu divalidasi bidan atau dokter puskesmas setempat.</div></div></div>""")


def stepper(ada_gejala):
    s2 = "ok" if ada_gejala else "on"
    s3 = "on" if ada_gejala else ""
    html(f'<div class="stepper"><div class="stp ok"><i>1</i>Pilih usia</div><div class="sl"></div>'
         f'<div class="stp {s2}"><i>{"✓" if ada_gejala else "2"}</i>Pilih gejala</div><div class="sl"></div>'
         f'<div class="stp {s3}"><i>3</i>Baca hasil</div></div>')


def kosong(info_p):
    kartu = "".join(f'<div class="gk" style="--c:{WARNA_P.get(k, "#0E7C7B")}"><b>{IKON_P.get(k, "")} {esc(p["nama"])}</b>{esc(p["ciri_khas"])}</div>'
                    for k, p in info_p.items())
    html(f'<div class="kosong"><div class="big">🩺</div><div class="t">Hasil muncul di sini</div>'
         f'<div class="s">Pilih minimal satu gejala di panel kiri, atau tekan salah satu <b>contoh kasus</b>. Hasil dihitung otomatis.</div>'
         f'<div class="lbl" style="margin-top:20px">Penyakit yang dikenali sistem</div><div class="galeri">{kartu}</div></div>')


def panel_hasil(fakta, usia, aturan, nama_g, info_p):
    memori, jejak, ranking = diagnosa(fakta, aturan)
    urg = tentukan_urgensi(memori, ranking, usia)
    kelas, judul, isi = URGENSI[urg]
    tambahan = " Kelompok usia ini lebih rentan, jadi ambang kewaspadaan diturunkan." if (
        urg == "periksa" and usia in RISIKO_TINGGI and memori.get("U02", 0) < 0.45) else ""
    html(f'<div class="banner {kelas}"><div class="ico">{IKON_URGENSI[kelas]}</div><div><small>Tingkat urgensi</small>'
         f'<div class="t">{esc(judul)}</div><div class="d">{esc(isi + tambahan)}</div></div></div>')

    if not ranking or ranking[0][1] < 0.3:
        html('<div class="kartu"><div class="nm">🔍 Belum cukup spesifik</div><div class="rg">Gejala yang dipilih belum cocok kuat dengan satu penyakit. '
             'Tambahkan gejala lain bila ada, dan tetap pantau kondisi pasien.</div></div>')
    else:
        kode, cf = ranking[0]
        p = info_p[kode]
        warna = "var(--bahaya)" if urg == "darurat" else WARNA_P.get(kode, "var(--teal)")
        html(f'<div class="kartu utama"><div class="ring" style="--p:{cf * 100:.0f};--c:{warna}"><span>{cf * 100:.0f}%</span></div>'
             f'<div><div class="lbl">Dugaan terkuat</div><div class="nm">{IKON_P.get(kode, "")} {esc(p["nama"])}</div>'
             f'<div class="rg">{esc(p["ringkasan"])}</div><div class="chip"><b>Ciri khas:</b> {esc(p["ciri_khas"])}</div></div></div>')
        baris = "".join(f'<div class="rk"><span class="ik">{IKON_P.get(k, "")}</span><span class="n">{esc(info_p[k]["nama"])}</span><span class="v">{v * 100:.0f}%</span>'
                        f'<div class="bt"><i style="width:{v * 100:.0f}%;background:{WARNA_P.get(k, "#0E7C7B")}"></i></div></div>'
                        for k, v in ranking if v > 0.05)
        html(f'<div class="kartu"><div class="kt"><span class="b">📊</span>Perbandingan semua dugaan</div>{baris}</div>')
        html(f'<div class="kartu"><div class="kt"><span class="b">🏠</span>Penanganan awal di rumah</div>{daftar(p["penanganan_awal"])}</div>')
        html(f'<div class="dua"><div class="kartu"><div class="kt"><span class="b">🚫</span>Sebaiknya dihindari</div>{daftar(p["hindari"], "no")}</div>'
             f'<div class="kartu"><div class="kt"><span class="b">🏥</span>Kapan ke fasilitas kesehatan</div>{daftar(p["kapan_ke_faskes"], "go")}</div></div>')
        html('<div style="height:14px"></div>')

    with st.expander("🔎 Jejak inferensi (aturan yang aktif)"):
        st.dataframe(pd.DataFrame(jejak, columns=["Level", "Aturan", "Premis", "Hasil", "CF aturan", "CF akumulasi"])
                     .round(2), width="stretch", hide_index=True)
    laporan = [f"Kelompok usia: {usia}", "Gejala: " + ", ".join(f"{nama_g[k]} (CF {v})" for k, v in fakta.items()), "",
               "Hasil dugaan:"] + [f"- {info_p[k]['nama']}: {v * 100:.0f}%" for k, v in ranking if v > 0.05] + \
              ["", f"Urgensi: {URGENSI[urg][1]}", "", "Hasil ini bukan diagnosis medis. Konsultasikan ke tenaga kesehatan."]
    st.download_button("⬇️ Unduh ringkasan hasil", "\n".join(laporan), file_name="hasil_cek_gejala.txt")


# ============================ CONTOH KASUS ============================
def isi_contoh(fakta, gejala):
    for kat, grup in gejala.groupby("kategori", sort=False):
        st.session_state[f"m_{kat}"] = [n for k, n in zip(grup.kode, grup.nama) if k in fakta]
    for k in gejala.kode:
        st.session_state[f"s_{k}"] = KEBALIK.get(fakta.get(k), "Sedang")


def kosongkan(gejala):
    isi_contoh({}, gejala)


def cari_contoh(kasus, hasil, info_p):
    contoh = {}
    for kode in info_p:
        benar = hasil[(hasil.acuan == kode) & hasil.benar]
        if len(benar):
            contoh[kode] = parse_fakta(kasus.loc[kasus.id == benar.iloc[0].id, "gejala"].iloc[0])
    return contoh


# ============================ TAB ============================
def tab_periksa(d, aturan, gejala, nama_g, kode_g, info_p, contoh):
    placeholder = st.container()
    kiri, kanan = st.columns([5, 6], gap="large")
    with kiri:
        with st.container(border=True):
            langkah(1, "Siapa pasiennya?", "Kelompok usia memengaruhi tingkat kewaspadaan")
            st.session_state.setdefault("usia", USIA[2])
            usia = st.pills("Kelompok usia", USIA, key="usia", label_visibility="collapsed") or USIA[2]

            langkah(2, "Apa yang dirasakan?", "Pilih semua gejala yang muncul")
            html('<div class="kecil">Belum yakin? Isi otomatis dengan contoh kasus:</div>')
            tombol = list(contoh.items())
            for baris in (tombol[:3], tombol[3:]):
                kol = st.columns(3)
                for c, (kode, f) in zip(kol, baris):
                    c.button(f"{IKON_P[kode]} {PENDEK_P[kode]}", key=f"ex_{kode}", on_click=isi_contoh,
                             args=(f, gejala), width="stretch")
            kol[-1].button("↺ Kosongkan", key="reset", on_click=kosongkan, args=(gejala,), width="stretch")

            terpilih = []
            for kat, grup in gejala.groupby("kategori", sort=False):
                kunci = f"m_{kat}"
                st.session_state.setdefault(kunci, [])
                n = len(st.session_state[kunci])
                badge = f'<span class="n">{n}</span>' if n else ""
                bhy = " bhy" if kat == "Tanda bahaya" else ""
                html(f'<div class="kat{bhy}"><span>{IKON_KATEGORI.get(kat, "•")}</span>{esc(kat)}{badge}</div>')
                terpilih += st.pills(kat, list(grup.nama), selection_mode="multi", key=kunci, label_visibility="collapsed") or []

            fakta = {}
            if terpilih:
                langkah(3, "Seberapa berat tiap gejala?", "Ringan, sedang, atau berat")
                for nama in terpilih:
                    kode = kode_g[nama]
                    st.session_state.setdefault(f"s_{kode}", "Sedang")
                    v = st.segmented_control(nama, list(KEPARAHAN), key=f"s_{kode}", width="stretch") or "Sedang"
                    fakta[kode] = KEPARAHAN[v]
    with kanan:
        if fakta:
            panel_hasil(fakta, usia, aturan, nama_g, info_p)
        else:
            kosong(info_p)
    with placeholder:
        stepper(bool(fakta))


def tab_musim(tren, info_p):
    bulan_ini = date.today().month
    html('<div class="judul-s">Pola penyakit sepanjang tahun</div>'
         '<div class="sub-s">Semakin pekat warna kotak, semakin banyak kasus pada bulan itu. Bulan berjalan diberi bingkai hitam.</div>')
    sekarang = tren[tren.bulan == bulan_ini].sort_values("kasus", ascending=False).head(3)
    nama_ke_kode = {p["nama"]: k for k, p in info_p.items()}
    kartu = ""
    for i, r in enumerate(sekarang.itertuples(), 1):
        kode = nama_ke_kode.get(r.penyakit, "P01")
        kartu += (f'<div class="wk" style="--c:{WARNA_P.get(kode, "#0E7C7B")}"><div class="r">Peringkat {i} bulan {BULAN[bulan_ini - 1]}</div>'
                  f'<div class="n">{IKON_P.get(kode, "")} {esc(r.penyakit)}</div><div class="big">{r.kasus}<small style="font-size:.8rem;color:var(--soft);font-weight:600"> kasus</small></div>'
                  f'<div class="k">{esc(info_p[kode]["ciri_khas"])}</div></div>')
    html(f'<div class="waspada3">{kartu}</div>')

    baris = ['<div class="hm-row hm-head"><span></span>' +
             "".join(f'<span class="{"now" if i + 1 == bulan_ini else ""}">{b}</span>' for i, b in enumerate(BULAN)) + "<span>Puncak</span></div>"]
    for kode, p in info_p.items():
        t = tren[tren.penyakit == p["nama"]].set_index("bulan").kasus.reindex(range(1, 13)).fillna(0)
        mx = max(t.max(), 1)
        sel = ""
        for b, v in t.items():
            rasio = v / mx
            warna_teks = "#fff" if rasio > .62 else "var(--ink)"
            now = " now" if b == bulan_ini else ""
            sel += f'<span class="cell{now}" style="background:{rgba(WARNA_P[kode], .1 + .9 * rasio ** 1.3)};color:{warna_teks}">{int(v)}</span>'
        baris.append(f'<div class="hm-row"><span class="nm2"><span style="font-size:1.2rem">{IKON_P[kode]}</span>{esc(p["nama"])}</span>{sel}'
                     f'<span class="pk">{BULAN[int(t.idxmax()) - 1]}</span></div>')
    html('<div class="hm">' + "".join(baris) + "</div>")

    panjang = tren.assign(Bulan=tren.bulan.map(lambda b: BULAN[b - 1]), Penyakit=tren.penyakit)
    nama_urut = [p["nama"] for p in info_p.values()]
    warna = [WARNA_P[k] for k in info_p]
    grafik = (alt.Chart(panjang).mark_line(point=alt.OverlayMarkDef(size=55, filled=True), strokeWidth=3, interpolate="monotone")
              .encode(x=alt.X("Bulan:N", sort=BULAN, axis=alt.Axis(labelAngle=0, title=None, grid=False)),
                      y=alt.Y("kasus:Q", title="Jumlah kasus", scale=alt.Scale(zero=True)),
                      color=alt.Color("Penyakit:N", scale=alt.Scale(domain=nama_urut, range=warna),
                                      legend=alt.Legend(orient="bottom", title=None, columns=3)),
                      tooltip=["Penyakit", "Bulan", "kasus"])
              .properties(height=330))
    with st.container(border=True):
        html('<div class="kt"><span class="b">📈</span>Grafik kasus per bulan</div>')
        st.altair_chart(grafik, width="stretch")
    st.caption("Data ilustrasi pola musiman (kasus per bulan). Ganti data/tren_musiman.csv dengan catatan kasus puskesmas atau RT.")


def tab_akurasi(d, hasil, info_p, nama_g):
    n, benar = len(hasil), int(hasil.benar.sum())
    akurasi = hasil.benar.mean() * 100
    html(f'<div class="judul-s">Seberapa tepat sistem menebak?</div><div class="sub-s">Semua kasus di data/kasus_uji.csv dijalankan, lalu dugaan teratas dibandingkan dengan diagnosis acuan.</div>'
         f'<div class="kpi"><div class="k1"><div class="ring" style="--p:{akurasi:.0f}"><span>{akurasi:.1f}%</span></div><div><div class="l">Akurasi</div><div class="t">Dugaan teratas tepat</div></div></div>'
         f'<div class="k2"><div class="l">Kasus benar</div><div class="v" style="color:var(--aman)">{benar}</div><small>dari {n} kasus</small></div>'
         f'<div class="k2"><div class="l">Kasus meleset</div><div class="v" style="color:var(--coral)">{n - benar}</div><small>perlu ditinjau aturannya</small></div>'
         f'<div class="k2"><div class="l">Jumlah penyakit</div><div class="v">{len(info_p)}</div><small>kelas yang diuji</small></div></div>')

    if akurasi >= 99:
        html('<div class="catatan" style="margin-bottom:16px"><span class="ic">💡</span><div>Akurasi setinggi ini <b>wajar</b>: kasus uji simulasi dibuat dari pola yang sama dengan aturan, '
             'jadi belum mencerminkan performa di lapangan. Ganti dengan kasus yang divalidasi dokter atau bidan untuk laporan.</div></div>')
    kode_list = list(info_p)
    kolom = kode_list + (["-"] if (hasil.prediksi == "-").any() else [])
    ct = pd.crosstab(hasil.acuan, hasil.prediksi).reindex(index=kode_list, columns=kolom, fill_value=0)
    sel = '<div></div>' + "".join(f'<div class="h">{IKON_P.get(k, "∅")}<br>{PENDEK_P.get(k, "Tak ada")}</div>' for k in kolom)
    for k in kode_list:
        total = max(ct.loc[k].sum(), 1)
        sel += f'<div class="rw">{IKON_P[k]} {PENDEK_P[k]}</div>'
        for c in kolom:
            v = int(ct.loc[k, c])
            r = v / total
            if v == 0:
                sel += '<div class="c" style="background:#F6F3EA;color:#C9C2AE">·</div>'
            elif c == k:
                sel += f'<div class="c" style="background:{rgba("#0E7C7B", .18 + .82 * r)};color:{"#fff" if r > .5 else "var(--ink)"}">{v}</div>'
            else:
                sel += f'<div class="c" style="background:{rgba("#F26B4F", .25 + .75 * r)};color:#fff">{v}</div>'
    cm = f'<div class="cm" style="grid-template-columns:70px repeat({len(kolom)},1fr)">{sel}</div>'

    per = ""
    for k in kode_list:
        sub = hasil[hasil.acuan == k]
        nn, bb = len(sub), int(sub.benar.sum())
        pr = bb / nn * 100 if nn else 0
        per += (f'<div class="rk"><span class="ik">{IKON_P[k]}</span><span class="n">{esc(info_p[k]["nama"])}</span><span class="v">{bb}/{nn}</span>'
                f'<div class="bt"><i style="width:{pr:.0f}%;background:{WARNA_P[k]}"></i></div></div>')
    html(f'<div class="dua-s"><div class="kartu"><div class="kt"><span class="b">🧮</span>Matriks konfusi</div>'
         f'<div class="kecil">Baris = diagnosis acuan, kolom = dugaan sistem. Hijau = tepat, oranye = tertukar.</div>{cm}</div>'
         f'<div class="kartu"><div class="kt"><span class="b">🎯</span>Ketepatan per penyakit</div>{per}</div></div>')

    salah = hasil[~hasil.benar]
    if len(salah):
        def ringkas(s):
            return ", ".join(f"{nama_g[k]} ({KEBALIK.get(round(v, 1), '')})" for k, v in parse_fakta(s).items())
        isi = "".join(f'<tr><td><b>{esc(r.id)}</b></td><td>{esc(ringkas(r.gejala))}</td>'
                      f'<td><span class="tag" style="background:{WARNA_P.get(r.acuan, "#777")}">{PENDEK_P.get(r.acuan, r.acuan)}</span></td>'
                      f'<td><span class="tag" style="background:{WARNA_P.get(r.prediksi, "#999")}">{PENDEK_P.get(r.prediksi, "Tak ada")}</span></td></tr>'
                      for r in salah.itertuples())
        html(f'<div class="kartu"><div class="kt"><span class="b">🧐</span>Kasus yang meleset</div><table class="tbl"><tr><th>ID</th><th>Gejala</th><th>Acuan</th><th>Dugaan</th></tr>{isi}</table></div>')
    else:
        html('<div class="kartu"><div class="kt"><span class="b">🎉</span>Semua kasus uji tertebak benar</div></div>')
    st.caption("Kasus uji dibuat secara simulasi untuk demonstrasi, bukan data pasien. Untuk laporan, ganti dengan kasus yang divalidasi dokter atau bidan.")


def tab_basis(d, aturan_df):
    kondisi = d["kondisi"]
    n_kond = int(kondisi.kode.str.startswith("K").sum())
    n_urg = int(kondisi.kode.str.startswith("U").sum())
    lv = aturan_df.level.astype(int).value_counts().to_dict()
    html('<div class="judul-s">Cara sistem berpikir</div><div class="sub-s">Aturan dijalankan berlapis: setiap level selesai dulu sebelum level berikutnya dimulai.</div>'
         f'<div class="flow">'
         f'<div class="node"><div class="e">🩺</div><div class="nn">{len(d["gejala"])}</div><b>Gejala</b><small>input + tingkat berat</small></div>'
         f'<div class="arrow"><i>➜</i>Level 1<br>{lv.get(1, 0)} aturan</div>'
         f'<div class="node"><div class="e">🧩</div><div class="nn">{n_kond}</div><b>Kondisi</b><small>sindrom antara</small></div>'
         f'<div class="arrow"><i>➜</i>Level 2<br>{lv.get(2, 0)} aturan</div>'
         f'<div class="node"><div class="e">🦠</div><div class="nn">{len(d["penyakit"])}</div><b>Penyakit</b><small>dugaan + persen keyakinan</small></div>'
         f'<div class="arrow"><i>➜</i>Level 3<br>{lv.get(3, 0)} aturan</div>'
         f'<div class="node"><div class="e">🚦</div><div class="nn">{n_urg}</div><b>Urgensi</b><small>darurat, periksa, mandiri</small></div></div>'
         '<div class="rumus"><div class="rm"><b>Keyakinan satu aturan</b>Ambil premis terlemah, lalu kalikan keyakinan pakar.<code>CF aturan = min(CF premis) × CF pakar</code></div>'
         '<div class="rm"><b>Menggabungkan bukti</b>Bukti baru menambah keyakinan tanpa pernah melewati 100%.<code>CF gabungan = CF lama + CF baru × (1 − CF lama)</code></div>'
         '<div class="rm"><b>Bobot keparahan</b>Pilihan pengguna diubah menjadi CF gejala.<code>Ringan 0,4 · Sedang 0,7 · Berat 1,0</code></div></div>'
         '<div class="judul-s" style="font-size:1.2rem">Cara urgensi ditentukan</div>'
         '<div class="urg3" style="margin-top:8px">'
         '<div class="ug bahaya"><b>🚨 Darurat</b>Keyakinan tanda bahaya (U01) mencapai 0,5 atau lebih.</div>'
         '<div class="ug waspada"><b>🏥 Periksa ke puskesmas</b>Keyakinan U02 mencapai 0,45, atau pasien kelompok rentan (balita, lansia, ibu hamil) dengan dugaan teratas 0,4 atau lebih.</div>'
         '<div class="ug aman"><b>🏠 Rawat mandiri</b>Selain kondisi di atas. Tetap pantau 2-3 hari.</div></div>')
    for nama, judul in [("aturan", "Aturan pakar"), ("gejala", "Daftar gejala"), ("penyakit", "Penyakit dan penanganan"),
                        ("kondisi", "Kondisi antara"), ("kasus_uji", "Kasus uji"), ("tren_musiman", "Tren musiman")]:
        with st.expander(f"📁 {judul} (data/{nama}.csv)"):
            st.dataframe(d[nama], width="stretch", hide_index=True)
            st.download_button("Unduh CSV", d[nama].to_csv(index=False), file_name=f"{nama}.csv", key=f"dl_{nama}")


def main():
    st.set_page_config(page_title="Cek Dini Penyakit Musiman", page_icon="🩺", layout="wide")
    html(CSS)
    d = muat()
    gejala, penyakit = d["gejala"], d["penyakit"]
    aturan = siapkan_aturan(d["aturan"])
    nama_g, kode_g = dict(zip(gejala.kode, gejala.nama)), dict(zip(gejala.nama, gejala.kode))
    info_p = penyakit.set_index("kode").to_dict("index")
    tren = d["tren_musiman"].astype({"bulan": int, "kasus": int})
    hasil = evaluasi(d["kasus_uji"], aturan)
    contoh = cari_contoh(d["kasus_uji"], hasil, info_p)
    bulan_ini = tren[tren.bulan == date.today().month].sort_values("kasus", ascending=False)
    teratas = bulan_ini.iloc[0].penyakit if len(bulan_ini) else "-"

    hero(len(gejala), len(aturan), len(penyakit), teratas)
    t1, t2, t3, t4 = st.tabs(["🩺 Periksa gejala", "📅 Pola musiman", "🎯 Uji akurasi", "📚 Basis pengetahuan"])
    with t1:
        tab_periksa(d, aturan, gejala, nama_g, kode_g, info_p, contoh)
    with t2:
        tab_musim(tren, info_p)
    with t3:
        tab_akurasi(d, hasil, info_p, nama_g)
    with t4:
        tab_basis(d, d["aturan"])
    html('<div class="foot">Hasil bukan diagnosis medis · Konsultasikan dengan tenaga kesehatan · Sistem Pakar Penyakit Musiman</div>')


if __name__ == "__main__":
    main()
