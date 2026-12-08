from pathlib import Path

from config import FILE_RIWAYAT, FILE_SISWA, TARIF_FLAT_PER_JAM
from perhitungan import (
    format_rupiah,
    hitung_durasi_jam,
    hitung_total_tagihan,
    parse_angka_aman,
    parse_skor_aman,
)
from penyimpanan import baca_csv_ke_list_dict


FILE_JADWAL = Path("data/jadwal_rutin.csv")

URUTAN_HARI = {
    "senin": 1,
    "selasa": 2,
    "rabu": 3,
    "kamis": 4,
    "jumat": 5,
    "jum'at": 5,
    "sabtu": 6,
    "minggu": 7,
    "ahad": 7,
}


def lihat_jadwal_rutin() -> None:
    daftar_siswa = baca_csv_ke_list_dict(FILE_SISWA)
    jadwal = baca_csv_ke_list_dict(FILE_JADWAL)

    peta_ortu = {
        s.get("id_siswa", "").strip(): s.get("nama_ortu", "").strip()
        for s in daftar_siswa
    }

    print("\n=== JADWAL LES RUTIN MINGGUAN ===")
    if not jadwal:
        print("Belum ada data di data/jadwal_rutin.csv.")
        return

    jadwal_terurut = sorted(
        jadwal,
        key=lambda item: (
            URUTAN_HARI.get(item.get("hari", "").strip().lower(), 99),
            item.get("jam_rutin", "").strip(),
            item.get("nama_siswa", "").strip(),
        ),
    )

    for item in jadwal_terurut:
        hari = item.get("hari", "-").strip()
        jam = item.get("jam_rutin", "-").strip()
        nama = item.get("nama_siswa", "-").strip()[:20]
        jenjang = item.get("jenjang", "-").strip()
        mapel = item.get("mapel_rutin", "-").strip()
        id_siswa = item.get("id_siswa", "").strip()
        ortu = peta_ortu.get(id_siswa, "")
        estimasi_rp = format_rupiah(
            hitung_total_tagihan(jam_sesi=jam, tarif_per_jam=TARIF_FLAT_PER_JAM)
        )
        info_ortu = f" | Ortu: {ortu}" if ortu else ""
        print(
            f"- {hari:<7} | {jam:<11} | {nama:<20} | {jenjang:<6} | "
            f"Mapel: {mapel} | Est: {estimasi_rp}/sesi{info_ortu}"
        )


def _ambil_daftar_bulan(riwayat: list[dict[str, str]]) -> list[str]:
    bulan_set: set[str] = set()
    for baris in riwayat:
        tgl = baris.get("tanggal", "").strip()
        if len(tgl) >= 7 and tgl[4] == "-":
            bulan_set.add(tgl[:7])
    return sorted(bulan_set, reverse=True)


def lihat_rekap_bulanan() -> None:
    riwayat = baca_csv_ke_list_dict(FILE_RIWAYAT)
    if not riwayat:
        print("\nBelum ada riwayat sesi untuk direkap.")
        return

    daftar_bulan = _ambil_daftar_bulan(riwayat)
    print("\n=== REKAP BULANAN LES PRIVAT ===")
    if daftar_bulan:
        print("Bulan tersedia:", ", ".join(daftar_bulan))

    target_bulan = input(
        "Masukkan bulan (YYYY-MM, misal 2026-12) atau Enter untuk semua: "
    ).strip()

    sesi_filter = riwayat
    if target_bulan:
        sesi_filter = [
            b for b in riwayat if b.get("tanggal", "").strip().startswith(target_bulan)
        ]

    if not sesi_filter:
        print(f"Tidak ada data sesi untuk periode '{target_bulan}'.")
        return

    mode_flat = (
        input(
            "Hitung ulang tagihan pakai tarif flat Rp 15.000/jam? (y/Enter pakai data CSV): "
        )
        .strip()
        .lower()
        in ("y", "ya")
    )

    rekap_per_siswa: dict[str, dict[str, object]] = {}
    total_sesi_semua = 0
    total_jam_semua = 0.0
    total_tagihan_semua = 0

    for b in sesi_filter:
        id_siswa = (
            b.get("id_siswa", "").strip()
            or b.get("nama_siswa", "Tanpa Nama").strip()
        )
        nama_siswa = b.get("nama_siswa", "Tanpa Nama").strip()
        jam_sesi = b.get("jam_sesi", "").strip()
        durasi = hitung_durasi_jam(jam_sesi, default_jam=1.0)

        if mode_flat:
            nominal = hitung_total_tagihan(
                jam_sesi=jam_sesi, tarif_per_jam=TARIF_FLAT_PER_JAM
            )
        else:
            nominal = parse_angka_aman(b.get("total_tagihan", 0))
            if nominal == 0 and jam_sesi:
                nominal = hitung_total_tagihan(
                    jam_sesi=jam_sesi, tarif_per_jam=TARIF_FLAT_PER_JAM
                )

        if id_siswa not in rekap_per_siswa:
            rekap_per_siswa[id_siswa] = {
                "nama": nama_siswa,
                "jumlah_sesi": 0,
                "total_jam": 0.0,
                "total_tagihan": 0,
                "skor_kuis": [],
            }

        data_s = rekap_per_siswa[id_siswa]
        data_s["jumlah_sesi"] = int(data_s["jumlah_sesi"]) + 1
        data_s["total_jam"] = round(float(data_s["total_jam"]) + durasi, 2)
        data_s["total_tagihan"] = int(data_s["total_tagihan"]) + nominal

        if b.get("ada_kuis") == "Ya":
            skor = parse_skor_aman(b.get("skor_kuis"))
            if skor is not None:
                daftar_skor: list[float] = data_s["skor_kuis"]  # type: ignore[assignment]
                daftar_skor.append(skor)

        total_sesi_semua += 1
        total_jam_semua = round(total_jam_semua + durasi, 2)
        total_tagihan_semua += nominal

    periode_label = target_bulan if target_bulan else "Semua Periode"
    sumber_tarif = "Tarif Flat Rp 15.000/jam" if mode_flat else "Nominal CSV"
    print(f"\n--- Ringkasan Periode: {periode_label} ({sumber_tarif}) ---")

    for data_s in rekap_per_siswa.values():
        nama = str(data_s["nama"])[:20]
        jml = int(data_s["jumlah_sesi"])
        jam = float(data_s["total_jam"])
        tagihan = format_rupiah(int(data_s["total_tagihan"]))
        skor_list: list[float] = data_s["skor_kuis"]  # type: ignore[assignment]
        rata_kuis = f"{sum(skor_list) / len(skor_list):.1f}" if skor_list else "-"
        print(
            f"- {nama:<20} | {jml:>2} sesi | {jam:>4g} jam | "
            f"Rata2 Kuis: {rata_kuis:>4} | Tagihan: {tagihan}"
        )

    print("-" * 76)
    print(
        f"TOTAL: {total_sesi_semua} sesi | {total_jam_semua:g} jam | "
        f"Total Tagihan: {format_rupiah(total_tagihan_semua)}"
    )
