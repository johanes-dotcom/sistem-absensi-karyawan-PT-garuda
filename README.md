# Sistem Absensi Biometrik (Biometric Attendance System)

Sistem absensi otomatis berbasis biometrik yang menggunakan teknologi pengenalan wajah (face recognition) dan sidik jari (fingerprint recognition) untuk meningkatkan akurasi, keamanan, dan efisiensi pencatatan kehadiran.

## 🎯 Fitur Sistem

- **Registrasi Wajah**: Capture dan simpan data wajah pengguna
- **Registrasi Sidik Jari**: Daftarkan sidik jari pengguna melalui sensor
- **Verifikasi Wajah**: Deteksi dan verifikasi wajah secara real-time
- **Verifikasi Sidik Jari**: Validasi sidik jari sebagai verifikasi tambahan
- **Pencatatan Absensi**: Catat waktu masuk dan keluar secara otomatis
- **Database SQLite**: Simpan data pengguna dan riwayat absensi (tidak perlu instalasi server)
- **Dashboard Interaktif**: Tampilan modern dengan CustomTkinter

## 🛠️ Teknologi yang Digunakan

- **Bahasa**: Python
- **GUI**: CustomTkinter
- **Computer Vision**: OpenCV, face_recognition
- **Database**: SQLite (lokal, tidak perlu server)
- **Hardware**: Arduino/ESP32 + Sensor Fingerprint (R307/AS608)

## 📋 Persiapan

### 1. Install Dependencies

```
bash
pip install -r requirements.txt
```

### 2. Menjalankan Aplikasi

```
bash
python main.py
```

Database SQLite (`absensi.db`) akan dibuat secara otomatis!

## 🚀 Cara Menjalankan

```
bash
python main.py
```

## 📖 Panduan Penggunaan

### Registrasi Pengguna Baru

1. Klik menu "Registrasi"
2. Isi data: Nama, ID Karyawan, Departemen
3. Klik "Capture Wajah" - posisikan wajah di depan kamera
4. Klik "Capture Fingerprint" - tempelkan jari pada sensor
5. Klik "Daftar Sekarang"

### Absensi

**Metode 1 - Wajah:**
1. Klik "Absensi Wajah"
2. Klik "Mulai Deteksi"
3. Posisikan wajah di depan kamera
4. Sistem akan otomatis mencatat absensi

**Metode 2 - Fingerprint:**
1. Klik "Absensi Fingerprint"
2. Klik "Mulai Deteksi Fingerprint"
3. Tempelkan jari pada sensor
4. Sistem akan memverifikasi dan mencatat absensi

### Riwayat Absensi

Lihat menu "Riwayat Absensi" untuk melihat data kehadiran.

## 📁 Struktur File

```
Sistem absensi/
├── config.py              # Konfigurasi sistem
├── database.py            # Modul database SQLite
├── fingerprint.py         # Modul sensor fingerprint
├── face_recognition.py   # Modul pengenalan wajah
├── main.py                # Aplikasi utama (GUI)
├── requirements.txt       # Dependencies Python
├── absensi.db             # Database SQLite (otomatis dibuat)
└── README.md              # Dokumentasi
```

## ⚠️ Catatan

- Menggunakan **mock fingerprint sensor** untuk testing tanpa hardware
- Untuk penggunaan nyata dengan hardware fingerprint, ubah `use_mock=True` menjadi `use_mock=False` di `main.py`
- Untuk camera, sesuaikan `CAMERA_INDEX` di `config.py`
- Model face recognition 'hog' lebih cepat, 'cnn' lebih akurat

## 🔧 Troubleshooting

**Error: No module named 'face_recognition'**
```
bash
pip install dlib face-recognition
```

**Error: Cannot access camera**
- Pastikan tidak ada aplikasi lain yang menggunakan kamera
- Coba ubah `CAMERA_INDEX` ke 1 atau nilai lainnya

**Database error**
- Database SQLite (`absensi.db`) akan dibuat otomatis
- Tidak perlu konfigurasi tambahan

## 📄 License

MIT License
