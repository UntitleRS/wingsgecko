"""Daftar dialog video dan pembuat suaranya (edge-tts). Satu file per kalimat.

File yang sudah ada dilewati: hapus file-nya untuk membuat ulang.

Jalankan: .venv\\Scripts\\python.exe buat_suara.py
"""
import asyncio
from pathlib import Path

FOLDER = Path(__file__).parent / "suara"

SUARA = {
    "momo": {"voice": "id-ID-GadisNeural", "rate": "+8%", "pitch": "+35Hz"},
    "dito": {"voice": "id-ID-ArdiNeural", "rate": "+5%", "pitch": "+0Hz"},
    "kakak": {"voice": "id-ID-GadisNeural", "rate": "+5%", "pitch": "+0Hz"},
}

# Per adegan: (karakter, subtitle di layar, teks yang dibaca, kata yang dikuningkan)
# "geko" sengaja dieja begitu di teks bacaan supaya tidak terbaca "gecko" berbunyi c.
ADEGAN = [
    [  # 0. pembuka
        ("momo", "Eh, Kak!\nJangan di-scroll dulu.", "Eh, Kak! Jangan di skrol dulu.", ()),
        ("momo", "Bawa aku pulang, dong.", "Bawa aku pulang, dong.", ()),
    ],
    [  # 1. depan toko
        ("dito", "Eh, siapa yang manggil?", "Eh, siapa yang manggil?", ()),
    ],
    [  # 2. masuk toko
        ("kakak", "Halo, Kak!\nSelamat datang di Wings.", "Halo, Kak! Selamat datang di Wings.",
         ("Wings.",)),
        ("dito", "Kak, aku belum pernah\npelihara gecko.", "Kak, aku belum pernah pelihara geko.", ()),
        ("kakak", "Tenang, nanti aku ajarin.", "Tenang, nanti aku ajarin.", ()),
    ],
    [  # 3. pilih gecko
        ("dito", "Aku mau yang ini, deh!", "Aku mau yang ini, deh!", ()),
        ("momo", "Yeay, aku dipilih!", "Yey, aku dipilih!", ()),
    ],
    [  # 4. persiapan
        ("kakak", "Kandangnya harus hangat ya, Kak.", "Kandangnya harus hangat ya, Kak.", ()),
        ("kakak", "Air minumnya yang bersih.", "Air minumnya yang bersih.", ()),
        ("kakak", "Makannya jangkrik atau ulat.", "Makannya jangkrik, atau ulat.", ()),
    ],
    [  # 5. di rumah
        ("dito", "Selamat datang di rumah, Momo!", "Selamat datang di rumah, Momo!", ()),
    ],
    [  # 6. ajakan
        ("momo", "Teman-temanku masih nunggu\ndi Wings, lho.",
         "Teman-temanku masih nunggu di Wings, lho.", ("Wings,",)),
        ("kakak", "Yuk, DM sekarang!", "Yuk, di em sekarang!", ()),
    ],
]


def berkas(adegan, nomor):
    """Voice over di suara_asli/ (nama berakhiran nomor urut 01..14) didahulukan."""
    urut = sum(len(b) for b in ADEGAN[:adegan]) + nomor + 1
    asli = sorted(FOLDER.parent.glob(f"suara_asli/*{urut:02d}.*"))
    return asli[0] if asli else FOLDER / f"a{adegan}_{nomor}.mp3"


async def main():
    import edge_tts

    FOLDER.mkdir(exist_ok=True)
    for a, baris in enumerate(ADEGAN):
        for n, (karakter, _, teks, _) in enumerate(baris):
            tujuan = berkas(a, n)
            if tujuan.exists():
                continue
            sementara = tujuan.with_suffix(".part")
            for percobaan in range(1, 7):
                try:
                    await asyncio.wait_for(
                        edge_tts.Communicate(teks, **SUARA[karakter]).save(str(sementara)), 45)
                    sementara.replace(tujuan)
                    break
                except Exception:
                    if percobaan == 6:
                        raise
                    await asyncio.sleep(4 * percobaan)
            print(f"adegan {a} kalimat {n}: {berkas(a, n).stat().st_size / 6000:.1f} dtk")


if __name__ == "__main__":
    asyncio.run(main())
