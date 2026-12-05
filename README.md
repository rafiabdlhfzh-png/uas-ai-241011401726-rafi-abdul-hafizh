# Sistem Pakar Deteksi Dini Penyakit Musiman

Aplikasi web sistem pakar untuk mengenali dugaan awal penyakit musiman (influenza, pilek, DBD, tifus, dan gangguan pencernaan) berdasarkan gejala, kelompok usia, dan tingkat keparahan gejala yang dipilih pengguna. Dibuat sebagai tugas UAS Kecerdasan Buatan, Universitas Pamulang.

Nama: <isi nama lengkap>
NIM: <isi NIM>
Program studi: Teknik Informatika
Kategori tema: <isi kategori tema, mis. Expert System / Decision Support>

> Hasil aplikasi ini bukan diagnosis medis. Aturan dan nilai CF belum divalidasi tenaga medis.

## Fitur

- Input kelompok usia (balita, anak, dewasa, lansia, ibu hamil) dan pemilihan gejala per kategori, dengan tingkat berat Ringan, Sedang, atau Berat.
- Penalaran berbasis aturan (forward chaining) dengan Certainty Factor.
- Dugaan penyakit terkuat beserta persentase keyakinan dan perbandingan semua dugaan.
- Penentuan tingkat urgensi: darurat, perlu diperiksa, atau perawatan mandiri. Kelompok usia rentan diberi ambang kewaspadaan lebih rendah.
- Fasilitas penjelasan: jejak aturan yang aktif, ciri khas penyakit, penanganan awal, hal yang dihindari, dan kapan harus ke fasilitas kesehatan.
- Tombol contoh kasus untuk demo cepat dan unduh laporan hasil.
- Halaman pola musiman: peta panas kasus per bulan dan tiga penyakit teratas bulan berjalan.
- Halaman uji akurasi: akurasi, matriks konfusi, ketepatan per penyakit, dan daftar kasus yang meleset.
- Halaman basis pengetahuan: alur inferensi, rumus CF, dan seluruh tabel CSV.

## Metode

- Forward chaining: 68 aturan IF-THEN diproses dalam 3 level, yaitu gejala ke kondisi (31 aturan), gejala atau kondisi ke penyakit (30 aturan), dan penyakit atau kondisi ke urgensi (7 aturan). Satu level diproses tuntas sebelum level berikutnya.
- Certainty Factor: tingkat keparahan dari pengguna diubah menjadi CF gejala (Ringan 0,4; Sedang 0,7; Berat 1,0). CF aturan dihitung sebagai nilai premis terkecil dikali CF pakar, dan beberapa aturan yang menghasilkan kesimpulan sama digabung dengan rumus CF1 + CF2 × (1 − CF1).
- Penentuan urgensi: darurat bila CF tanda bahaya (U01) mencapai 0,5 atau lebih. Perlu diperiksa bila CF U02 mencapai 0,45 atau lebih, atau bila kelompok usia berisiko tinggi dengan CF dugaan teratas 0,4 atau lebih. Selain itu perawatan mandiri.
- Dugaan hanya ditampilkan bila CF teratas mencapai 0,3 atau lebih. Di bawah itu sistem menyatakan gejala belum cukup spesifik.

## Struktur Proyek

```
.
├── app.py                 # Mesin inferensi dan antarmuka Streamlit
├── requirements.txt       # Daftar dependensi Python
├── run.sh                 # Skrip jalankan cepat (Linux/Mac)
├── run.bat                # Skrip jalankan cepat (Windows)
├── .streamlit/
│   └── config.toml        # Tema warna aplikasi
├── data/
│   ├── gejala.csv         # 31 gejala (G01-G31)
│   ├── kondisi.csv        # 9 kondisi antara (K01-K09) dan 3 urgensi (U01-U03)
│   ├── penyakit.csv       # 5 penyakit (P01-P05) beserta saran penanganan
│   ├── aturan.csv         # 68 aturan (R01-R68) beserta CF pakar
│   ├── kasus_uji.csv      # 60 kasus uji simulasi
│   └── tren_musiman.csv   # Pola kasus per bulan (ilustrasi)
└── README.md              # Dokumentasi proyek
```

