import csv  # Modul bawaan Python untuk membaca dan menulis file CSV
from pathlib import Path  # Mengelola path file dengan aman


def baca_csv_ke_list_dict(path_file: Path) -> list[dict[str, str]]:
    # Memeriksa apakah file CSV benar-benar ada sebelum dibaca
    if not path_file.exists():
        # Jika belum ada, kembalikan list kosong agar program tidak crash
        return []

    # Membuka file dengan encoding utf-8-sig agar karakter aman (termasuk jika pernah dibuka di Excel)
    with open(path_file, mode="r", encoding="utf-8-sig", newline="") as file_objek:
        # DictReader mengubah tiap baris CSV menjadi dictionary dengan nama kolom sebagai kunci
        reader = csv.DictReader(file_objek)
        # Mengubah seluruh baris menjadi list of dict lalu mengembalikannya
        return list(reader)


def tambah_riwayat_sesi(path_file: Path, baris_data: dict[str, str]) -> None:
    # Menentukan urutan kolom yang harus sama persis dengan header riwayat_sesi.csv
    kolom = [
        "id_sesi",
        "tanggal",
        "jam_sesi",
        "id_siswa",
        "nama_siswa",
        "daftar_mapel",
        "materi",
        "ada_kuis",
        "mapel_kuis",
        "skor_kuis",
        "catatan_guru",
        "total_tagihan",
        "status_bayar",
    ]

    # Mengecek apakah file belum ada atau ukurannya masih 0 byte (kosong)
    file_baru_atau_kosong = not path_file.exists() or path_file.stat().st_size == 0

    # Membuka file dengan mode 'a' (append = menambah di bagian paling bawah tanpa menghapus isi lama)
    with open(path_file, mode="a", encoding="utf-8-sig", newline="") as file_objek:
        # DictWriter menulis dictionary ke baris CSV sesuai urutan 'kolom'
        writer = csv.DictWriter(file_objek, fieldnames=kolom)

        # Jika file baru atau kosong, tulis baris judul kolom (header) terlebih dahulu
        if file_baru_atau_kosong:
            writer.writeheader()

        # Menulis satu baris data sesi baru ke dalam file CSV
        writer.writerow(baris_data)

def simpan_list_dict_ke_csv(path_file: Path, data: list[dict[str, str]], fieldnames: list[str]) -> None:
    path_file.parent.mkdir(parents=True, exist_ok=True)
    with path_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
