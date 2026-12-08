from pathlib import Path
import re
import shutil
import subprocess
import urllib.parse
import webbrowser


def normalisasi_no_wa(no_wa: str) -> str:
    angka = re.sub(r"\D", "", no_wa or "")
    if angka.startswith("0"):
        return "62" + angka[1:]
    return angka


def susun_pesan_wa(
    nama_siswa: str,
    jenjang: str,
    nama_ortu: str,
    tanggal: str,
    jam_sesi: str,
    daftar_nama_mapel: list[str],
    materi: str,
    ada_kuis: bool,
    mapel_kuis: str,
    skor_kuis: str,
    info_kuis: dict[str, str],
    catatan_guru: str,
    total_tagihan_rp: str,
    info_pembayaran: str,
) -> str:
    sapaan = f"Yth. {nama_ortu}" if nama_ortu.strip() else "Yth. Bapak/Ibu Wali Murid"
    mapel_teks = ", ".join(daftar_nama_mapel) if daftar_nama_mapel else "-"
    jam_teks = jam_sesi.strip() if jam_sesi.strip() else "-"
    materi_teks = materi.strip() if materi.strip() else "-"
    catatan_teks = catatan_guru.strip() if catatan_guru.strip() else "-"

    if ada_kuis:
        mapel_k = mapel_kuis.strip() if mapel_kuis.strip() else mapel_teks
        bagian_kuis = (
            f"*2. Hasil Evaluasi / Kuis*\n"
            f"- Status Kuis: Ada ({mapel_k})\n"
            f"- Nilai Hari Ini: *{skor_kuis}*\n"
            f"- Perkembangan: {info_kuis.get('ringkasan_perbandingan', '-')} | "
            f"Rata-rata: {info_kuis.get('rata_rata', '-')}\n"
        )
    else:
        bagian_kuis = (
            "*2. Hasil Evaluasi / Kuis*\n"
            "- Status Kuis: Tidak ada kuis pada sesi ini\n"
        )

    return (
        f"*LAPORAN HASIL LES & TAGIHAN*\n"
        f"Kepada {sapaan}\n\n"
        f"*1. Info Sesi*\n"
        f"- Tanggal: {tanggal} | Jam: {jam_teks}\n"
        f"- Siswa: {nama_siswa} ({jenjang})\n"
        f"- Mapel: {mapel_teks}\n"
        f"- Materi Dipelajari: {materi_teks}\n\n"
        f"{bagian_kuis}"
        f"- Catatan Guru: {catatan_teks}\n\n"
        f"*3. Tagihan Sesi Ini*\n"
        f"- Total Tagihan: *{total_tagihan_rp}* (Belum Lunas)\n"
        f"- Pembayaran: {info_pembayaran}\n\n"
        f"Terima kasih."
    )


def susun_pesan_pengingat_tagihan(
    nama_ortu: str,
    nama_siswa: str,
    jenjang: str,
    daftar_sesi_belum_lunas: list[dict[str, str]],
    total_tunggakan_rp: str,
    info_pembayaran: str,
) -> str:
    sapaan = f"Yth. {nama_ortu}" if nama_ortu.strip() else "Yth. Bapak/Ibu Wali Murid"
    rincian_baris: list[str] = []
    for sesi in daftar_sesi_belum_lunas:
        tgl = sesi.get("tanggal", "-")
        mapel = sesi.get("daftar_mapel", "-")
        nominal = int(re.sub(r"\D", "", sesi.get("total_tagihan", "0") or "0") or 0)
        nominal_fmt = f"Rp {nominal:,}".replace(",", ".")
        rincian_baris.append(f"- {tgl} ({mapel}): {nominal_fmt}")

    teks_rincian = "\n".join(rincian_baris) if rincian_baris else "- Tidak ada rincian"

    return (
        f"PENGINGAT TAGIHAN LES PRIVAT\n"
        f"Kepada {sapaan}\n"
        f"Siswa: {nama_siswa} ({jenjang})\n\n"
        f"Rincian sesi yang berstatus *Belum Lunas*:\n"
        f"{teks_rincian}\n\n"
        f"Total Tagihan Belum Lunas: *{total_tunggakan_rp}*\n"
        f"Pembayaran: {info_pembayaran}\n\n"
        f"Apabila sudah melakukan transfer, mohon konfirmasinya. Terima kasih."
    )


def _cari_executable_windows() -> tuple[str | None, str | None]:
    ps_candidates = [
        shutil.which("powershell.exe"),
        "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe",
    ]
    cmd_candidates = [
        shutil.which("cmd.exe"),
        "/mnt/c/Windows/System32/cmd.exe",
    ]
    ps_path = next((p for p in ps_candidates if p and Path(p).exists()), None)
    cmd_path = next((c for c in cmd_candidates if c and Path(c).exists()), None)
    return ps_path, cmd_path


def buka_notifikasi_wa(no_wa: str, pesan: str) -> str:
    nomor = normalisasi_no_wa(no_wa)
    teks_encoded = urllib.parse.quote(pesan)
    url = f"https://wa.me/{nomor}?text={teks_encoded}"

    ps_path, cmd_path = _cari_executable_windows()

    if ps_path:
        try:
            subprocess.run(
                [ps_path, "-NoProfile", "-Command", f'Start-Process "{url}"'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            return url
        except Exception:
            pass

    if cmd_path:
        try:
            subprocess.run(
                [cmd_path, "/c", "start", "", url],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            return url
        except Exception:
            pass

    if Path("/proc/version").exists() and "microsoft" in Path("/proc/version").read_text(encoding="utf-8", errors="ignore").lower():
        return url

    try:
        webbrowser.open(url)
    except Exception:
        pass
    return url