## Basis Pengetahuan dan Data

Seluruh pengetahuan disimpan sebagai CSV di folder data/, sehingga dapat diperiksa dan diubah tanpa menyentuh kode. Setelah CSV diubah, jalankan ulang aplikasi.

| Berkas | Kolom | Isi |
|---|---|---|
| gejala.csv | kode, nama, kategori | 31 gejala dalam 6 kategori |
| kondisi.csv | kode, nama | Kesimpulan antara dan level urgensi |
| penyakit.csv | kode, nama, ringkasan, ciri_khas, penanganan_awal, hindari, kapan_ke_faskes | 5 penyakit. Butir daftar dipisah tanda \| |
| aturan.csv | kode, level, premis, hasil, cf | Beberapa premis dihubungkan tanda & (DAN) |
| kasus_uji.csv | id, gejala, diagnosis_acuan | Gejala berformat G01=0.7;G05=1.0 |
| tren_musiman.csv | bulan, penyakit, kasus | Jumlah kasus per bulan (1-12) |

Contoh baris aturan.csv:

```csv
R03,1,G10,K01,0.6        # JIKA Batuk MAKA Sindrom pernapasan (CF pakar 0,6)
R48,2,G02&G24,P03,0.9    # JIKA Demam bertahap DAN Lidah kotor MAKA Tifus (CF pakar 0,9)
R62,3,K09,U01,1.0        # JIKA Tanda bahaya MAKA Urgensi darurat (CF pakar 1,0)
```

Data kasus uji dan tren musiman adalah data simulasi atau ilustrasi, belum bersumber dari data surveilans resmi. Aturan dan CF pakar adalah usulan awal sehingga aplikasi ini berfungsi sebagai prototipe akademik.

## Cara Menjalankan

Prasyarat: Python 3.9 atau lebih baru.

Dependensi (requirements.txt): streamlit >= 1.50 dan pandas >= 2.0. Altair untuk grafik ikut terpasang bersama Streamlit. Versi yang dipakai saat pengujian: streamlit 1.68.0, pandas 3.0.5, altair 6.3.0.

1. Clone repository ini:
   ```bash
   git clone https://github.com/<username>/<nama-repository>.git
   cd <nama-repository>
   ```
   Jika memakai berkas ZIP, ekstrak lalu buka terminal di folder hasil ekstrak.
