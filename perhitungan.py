from datetime import datetime
import re

from config import TARIF_FLAT_PER_JAM


def parse_angka_aman(nilai: object, default: int = 0) -> int:
    if nilai is None:
        return default
    if isinstance(nilai, (int, float)):
        return int(nilai)
    teks = str(nilai).strip()
    if not teks:
        return default
    bersih = re.sub(r"[^\d-]", "", teks)
    if not bersih or bersih == "-":
        return default
    try:
        return int(bersih)
    except ValueError:
        return default


def parse_skor_aman(nilai: object) -> float | None:
    if nilai is None:
        return None
    teks = str(nilai).strip().replace(",", ".")
    if not teks:
        return None
    try:
        angka = float(teks)
        if 0 <= angka <= 100:
            return angka
    except ValueError:
        pass
    return None


def format_rupiah(nominal: int) -> str:
    return f"Rp {nominal:,}".replace(",", ".")


def hitung_durasi_jam(jam_sesi: str, default_jam: float = 1.0) -> float:
    teks = (jam_sesi or "").strip().replace(".", ":")
    cocok = re.search(r"(\d{1,2}:\d{2})\s*[-–to]+\s*(\d{1,2}:\d{2})", teks)
    if not cocok:
        return default_jam

    mulai_str, selesai_str = cocok.group(1), cocok.group(2)
    try:
        mulai = datetime.strptime(mulai_str, "%H:%M")
        selesai = datetime.strptime(selesai_str, "%H:%M")
        selisih_menit = (selesai - mulai).total_seconds() / 60.0
        if selisih_menit <= 0:
            selisih_menit += 24 * 60
        if selisih_menit <= 0:
            return default_jam
        return round(selisih_menit / 60.0, 2)
    except ValueError:
        return default_jam


def hitung_total_tagihan(
    jam_sesi: str = "",
    tarif_per_jam: int = TARIF_FLAT_PER_JAM,
    default_jam: float = 1.0,
) -> int:
    durasi = hitung_durasi_jam(jam_sesi, default_jam=default_jam)
    return int(round(durasi * parse_angka_aman(tarif_per_jam, TARIF_FLAT_PER_JAM)))


def evaluasi_nilai_kuis(
    riwayat_lama: list[dict[str, str]],
    id_siswa: str,
    nilai_sekarang: float,
) -> dict[str, str]:
    skor_lama: list[float] = []
    for baris in riwayat_lama:
        if baris.get("id_siswa") == id_siswa and baris.get("ada_kuis") == "Ya":
            skor = parse_skor_aman(baris.get("skor_kuis"))
            if skor is not None:
                skor_lama.append(skor)

    semua_skor = skor_lama + [nilai_sekarang]
    rata_rata = sum(semua_skor) / len(semua_skor)

    if not skor_lama:
        ringkasan = "Kuis pertama yang tercatat untuk siswa ini"
    else:
        terakhir = skor_lama[-1]
        selisih = nilai_sekarang - terakhir
        if selisih > 0:
            ringkasan = f"Naik {selisih:g} poin dari kuis sebelumnya ({terakhir:g})"
        elif selisih < 0:
            ringkasan = f"Turun {abs(selisih):g} poin dari kuis sebelumnya ({terakhir:g})"
        else:
            ringkasan = f"Sama dengan kuis sebelumnya ({terakhir:g})"

    return {
        "ringkasan_perbandingan": ringkasan,
        "rata_rata": f"{rata_rata:.1f}",
    }
