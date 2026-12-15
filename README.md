# FrameLab – Video Processing Studio

Proyek UAS Teknik Pengolahan Multimedia A2 — Pendidikan Komputer, FKIP, Universitas Lambung Mangkurat.

## Instalasi (Windows)

1. Ekstrak ZIP ke satu folder. Pastikan Python 3.10–3.12 sudah tersedia dan dapat dipanggil dari terminal.
2. Buka folder proyek di VS Code, kemudian buka Terminal.
3. Jalankan perintah berikut:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

4. Buka alamat lokal yang muncul pada terminal (biasanya http://localhost:8501).
5. Unggah MP4 atau klik **Coba video contoh**. Pilih alat di menu samping. Buka **Beranda** untuk mengganti sumber video.

Alternatif tanpa mengetik perintah: klik dua kali `instal_windows.bat` untuk instalasi pertama, kemudian `jalankan_windows.bat` untuk membuka aplikasi. Tidak memerlukan XAMPP, database, atau Laravel.

## Instalasi (Linux/macOS)

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

## Cara menggunakan fitur

Gunakan **Informasi video** untuk memeriksa sumber. Di **Ekstraksi frame**, tiga nomor awal dapat diubah sebelum mengunduh PNG. **Perbandingan frame** menampilkan selisih dua frame berurutan. Pilihan **Ubah ukuran**, **Rotasi**, dan **Balik video** berada di menu **Transformasi**. Gunakan **Atur ulang** untuk mengembalikan parameter awal.

**Riwayat** menampilkan hasil dari sesi aktif. Pilih **Buka hasil** untuk memutar dan mengunduhnya. Setelah sesi berakhir, file tetap tersedia di folder lokal `hasil_pengolahan/`. **Panduan** dapat dibuka sebelum memilih video.

| Fitur | Cara menggunakan | Dasar pengolahan |
|---|---|---|
| Input | Unggah MP4 atau gunakan contoh | `cv2.VideoCapture` |
| Informasi | Pilih Informasi Video | `cap.get` untuk metadata; durasi = jumlah frame / FPS |
| Ekstraksi | Pilih Ekstraksi Frame, unduh PNG bila diperlukan | `CAP_PROP_POS_FRAMES` dan `read` pada awal, tengah, akhir |
| Grayscale | Pilih menu, lihat preview, proses dan unduh | `cv2.cvtColor` dari BGR ke grayscale |
| Brightness & Contrast | Atur dua slider, proses dan unduh | I baru = alpha × I lama + beta; `np.clip` membatasi 0–255 |
| Frame Difference | Pilih nomor frame; tampil dua frame berurutan dan perbedaannya | `cv2.absdiff` untuk selisih absolut per piksel |
| Resize | Pilih resolusi atau persentase | `cv2.resize` |
| Rotasi | Pilih 90, 180, atau 270 derajat searah jarum jam | `cv2.rotate` |
| Flip | Pilih horizontal atau vertikal | `cv2.flip` dengan kode 1 atau 0 |
| Slicing | Atur awal dan akhir dalam detik | Waktu dikonversi ke indeks frame; akhir tidak disertakan |
| Watermark | Isi teks, posisi, dan ukuran | `cv2.putText` dan penghitungan koordinat teks |
| Simpan | Klik Proses & simpan, lalu Unduh hasil MP4 | `cv2.VideoWriter`; FFmpeg mengubah codec menjadi H.264 |

Preview frame muncul sebelum proses penuh. Video hasil disimpan permanen di folder `hasil_pengolahan/` dengan nama unik, dan dapat diunduh ke folder pilihan. PNG hasil analisis dapat diunduh. Batas upload Streamlit adalah 100 MB. Pengolahan diterapkan pada seluruh video kecuali slicing. Frame difference menghasilkan N−1 frame karena setiap frame output adalah perbedaan pasangan berurutan. Setiap pengolahan dimulai dari video asli; untuk menerapkan beberapa efek berturut-turut, unggah hasil sebelumnya sebagai input baru.

## Struktur proyek

- `instal_windows.bat` dan `jalankan_windows.bat`: instalasi dan peluncuran otomatis di Windows.
- `.streamlit/config.toml`: tema gelap dengan aksen ungu.
- `hasil_pengolahan/`: dibuat otomatis saat aplikasi berjalan, menyimpan MP4 hasil pengguna.

- `app.py` dan `studio.css`: antarmuka Streamlit berbahasa Indonesia, input, pengaturan, preview, pesan kesalahan, unduh.
- `processing.py`: fungsi pengolahan video dan frame.
- `requirements.txt`: library yang diperlukan.
- `uji.py`: pembuatan contoh sintetis jika belum tersedia dan pengujian fungsi.
- `pengujian/video_asli.mp4`: video sintetis yang sama untuk seluruh pengujian.
- `pengujian/hasil/`: hasil PNG, JSON, serta 12 video MP4.
- `pengujian/hasil_pengujian.csv`: catatan hasil aktual pengujian otomatis.
- `panduan_demonstrasi.md`: susunan demonstrasi 5–10 menit.

## Pengujian ulang

Jalankan `.venv\Scripts\python.exe uji.py` di Windows (atau `.venv/bin/python uji.py` di Linux/macOS). Pengujian ulang memperbarui bukti pengujian contoh di folder `pengujian/hasil`, tanpa menimpa video asli.

Pengujian otomatis memeriksa metadata, tiga frame, operasi piksel, rotasi/flip, posisi watermark, durasi slicing, pembacaan seluruh frame output, serta penolakan video rusak dan parameter tidak valid. Video contoh 320 × 240, 15 FPS, 120 frame, 8 detik; hasil slicing 2–5 detik memiliki 45 frame. Seluruh pengujian otomatis lulus di lingkungan pembuatan.

## Batasan dan verifikasi sebelum pengumpulan

- Antarmuka Streamlit telah divalidasi pada halaman lokal dengan video contoh. Sebelum dikumpulkan, tetap uji upload video MP4 milik kelompok dan seluruh tombol pada perangkat yang digunakan untuk demonstrasi.
- Video hasil tidak membawa audio sumber. Fokus proyek adalah pengolahan frame visual; audio tidak diwajibkan pada spesifikasi tugas.
- Dimensi ganjil dapat ditambah satu piksel agar sesuai dengan codec output. Durasi didasarkan pada metadata FPS dan frame; video dengan FPS variabel dapat memiliki perbedaan waktu.
- Watermark paling sesuai untuk teks Latin biasa; font bawaan OpenCV tidak mendukung semua karakter Unicode.
- File contoh sintetis disiapkan untuk memudahkan pengujian. Kelompok dapat menggantinya dengan video sendiri dan menguji semua fitur melalui aplikasi; skrip uji otomatis menggunakan metadata video contoh yang telah ditetapkan.
- Rekam video demonstrasi kelompok sendiri. Panduan demonstrasi bukan pengganti video demonstrasi.
