from pathlib import Path  # Mengambil kelas Path untuk mengelola lokasi folder/file lintas OS

TARIF_FLAT_PER_JAM = 15000

BASE_DIR = Path(__file__).resolve().parent  # Menentukan folder utama tempat file config.py berada
DATA_DIR = BASE_DIR / "data"  # Mengarah ke subfolder 'data' di dalam folder proyek

FILE_SISWA = DATA_DIR / "siswa.csv"  # Path lengkap menuju file data siswa
FILE_TARIF = DATA_DIR / "tarif_mapel.csv"  # Path lengkap menuju file tarif mata pelajaran
FILE_RIWAYAT = DATA_DIR / "riwayat_sesi.csv"  # Path lengkap menuju file riwayat sesi & tagihan

INFO_PEMBAYARAN = "Transfer BCA 1234567890 a.n. Dedi Irawan"  # Teks info bayar yang muncul di pesan WA

FOLDER_RAPOR = BASE_DIR / "output_rapor"
