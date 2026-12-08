from datetime import datetime
import re
from config import FILE_RIWAYAT, FILE_SISWA, FILE_TARIF, FOLDER_RAPOR, INFO_PEMBAYARAN
from grafik_rapor import buat_grafik_kuis
from notifikasi_wa import buka_notifikasi_wa, susun_pesan_pengingat_tagihan, susun_pesan_wa
from perhitungan import (
    evaluasi_nilai_kuis,
    format_rupiah,
    hitung_total_tagihan,
    parse_angka_aman,
    parse_skor_aman,
)
from penyimpanan import baca_csv_ke_list_dict, simpan_list_dict_ke_csv, tambah_riwayat_sesi
from laporan_fase4 import lihat_jadwal_rutin, lihat_rekap_bulanan

KOLOM_RIWAYAT = [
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


def buat_id_sesi_berikutnya(riwayat: list[dict[str, str]]) -> str:
    nomor_terbesar = 0
    for baris in riwayat:
        id_str = baris.get("id_sesi", "")
        cocok = re.search(r"(\d+)$", id_str.strip())
        if cocok:
            val = int(cocok.group(1))
            if val > nomor_terbesar:
                nomor_terbesar = val
    return f"SESI-{nomor_terbesar + 1:04d}"


def pilih_siswa(daftar_siswa: list[dict[str, str]]) -> dict[str, str]:
    print("\n--- Daftar Siswa ---")
    for idx, siswa in enumerate(daftar_siswa, start=1):
        print(f"[{idx}] {siswa['nama_siswa']} ({siswa['jenjang']})")

    while True:
        pilihan = input("Pilih nomor siswa: ").strip()
        if pilihan.isdigit():
            nomor = int(pilihan)
            if 1 <= nomor <= len(daftar_siswa):
                return daftar_siswa[nomor - 1]
        print("Pilihan tidak valid. Masukkan angka sesuai daftar.")


def pilih_mapel(daftar_tarif: list[dict[str, str]]) -> list[dict[str, str]]:
    print("\n--- Daftar Mata Pelajaran (Tarif Flat Rp 15.000/jam) ---")
    for idx, mapel in enumerate(daftar_tarif, start=1):
        tarif_fmt = format_rupiah(parse_angka_aman(mapel.get("tarif_per_sesi", 0)))
        print(f"[{idx}] {mapel['nama_mapel']} ({tarif_fmt})")

    while True:
        mentah = input("Pilih nomor mapel (pisahkan koma jika >1, misal 1,2): ").strip()
        potongan = [bagian.strip() for bagian in mentah.split(",") if bagian.strip()]

        if potongan and all(p.isdigit() and 1 <= int(p) <= len(daftar_tarif) for p in potongan):
            terpilih: list[dict[str, str]] = []
            for p in potongan:
                item = daftar_tarif[int(p) - 1]
                if item not in terpilih:
                    terpilih.append(item)
            return terpilih

        print("Input mapel tidak valid. Contoh yang benar: 1 atau 1,2.")


def ambil_seri_kuis_siswa(
    riwayat_lama: list[dict[str, str]],
    id_siswa: str,
    mapel_kuis: str,
    tanggal_baru: str,
    skor_baru: float,
) -> tuple[list[str], list[float]]:
    daftar_tanggal: list[str] = []
    daftar_skor: list[float] = []

    for baris in riwayat_lama:
        cocok_siswa = baris.get("id_siswa") == id_siswa
        ada_nilai = baris.get("ada_kuis") == "Ya"
        cocok_mapel = (not mapel_kuis) or (
            baris.get("mapel_kuis", "").strip().lower() == mapel_kuis.strip().lower()
        )
        skor_lama = parse_skor_aman(baris.get("skor_kuis"))
        if cocok_siswa and ada_nilai and cocok_mapel and skor_lama is not None:
            daftar_tanggal.append(baris.get("tanggal", ""))
            daftar_skor.append(skor_lama)

    daftar_tanggal.append(tanggal_baru)
    daftar_skor.append(skor_baru)
    return daftar_tanggal, daftar_skor


def jalankan_sesi() -> None:
    daftar_siswa = baca_csv_ke_list_dict(FILE_SISWA)
    daftar_tarif = baca_csv_ke_list_dict(FILE_TARIF)
    riwayat_lama = baca_csv_ke_list_dict(FILE_RIWAYAT)

    if not daftar_siswa or not daftar_tarif:
        print("Pastikan file data/siswa.csv dan data/tarif_mapel.csv sudah terisi.")
        return

    print("\n=== PENCATATAN SESI LES PRIVAT ===")

    tanggal_default = datetime.now().strftime("%Y-%m-%d")
    tanggal = input(f"Tanggal [{tanggal_default}]: ").strip() or tanggal_default
    jam_sesi = input("Jam sesi (misal 16:00-17:30): ").strip()

    siswa = pilih_siswa(daftar_siswa)
    mapel_terpilih = pilih_mapel(daftar_tarif)

    kode_mapel_list = [m["kode_mapel"] for m in mapel_terpilih]
    nama_mapel_list = [m["nama_mapel"] for m in mapel_terpilih]

    materi = input("Ringkasan materi hari ini: ").strip()

    jawab_kuis = input("Apakah ada nilai kuis/tes hari ini? (y/n): ").strip().lower()
    ada_kuis = jawab_kuis in ("y", "ya")

    mapel_kuis = ""
    skor_kuis_str = ""
    nilai_angka: float | None = None
    info_kuis: dict[str, str] = {"ringkasan_perbandingan": "-", "rata_rata": "-"}

    if ada_kuis:
        if len(nama_mapel_list) == 1:
            mapel_kuis = nama_mapel_list[0]
        else:
            mapel_kuis = input(f"Mapel yang dikuis ({', '.join(nama_mapel_list)}): ").strip()

        while True:
            nilai_input = input("Masukkan nilai kuis (0-100): ").strip()
            skor_valid = parse_skor_aman(nilai_input)
            if skor_valid is not None:
                nilai_angka = skor_valid
                skor_kuis_str = f"{nilai_angka:g}"
                info_kuis = evaluasi_nilai_kuis(riwayat_lama, siswa["id_siswa"], nilai_angka)
                break
            print("Nilai harus berupa angka antara 0 sampai 100.")

    catatan_guru = input("Catatan perkembangan / PR untuk siswa: ").strip()
    
    total_tagihan = hitung_total_tagihan(jam_sesi=jam_sesi, tarif_per_jam=TARIF_FLAT_PER_JAM)
    total_tagihan_rp = format_rupiah(total_tagihan)

    id_sesi = buat_id_sesi_berikutnya(riwayat_lama)

    baris_baru = {
        "id_sesi": id_sesi,
        "tanggal": tanggal,
        "jam_sesi": jam_sesi,
        "id_siswa": siswa["id_siswa"],
        "nama_siswa": siswa["nama_siswa"],
        "daftar_mapel": ";".join(nama_mapel_list),
        "materi": materi,
        "ada_kuis": "Ya" if ada_kuis else "Tidak",
        "mapel_kuis": mapel_kuis,
        "skor_kuis": skor_kuis_str,
        "catatan_guru": catatan_guru,
        "total_tagihan": str(total_tagihan),
        "status_bayar": "Belum Lunas",
    }

    tambah_riwayat_sesi(FILE_RIWAYAT, baris_baru)

    path_grafik = None
    if ada_kuis and nilai_angka is not None:
        tgl_seri, skor_seri = ambil_seri_kuis_siswa(
            riwayat_lama=riwayat_lama,
            id_siswa=siswa["id_siswa"],
            mapel_kuis=mapel_kuis,
            tanggal_baru=tanggal,
            skor_baru=nilai_angka,
        )
        path_grafik = buat_grafik_kuis(
            nama_siswa=siswa["nama_siswa"],
            mapel=mapel_kuis,
            daftar_tanggal=tgl_seri,
            daftar_skor=skor_seri,
            folder_output=FOLDER_RAPOR,
        )

    pesan = susun_pesan_wa(
        nama_siswa=siswa["nama_siswa"],
        jenjang=siswa["jenjang"],
        nama_ortu=siswa["nama_ortu"],
        tanggal=tanggal,
        jam_sesi=jam_sesi,
        daftar_nama_mapel=nama_mapel_list,
        materi=materi,
        ada_kuis=ada_kuis,
        mapel_kuis=mapel_kuis,
        skor_kuis=skor_kuis_str,
        info_kuis=info_kuis,
        catatan_guru=catatan_guru,
        total_tagihan_rp=total_tagihan_rp,
        info_pembayaran=INFO_PEMBAYARAN,
    )

    print("\n=== RINGKASAN PESAN SIAP KIRIM ===")
    print(pesan)

    url_wa = buka_notifikasi_wa(siswa["no_wa_ortu"], pesan)
    print(f"\n[OK] Tersimpan di {FILE_RIWAYAT.name} ({id_sesi})")
    if path_grafik:
        print(f"[OK] Grafik rapor tersimpan: {path_grafik}")
    print(f"[OK] Link WA: {url_wa}")


def lihat_rekap_tagihan() -> None:
    daftar_siswa = baca_csv_ke_list_dict(FILE_SISWA)
    riwayat = baca_csv_ke_list_dict(FILE_RIWAYAT)

    if not daftar_siswa:
        print("Data siswa kosong.")
        return

    siswa = pilih_siswa(daftar_siswa)
    sesi_siswa = [b for b in riwayat if b.get("id_siswa") == siswa["id_siswa"]]

    print(f"\n=== REKAP TAGIHAN: {siswa['nama_siswa']} ({siswa['jenjang']}) ===")
    if not sesi_siswa:
        print("Belum ada riwayat sesi untuk siswa ini.")
        return

    total_belum_lunas = 0
    total_lunas = 0

    for b in sesi_siswa:
        nominal = parse_angka_aman(b.get("total_tagihan", 0))
        status = b.get("status_bayar", "Belum Lunas")
        if status.strip().lower() == "lunas":
            total_lunas += nominal
        else:
            total_belum_lunas += nominal
        print(
            f"- {b.get('id_sesi')} | {b.get('tanggal')} | {b.get('daftar_mapel')} | "
            f"{format_rupiah(nominal)} | [{status}]"
        )

    print("-" * 55)
    print(f"Total Sudah Lunas : {format_rupiah(total_lunas)}")
    print(f"Total Belum Lunas : {format_rupiah(total_belum_lunas)}")


def tandai_sesi_lunas() -> None:
    riwayat = baca_csv_ke_list_dict(FILE_RIWAYAT)
    belum_lunas = [
        b for b in riwayat if b.get("status_bayar", "Belum Lunas").strip().lower() != "lunas"
    ]

    print("\n=== HAPUS SESI YANG SUDAH LUNAS ===")
    if not belum_lunas:
        print("Tidak ada sesi berstatus Belum Lunas.")
        return

    for idx, b in enumerate(belum_lunas, start=1):
        nominal = parse_angka_aman(b.get("total_tagihan", 0))
        print(
            f"[{idx}] {b.get('id_sesi')} | {b.get('tanggal')} | {b.get('nama_siswa')} | "
            f"{b.get('daftar_mapel')} | {format_rupiah(nominal)}"
        )

    pilihan = input("Pilih nomor sesi yang sudah lunas untuk dihapus (Enter untuk batal): ").strip()
    if not pilihan.isdigit():
        print("Dibatalkan.")
        return

    nomor = int(pilihan)
    if not (1 <= nomor <= len(belum_lunas)):
        print("Nomor tidak valid.")
        return

    sesi_target = belum_lunas[nomor - 1]
    nominal_target = format_rupiah(parse_angka_aman(sesi_target.get("total_tagihan", 0)))
    konfirmasi = input(
        f"Hapus permanen data {sesi_target.get('id_sesi')} ({sesi_target.get('nama_siswa')}, {nominal_target}) karena sudah lunas? (y/n): "
    ).strip().lower()

    if konfirmasi not in ("y", "ya"):
        print("Penghapusan dibatalkan.")
        return

    target_id = sesi_target["id_sesi"]
    riwayat_tersisa = [baris for baris in riwayat if baris.get("id_sesi") != target_id]

    simpan_list_dict_ke_csv(FILE_RIWAYAT, riwayat_tersisa, KOLOM_RIWAYAT)
    print(f"[OK] Sesi {target_id} sudah lunas dan datanya telah dihapus dari {FILE_RIWAYAT.name}.")

def kirim_pengingat_wa() -> None:
    daftar_siswa = baca_csv_ke_list_dict(FILE_SISWA)
    riwayat = baca_csv_ke_list_dict(FILE_RIWAYAT)

    if not daftar_siswa:
        print("Data siswa kosong.")
        return

    siswa = pilih_siswa(daftar_siswa)
    tunggakan = [
        b
        for b in riwayat
        if b.get("id_siswa") == siswa["id_siswa"]
        and b.get("status_bayar", "Belum Lunas").strip().lower() != "lunas"
    ]

    if not tunggakan:
        print(f"Tidak ada tagihan Belum Lunas untuk {siswa['nama_siswa']}.")
        return

    total_tunggakan = sum(parse_angka_aman(b.get("total_tagihan", 0)) for b in tunggakan)
    pesan = susun_pesan_pengingat_tagihan(
        nama_ortu=siswa["nama_ortu"],
        nama_siswa=siswa["nama_siswa"],
        jenjang=siswa["jenjang"],
        daftar_sesi_belum_lunas=tunggakan,
        total_tunggakan_rp=format_rupiah(total_tunggakan),
        info_pembayaran=INFO_PEMBAYARAN,
    )

    print("\n=== PESAN PENGINGAT TAGIHAN ===")
    print(pesan)
    url_wa = buka_notifikasi_wa(siswa["no_wa_ortu"], pesan)
    print(f"\n[OK] Link WA pengingat: {url_wa}")


def menu_utama() -> None:
    while True:
        print("\n==============================")
        print(" SISTEM LES PRIVAT - FASE 4")
        print("==============================")
        print("[1] Catat Sesi Les Baru")
        print("[2] Lihat Rekap Tagihan Siswa")
        print("[3] Konfirmasi Lunas & Hapus Data Sesi")
        print("[4] Kirim Pengingat Tagihan WA")
        print("[5] Lihat Jadwal Les Rutin Mingguan")
        print("[6] Lihat Rekap Bulanan")
        print("[0] Keluar")

        pilih = input("Pilih menu: ").strip()
        if pilih == "1":
            jalankan_sesi()
        elif pilih == "2":
            lihat_rekap_tagihan()
        elif pilih == "3":
            tandai_sesi_lunas()
        elif pilih == "4":
            kirim_pengingat_wa()
        elif pilih == "5":
            lihat_jadwal_rutin()
        elif pilih == "6":
            lihat_rekap_bulanan()
        elif pilih == "0":
            print("Keluar dari program. Sampai jumpa!")
            break
        else:
            print("Pilihan menu tidak valid.")

if __name__ == "__main__":
    menu_utama()
