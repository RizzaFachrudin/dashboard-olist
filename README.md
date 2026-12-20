# Dashboard eksekutif Olist — Streamlit

Versi lokal untuk mencoba pilihan Streamlit. Tiga halaman: Ringkasan eksekutif, Proses dan ongkir, serta Risiko historis. Tujuh KPI, status, tanggal/region/negara bagian, denominator, tren dan skor sudah dihitung oleh aplikasi.

Filter tanggal awal/akhir, region, negara bagian dan Reset berada di bagian atas area dashboard, sebelum kartu KPI atau grafik. Sidebar menyediakan navigasi halaman. Filter yang dipilih tetap digunakan saat berpindah halaman.

**Ketentuan tugas:** PDF mencantumkan Power BI, Tableau, Data Studio dan Metabase. Streamlit tidak tercantum. Pastikan penerimaan platform ini kepada dosen sebelum menjadikannya dashboard final. Versi lokal ini dapat ditinjau terlebih dahulu; tidak ada klaim bahwa Streamlit sudah disetujui atau aplikasi sudah dipublikasikan.

## Menjalankan dari folder atau repository terpisah

Folder ini sudah mandiri. Semua data runtime berada pada `data/`, dan path aplikasi ditentukan relatif terhadap `app.py`. Seluruh isi folder dapat disalin ke luar DWBI atau dijadikan repository khusus dashboard. Tidak perlu menyalin folder ETL, SQL, Dataset, Colab, scripts atau environment lama.

Contoh struktur setelah dipisah:

```text
Olist-Dashboard/
├── app.py
├── analytics.py
├── run_dashboard.ps1
├── requirements.txt
├── README.md
├── .gitignore
├── .streamlit/config.toml
├── data/
│   ├── orders.csv.gz
│   ├── targets.csv
│   ├── expected_scorecard.csv
│   └── snapshot.json
└── tests/test_dashboard.py
```

1. Salin seluruh folder ini atau ekstrak paket dashboard ke folder baru, misalnya `C:/Users/lo/Documents/Akademik/Olist-Dashboard`. Sertakan `.streamlit` dan `.gitignore`. Folder `data` wajib ikut.
2. Buka PowerShell di folder baru tersebut, pada lokasi yang berisi `app.py`.
3. Gunakan Python 3.10 seperti lingkungan lokal yang sudah diuji, lalu buat environment baru. Jangan memindahkan `.venv_streamlit` dari proyek DWBI.

```powershell
python --version
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
```

4. Jalankan dari folder dashboard:

```powershell
./run_dashboard.ps1 -Port 8503
```

Buka `http://localhost:8503`. Port 8503 memungkinkan dashboard terpisah dipakai bersamaan dengan versi lama pada 8501. Untuk pemakaian biasa ketika 8501 kosong, cukup `./run_dashboard.ps1` dan buka `http://localhost:8501`.

Alternatif tanpa launcher PowerShell:

```powershell
./.venv/Scripts/python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8503
```

Setelah setup pertama selesai, setiap membuka kembali aplikasi cukup masuk folder dashboard dan menjalankan launcher; tidak perlu memasang dependensi ulang. Tidak perlu mengaktifkan environment melalui Activate.ps1 karena launcher memakai Python `.venv` secara langsung. Jalankan app memakai Streamlit, bukan `python app.py`.

Jika perintah `python` mengarah ke Python yang berbeda, pilih executable Python 3.10 yang sudah digunakan proyek. Pada komputer lain, sediakan Python yang kompatibel dengan versi paket pada `requirements.txt` sebelum memasang dependensi.

## Membuat repository khusus dashboard

Pastikan terminal berada di folder baru `Olist-Dashboard`, kemudian:

```powershell
git init -b main
git add .
git status
git commit -m "Initial dashboard Olist"
```

`.gitignore` mengecualikan `.venv`, cache Python dan berkas rahasia. Folder `data` sengaja ikut repository karena dipakai aplikasi. Buat repository kosong pada akun GitHub kelompok, lalu ikuti URL repository yang diberikan GitHub:

```powershell
git remote add origin https://github.com/USERNAME/NAMA-REPOSITORY.git
git push -u origin main
```

Ganti USERNAME/NAMA-REPOSITORY dengan nilai yang sebenarnya. Pembuatan repository lokal/GitHub dan push dijalankan setelah folder tujuan dipilih; tidak dilakukan otomatis oleh pemisahan paket ini. Untuk rekan kelompok, cukup clone repository, lakukan setup `.venv` dan jalankan aplikasi dengan langkah yang sama.

## Membuka versi yang masih berada di proyek DWBI

Dari PowerShell pada root `DWBI`:

```powershell
./scripts/start_streamlit.ps1
```

Buka `http://localhost:8501` melalui browser. Terminal tetap berjalan selama aplikasi dipakai; Ctrl+C menghentikan server. Laragon/MySQL tidak harus menyala karena aplikasi membaca snapshot lokal. Jika port 8501 sudah digunakan, jalankan `./scripts/start_streamlit.ps1 -Port 8502` dan buka port tersebut.

Lingkungan Python terpisah `.venv_streamlit` sudah disiapkan pada komputer proyek. Untuk menyiapkannya kembali:

```powershell
python -m venv .venv_streamlit
./.venv_streamlit/Scripts/python.exe -m pip install -r streamlit_dashboard/requirements.txt
```

Untuk folder/repository mandiri, gunakan panduan environment `.venv` pada bagian pertama. Launcher pada `scripts` di proyek DWBI tidak diperlukan di repository dashboard.

## Berbagi sebelum deploy melalui Wi-Fi/LAN

