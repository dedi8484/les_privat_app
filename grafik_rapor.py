from pathlib import Path
import matplotlib.pyplot as plt

from perhitungan import parse_skor_aman


def buat_grafik_kuis(
    nama_siswa: str,
    mapel: str,
    daftar_tanggal: list[str],
    daftar_skor: list[float],
    folder_output: Path,
) -> Path | None:
    pasangan_bersih: list[tuple[str, float]] = []
    for tgl, skor in zip(daftar_tanggal, daftar_skor):
        skor_val = parse_skor_aman(skor)
        if skor_val is not None:
            pasangan_bersih.append((str(tgl).strip(), skor_val))

    if not pasangan_bersih:
        return None

    # Urutkan berdasarkan tanggal (format YYYY-MM-DD akan terurut kronologis secara leksikografis)
    pasangan_terurut = sorted(pasangan_bersih, key=lambda item: item[0])

    # Hitung kemunculan tanggal yang sama agar label sumbu X tidak tumpang tindih
    total_per_tanggal: dict[str, int] = {}
    for tgl, _ in pasangan_terurut:
        total_per_tanggal[tgl] = total_per_tanggal.get(tgl, 0) + 1

    urutan_per_tanggal: dict[str, int] = {}
    label_x: list[str] = []
    skor_x: list[float] = []

    for tgl, skor in pasangan_terurut:
        urutan_per_tanggal[tgl] = urutan_per_tanggal.get(tgl, 0) + 1
        if total_per_tanggal[tgl] > 1:
            label_x.append(f"{tgl} (#{urutan_per_tanggal[tgl]})")
        else:
            label_x.append(tgl)
        skor_x.append(skor)

    folder_output.mkdir(parents=True, exist_ok=True)
    rata_rata = sum(skor_x) / len(skor_x)
    posisi_x = list(range(1, len(skor_x) + 1))

    plt.figure(figsize=(8, 4.5))
    plt.plot(posisi_x, skor_x, marker="o", linewidth=2, label="Nilai Kuis")
    plt.axhline(
        rata_rata,
        linestyle="--",
        linewidth=1.5,
        label=f"Rata-rata ({rata_rata:.1f})",
    )

    for x, y in zip(posisi_x, skor_x):
        plt.annotate(
            f"{y:g}",
            (x, y),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            fontsize=9,
        )

    plt.title(f"Perkembangan Nilai Kuis - {nama_siswa} ({mapel})")
    plt.xlabel("Tanggal Sesi Kuis")
    plt.ylabel("Nilai (0 - 100)")
    plt.ylim(0, 108)
    plt.xticks(posisi_x, label_x, rotation=20, ha="right")
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend()
    plt.tight_layout()

    nama_aman = f"{nama_siswa}_{mapel}".lower().replace(" ", "_")
    path_gambar = folder_output / f"grafik_{nama_aman}.png"
    plt.savefig(path_gambar, dpi=150)
    plt.close()
    return path_gambar
