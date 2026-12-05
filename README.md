# Sistem Pakar Deteksi Dini Penyakit Musiman

Aplikasi web berbasis **Streamlit** yang menerapkan metode **Forward Chaining** dan **Certainty Factor (CF)** untuk membantu mengenali dugaan awal lima penyakit musiman: influenza, pilek biasa, demam berdarah dengue (DBD), tifus, dan gangguan pencernaan akut (diare). Selain dugaan penyakit, sistem menentukan **tingkat urgensi** (darurat, perlu diperiksa, atau perawatan mandiri) dan memberi saran penanganan awal.

> **Peringatan:** sistem ini adalah alat bantu pembelajaran dan skrining awal, **bukan diagnosis medis**. Aturan dan nilai CF adalah usulan awal yang belum divalidasi tenaga medis.

## Daftar Isi
1. [Tautan Repositori](#1-tautan-repositori)
2. [Fitur](#2-fitur)
3. [Dependensi](#3-dependensi)
4. [Instruksi Menjalankan](#4-instruksi-menjalankan)
5. [Struktur Folder](#5-struktur-folder)
6. [Basis Pengetahuan dan Data](#6-basis-pengetahuan-dan-data)
7. [Contoh Input dan Output](#7-contoh-input-dan-output)
8. [Cara Kerja Mesin Inferensi](#8-cara-kerja-mesin-inferensi)
9. [Pengujian](#9-pengujian)
10. [Keterbatasan](#10-keterbatasan)

---

## 1. Tautan Repositori

- **GitHub:** `https://github.com/<username>/sistem-pakar-penyakit-musiman` *(ganti dengan tautan repositori Anda; pastikan visibilitas Public atau dosen sudah diundang)*
- **Alternatif (ZIP Google Drive):** `https://drive.google.com/<tautan-berkas>` *(atur akses ke "Siapa saja yang memiliki link dapat melihat")*

## 2. Fitur

| Halaman | Fungsi |
|---|---|
| **Periksa gejala** | Pilih kelompok usia dan gejala per kategori, atur tingkat berat (ringan, sedang, berat). Hasil: urgensi, dugaan terkuat dengan persentase keyakinan, perbandingan semua dugaan, penanganan awal, hal yang dihindari, dan kapan ke fasilitas kesehatan. Tersedia tombol contoh kasus untuk demo cepat. |
| **Pola musiman** | Peta panas jumlah kasus per bulan, tiga penyakit teratas bulan berjalan, dan grafik garis. |
| **Uji akurasi** | Akurasi, matriks konfusi, ketepatan per penyakit, dan daftar kasus yang meleset. |
| **Basis pengetahuan** | Alur inferensi 3 level, rumus CF, penentuan urgensi, dan seluruh tabel CSV. |

## 3. Dependensi

- **Python** 3.9 atau lebih baru (dikembangkan dan diuji dengan Python 3.13)
- Paket Python (lihat `requirements.txt`):

| Paket | Versi | Keterangan |
|---|---|---|
| streamlit | >= 1.50 | kerangka web (sudah membawa `altair` untuk grafik) |
| pandas | >= 2.0 | membaca CSV dan mengolah tabel |

Versi yang dipakai saat pengujian: streamlit 1.68.0, pandas 3.0.5, altair 6.3.0.

Catatan: font Bricolage Grotesque dan Plus Jakarta Sans dimuat dari Google Fonts. Tanpa internet aplikasi tetap berjalan normal, hanya jenis hurufnya diganti font cadangan.

## 4. Instruksi Menjalankan

### Langkah 1: Ambil proyek
Clone repositori atau ekstrak berkas ZIP, lalu buka terminal di folder proyek:

```bash
git clone https://github.com/<username>/sistem-pakar-penyakit-musiman.git
cd sistem-pakar-penyakit-musiman
```

### Langkah 2: Jalankan

**Cara cepat**
- Windows: klik dua kali `run.bat`
- Linux atau macOS: `bash run.sh`

Kedua skrip memasang dependensi lalu menjalankan aplikasi.

**Cara manual (disarankan memakai virtual environment)**

```bash
# buat dan aktifkan virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# pasang dependensi
pip install -r requirements.txt

# jalankan aplikasi
streamlit run app.py
```

### Langkah 3: Buka di browser
Aplikasi terbuka otomatis di **http://localhost:8501**. Jika tidak, buka alamat tersebut secara manual. Hentikan aplikasi dengan `Ctrl + C` di terminal.

### Pemecahan masalah
- `streamlit: command not found`: jalankan `python -m streamlit run app.py`.
- Port 8501 terpakai: jalankan `streamlit run app.py --server.port 8502`.
- Perubahan pada file CSV tidak muncul: hentikan aplikasi dan jalankan ulang (data di-cache).

## 5. Struktur Folder

```
sistem-pakar-penyakit-musiman/
├── app.py                 # mesin inferensi + antarmuka Streamlit
├── requirements.txt       # daftar dependensi
├── run.sh / run.bat       # skrip jalankan cepat (Linux/macOS, Windows)
├── .streamlit/
│   └── config.toml        # tema warna
├── data/                  # basis pengetahuan dan data contoh
│   ├── gejala.csv         # 31 gejala (G01-G31)
│   ├── kondisi.csv        # 9 kondisi antara (K01-K09) + 3 level urgensi (U01-U03)
│   ├── penyakit.csv       # 5 penyakit (P01-P05) + saran penanganan
│   ├── aturan.csv         # 68 aturan (R01-R68) beserta CF pakar
│   ├── kasus_uji.csv      # 60 kasus uji SIMULASI
│   └── tren_musiman.csv   # pola kasus per bulan (ILUSTRASI)
└── README.md
```

## 6. Basis Pengetahuan dan Data

Seluruh pengetahuan disimpan sebagai CSV di folder `data/`, sehingga bidan atau dokter dapat memeriksa dan mengubah aturan **tanpa menyentuh kode**. Setelah mengubah CSV, jalankan ulang aplikasi.

| Berkas | Kolom | Isi |
|---|---|---|
| `gejala.csv` | `kode, nama, kategori` | 31 gejala dalam 6 kategori (demam & kondisi umum, pernapasan, nyeri tubuh, kulit & perdarahan, pencernaan, tanda bahaya) |
| `kondisi.csv` | `kode, nama` | Kesimpulan antara (mis. K01 Sindrom pernapasan, K03 Tanda perdarahan, K09 Tanda bahaya) dan urgensi (U01-U03) |
| `penyakit.csv` | `kode, nama, ringkasan, ciri_khas, penanganan_awal, hindari, kapan_ke_faskes` | 5 penyakit. Butir daftar dipisahkan tanda `\|` |
| `aturan.csv` | `kode, level, premis, hasil, cf` | Aturan JIKA-MAKA. Beberapa premis dihubungkan `&` (DAN) |
| `kasus_uji.csv` | `id, gejala, diagnosis_acuan` | Kasus uji. Gejala berformat `G01=0.7;G05=1.0` |
| `tren_musiman.csv` | `bulan, penyakit, kasus` | Jumlah kasus per bulan (1-12) untuk setiap penyakit |

Contoh baris `aturan.csv`:

```csv
kode,level,premis,hasil,cf
R03,1,G10,K01,0.6          # JIKA Batuk MAKA Sindrom pernapasan (CF pakar 0,6)
R48,2,G02&G24,P03,0.9      # JIKA Demam bertahap DAN Lidah kotor MAKA Tifus (CF pakar 0,9)
R62,3,K09,U01,1.0          # JIKA Tanda bahaya MAKA Urgensi darurat (CF pakar 1,0)
```

Sebaran aturan: 31 aturan level 1 (gejala ke kondisi), 30 aturan level 2 (gejala/kondisi ke penyakit), 7 aturan level 3 (penyakit/kondisi ke urgensi).

## 7. Contoh Input dan Output

### Lewat antarmuka
1. Buka halaman **Periksa gejala**.
2. Tekan salah satu tombol **contoh kasus**, atau pilih gejala sendiri dan atur tingkat beratnya.
3. Hasil tampil otomatis di panel kanan.

### Contoh data input (format `kasus_uji.csv`)
Nilai setelah `=` adalah CF pengguna: Ringan = 0,4, Sedang = 0,7, Berat = 1,0.

| Gejala yang dimasukkan | Kelompok usia | Dugaan terkuat | Urgensi |
|---|---|---|---|
| `G01=1.0;G13=0.7;G10=0.7;G05=0.7` (demam tinggi mendadak, nyeri otot, batuk, lemas) | Dewasa | Influenza, 78% | Rawat di rumah |
| `G17=1.0;G15=0.7;G01=0.7;G16=0.7` (mimisan, nyeri belakang mata, demam tinggi, ruam) | Dewasa | DBD, 92% | Periksa ke puskesmas hari ini |
| `G21=1.0;G19=0.7;G22=0.7` (diare, mual, kram perut) | Dewasa | Gangguan pencernaan, 82% | Rawat di rumah |

### Contoh memanggil mesin inferensi lewat kode

```python
import app

d = app.muat()
aturan = app.siapkan_aturan(d["aturan"])
fakta = app.parse_fakta("G01=1.0;G13=0.7;G10=0.7;G05=0.7")

memori, jejak, ranking = app.diagnosa(fakta, aturan)
print(ranking)                                   # [('P01', 0.78...)]
print(app.tentukan_urgensi(memori, ranking, "Dewasa (18-59 th)"))   # 'mandiri'
```

## 8. Cara Kerja Mesin Inferensi

Forward chaining berlapis, dari fakta menuju kesimpulan:

```
Level 1: Gejala (G)            -> Kondisi (K)      contoh: Batuk -> Sindrom pernapasan
Level 2: Gejala + Kondisi      -> Penyakit (P)     contoh: Demam tinggi akut & Sindrom pernapasan -> Influenza
Level 3: Penyakit + Kondisi    -> Urgensi (U)      contoh: DBD -> Perlu diperiksa
```

Satu level diproses tuntas sebelum level berikutnya, sehingga CF setiap fakta sudah final saat dipakai sebagai premis.

**Rumus Certainty Factor**

- CF aturan = `min(CF premis) × CF pakar`
- Menggabungkan beberapa aturan ke hasil yang sama: `CF gabungan = CF lama + CF baru × (1 − CF lama)`
- CF gejala dari pengguna: Ringan 0,4 · Sedang 0,7 · Berat 1,0

**Penentuan urgensi**
- *Darurat* jika CF U01 >= 0,5 (ada tanda bahaya seperti kejang, sesak, syok, atau perdarahan).
- *Perlu diperiksa* jika CF U02 >= 0,45, atau kelompok usia berisiko tinggi (balita, lansia, ibu hamil) dengan CF dugaan teratas >= 0,4.
- Selain itu: *perawatan mandiri*.

Dugaan ditampilkan bila CF teratas >= 0,3; di bawah itu sistem menyatakan gejala belum cukup spesifik.

## 9. Pengujian

Halaman **Uji akurasi** menjalankan seluruh `data/kasus_uji.csv` melalui mesin inferensi dan membandingkannya dengan `diagnosis_acuan`. Pada 60 kasus simulasi, hasilnya **60 benar dari 60 (100%)**.

Angka ini tidak mencerminkan performa di dunia nyata karena kasus uji dibuat dari pola yang sama dengan aturan. Validasi sebenarnya memerlukan data pasien nyata dan penilaian tenaga medis.

## 10. Keterbatasan

- Aturan dan CF pakar adalah usulan awal, **wajib divalidasi tenaga medis** sebelum dipakai masyarakat.
- `kasus_uji.csv` dan `tren_musiman.csv` adalah data simulasi/ilustrasi, bukan data surveilans resmi.
- Sistem hanya mengenali 5 penyakit; penyakit lain (mis. COVID-19, malaria, hepatitis) tidak tercakup.
- Hasil bukan diagnosis medis dan tidak menggantikan pemeriksaan tenaga kesehatan.