Jika rekan berada pada jaringan Wi-Fi/LAN yang sama, jalankan dari root proyek:

```powershell
./scripts/start_streamlit.ps1 -ShareLAN -Port 8502
```

Mode ini mendengarkan koneksi jaringan pada port 8502; dashboard lokal yang sudah berjalan di port 8501 tetap dapat dipakai. Cari alamat IPv4 Wi-Fi komputer melalui `ipconfig`, kemudian rekan membuka `http://<IPv4-komputer>:8502`. `localhost` pada komputer rekan mengarah ke komputernya sendiri, sehingga tidak digunakan sebagai alamat berbagi.

Jika menjalankan folder/repository mandiri, gunakan launcher di folder dashboard:

```powershell
./run_dashboard.ps1 -ShareLAN -Port 8502
```

Atau jalankan Python environment dashboard secara langsung:

```powershell
./.venv/Scripts/python.exe -m streamlit run app.py --server.address 0.0.0.0 --server.port 8502
```

Komputer host harus menyala dan terminal server tetap berjalan. Windows Firewall perlu mengizinkan koneksi pada jaringan Private; jangan mematikan firewall. Beberapa jaringan tamu/kampus mengisolasi perangkat sehingga akses antarperangkat tetap dapat terhalang. Berbagi ini bukan publikasi internet; pengguna di luar jaringan memerlukan deployment atau menjalankan paket dashboard sendiri. Perubahan filter pada satu sesi browser tidak mengubah pilihan sesi rekan.

## Snapshot dan batas interpretasi

`data/orders.csv.gz` adalah salinan terkompresi dari ekspor warehouse, satu baris per order. `targets.csv` menyediakan tujuh target akademik; `expected_scorecard.csv` menjadi pembanding pengujian. `snapshot.json` mencatat versi model, waktu ekspor, jumlah order dan evaluasi global test. Tidak ada password database, notebook model atau koneksi MySQL pada aplikasi ini.

Default Jan–Ags 2018: 52.777 order eligible, 4.078 terlambat, OTD 92,27%. Prediksi versi Colab berjumlah 52.777. Skor adalah backtest historis saat checkout; `scored_at` merupakan waktu impor UTC. Precision global sekitar 9,77% sehingga banyak false positive. Model belum layak untuk klasifikasi operasional otomatis.

Ongkir adalah nilai tercatat per order, bukan biaya operasional per shipment. Tidak tersedia data rute/kemacetan langsung. Target tetap pembanding akademik global saat filter wilayah berubah. Missing tidak diganti nol; KPI07 menggunakan rasio total. Grafik dan status menggunakan presisi penuh sebelum pembulatan tampilan.

## Memperbarui data

Dari root proyek, sesudah ekspor terbaru dan validasi berhasil:

```powershell
python scripts/prepare_streamlit.py
```

Perintah menyalin snapshot CSV dan metrik ke folder data; tidak melakukan ETL atau training. Setelah snapshot diganti, jalankan pengujian dan mulai ulang aplikasi bila dibutuhkan. Cache membaca perubahan metadata snapshot pada run berikutnya.

Jika dashboard sudah dipisah, perintah persiapan tetap dijalankan di proyek DWBI sumber, lalu salin empat berkas hasil pada `DWBI/streamlit_dashboard/data` ke `data` pada repository dashboard. Repo dashboard tidak perlu memuat pipeline ETL/model. Jalankan pengujian, commit dan push snapshot baru setelah diperbarui. Pembaruan database lokal tidak otomatis mengubah snapshot di repo dashboard.

## Pengujian

Dari root proyek:

```powershell
./.venv_streamlit/Scripts/python.exe -m unittest discover -s streamlit_dashboard/tests -v
```

Pengujian membandingkan seluruh tujuh KPI/status dengan scorecard, memastikan grain order, agregasi bulan/wilayah, kasus NULL/denominator nol, batas tanggal, confusion matrix prediksi, dan interaksi app melalui Streamlit AppTest. Angka tampilan dan filter diuji, bukan hanya sintaks Python.

Pada repository dashboard mandiri, perintahnya:

```powershell
./.venv/Scripts/python.exe -m unittest discover -s tests -v
```

## Publikasi melalui Community Cloud

[Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud) menyediakan hosting gratis dan dapat dihubungkan ke repository GitHub. Alur [deploy resmi](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy):

1. Buat repository GitHub khusus dashboard menggunakan akun kelompok.
2. Unggah **isi folder ini** dengan struktur yang tetap: `app.py`, `analytics.py`, `requirements.txt`, `.streamlit/config.toml`, dan folder `data`. Folder tests/README dapat disertakan. Jangan mengunggah seluruh folder DWBI atau virtual environment.
3. Di Community Cloud, hubungkan GitHub dan pilih Create app.
4. Pilih repository/branch tersebut, entrypoint **app.py**, serta versi Python 3.11 pada pengaturan lanjutan bila diperlukan.
5. Deploy dan uji URL `*.streamlit.app`, termasuk filter, tujuh angka default dan akses melalui jendela privat.
6. Masukkan URL yang benar-benar sudah diuji pada laporan. Menjalankan localhost tidak otomatis menghasilkan URL publik.

Jika repository memuat seluruh proyek alih-alih isi folder mandiri, entrypoint/dependency discovery perlu disesuaikan. Paket mandiri direkomendasikan agar versi pustaka dashboard tidak bercampur dengan lingkungan ETL/model.

Tidak ada repository yang dibuat, tidak ada data yang diunggah ke GitHub, dan belum ada aplikasi online dari langkah persiapan lokal ini. Tautan final menunggu publikasi melalui akun kelompok dan kepastian platform untuk penilaian.