2. (Opsional) Buat virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate        # Linux/Mac
   venv\Scripts\activate           # Windows
   ```
3. Instal dependensi:
   ```bash
   pip install -r requirements.txt
   ```
4. Jalankan aplikasi:
   ```bash
   streamlit run app.py
   ```
5. Browser akan terbuka otomatis di http://localhost:8501.

Cara cepat: di Windows klik dua kali run.bat, di Linux atau Mac jalankan `bash run.sh`.

Jika perintah streamlit tidak dikenali, gunakan `python -m streamlit run app.py`. Jika port 8501 terpakai, gunakan `streamlit run app.py --server.port 8502`.

Font dimuat dari Google Fonts. Tanpa internet aplikasi tetap berjalan dengan font cadangan.

## Cara Menggunakan

1. Buka halaman Periksa gejala, lalu pilih kelompok usia.
2. Pilih gejala yang dialami dan atur tingkat beratnya (Ringan, Sedang, Berat).
3. Lihat hasil: urgensi, dugaan terkuat, perbandingan dugaan, dan penanganan awal. Jejak inferensi dapat dibuka untuk melihat aturan yang aktif.
4. Gunakan halaman Pola musiman, Uji akurasi, dan Basis pengetahuan untuk melihat data pendukung.

Contoh input: Demam tinggi mendadak (Berat), Nyeri otot dan sendi (Sedang), Batuk (Sedang), Lemas dan lesu (Sedang), kelompok usia Dewasa. Hasil yang diharapkan: Influenza dengan keyakinan 78% dan urgensi perawatan mandiri.

## Pengujian

Delapan skenario uji (S1 sampai S8) dijalankan melalui mesin inferensi, semuanya pada kelompok usia Dewasa kecuali S7. Hasil di bawah diperoleh dari menjalankan kode.

| No | Input (kode gejala = CF) | Hasil |
|---|---|---|
| S1 | G01=1,0; G13=0,7; G10=0,7; G05=0,7 | Influenza (78%), perawatan mandiri |
| S2 | G17=1,0; G15=0,7; G01=0,7; G16=0,7 | DBD (92%), perlu diperiksa |
| S3 | G02=0,7; G24=1,0; G06=0,7; G22=0,7 | Tifus (83%), perlu diperiksa |
| S4 | G21=1,0; G19=0,7; G22=0,7 | Gangguan pencernaan (82%), perawatan mandiri |
| S5 | G01=0,7; G30=1,0 (kejang atau penurunan kesadaran) | Darurat, segera ke IGD |
| S6 | G06=0,4 (nafsu makan menurun saja) | Belum cukup spesifik |
| S7 | G08=0,4; G09=1,0; G11=0,4, usia Balita | Pilek (28%), di bawah ambang 30% sehingga belum cukup spesifik |
| S8 | Seluruh 60 kasus pada kasus_uji.csv | 60 benar dari 60 (100%) |

Akurasi 100% pada S8 tidak mencerminkan performa nyata karena kasus uji dibuat dari pola yang sama dengan aturan.

## Keterbatasan

- Aturan dan bobot CF pakar adalah usulan penulis dan belum divalidasi tenaga medis.
- Data kasus uji dan tren musiman adalah simulasi, bukan data resmi.
- Sistem hanya mengenali 5 penyakit. Penyakit lain seperti COVID-19, malaria, atau hepatitis tidak tercakup.
- Tingkat keparahan gejala dinilai subjektif oleh pengguna.
- Hasil bukan diagnosis medis dan tidak menggantikan pemeriksaan tenaga kesehatan.

## Sumber dan Atribusi

Pustaka utama

- Aldisa, R. T. (2022). Penggunaan metode certainty factor pada sistem pakar deteksi kerusakan perangkat keras (hardware) komputer di laboratorium berbasis Android. Journal of Information System Research (JOSH), 3(3).
- Dzakwan, M. A., Subiyanto, S., Aprilianto, R. A., & Syah, M. N. (2024). Sistem diagnosis penyakit kerbau menggunakan algoritma forward chaining dan certainty factor. Elkomika, 12(1).
- Ginanjar Laksana, T., Iskandar, A. R., & Ahmad, W. N. W. (2024). Perbandingan akurasi prediksi kerusakan CPU antara teknik certainty factor dan forward chaining. Jurnal Pekommas, 9(1), 109–119.
- Nuraeni, F., Fitriani, L., & Yusuf, A. W. A. (2025). Implementasi forward chaining dan certainty factor pada aplikasi sistem pakar diagnosa penyakit kulit wajah. Jurnal Algoritma, 22(1), 947–958.
- <tambahkan sumber medis yang dipakai untuk gejala dan aturan, mis. pedoman Kemenkes atau WHO tentang DBD, tifoid, dan diare>

Dokumentasi teknis

- Pandas Development Team. pandas documentation. https://pandas.pydata.org
- Streamlit Inc. Streamlit documentation. https://docs.streamlit.io
- Altair Developers. Altair documentation. https://altair-viz.github.io

Penggunaan AI generatif: Penulis menggunakan asisten AI generatif Claude (Anthropic) sebagai alat bantu untuk menulis dan merapikan kode, serta menyusun sebagian naskah dokumentasi. Seluruh kode telah diperiksa, diuji, dan dapat dijelaskan oleh penulis.
