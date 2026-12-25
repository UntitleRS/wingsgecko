"""Membuat tiga backsound orisinal (disintesis dari nol) dan contoh campurannya.

Jalankan:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup -P buat_musik.py
"""
import wave
from pathlib import Path

import aud
import numpy as np

PROYEK = Path(__file__).resolve().parent
FOLDER = PROYEK / "musik"
SR = 44100
PANJANG = 32  # detik, cukup untuk video 30 detik
acak = np.random.default_rng(5)


def hz(nada):
    """'C5' -> frekuensi."""
    urutan = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    return 440 * 2 ** ((12 * (int(nada[1]) + 1) + urutan[nada[0]] - 69) / 12)


def waktu(durasi):
    return np.arange(int(durasi * SR)) / SR


def sampul(bunyi, serang=0.005, lepas=0.02):
    a, l = int(serang * SR), int(lepas * SR)
    bunyi[:a] *= np.linspace(0, 1, a)
    bunyi[-l:] *= np.linspace(1, 0, l)
    return bunyi


def marimba(f, durasi=0.5):
    t = waktu(durasi)
    return sampul(np.sin(2 * np.pi * f * t) * np.exp(-7 * t)
                  + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-25 * t))


def lonceng(f, durasi=1.4):
    t = waktu(durasi)
    return sampul(sum(v * np.sin(2 * np.pi * f * k * t) * np.exp(-d * t)
                      for k, v, d in ((1, 1.0, 2.5), (2, 0.35, 4), (3.01, 0.15, 6))))


def petik(f, durasi=0.6):
    """Senar dipetik (Karplus-Strong), mirip ukulele."""
    p, n = int(round(SR / f)), int(durasi * SR)
    senar = acak.uniform(-1, 1, p)
    senar = (senar + np.roll(senar, 1)) / 2
    hasil = np.empty(n + p)
    for i in range(0, n, p):
        hasil[i:i + p] = senar
        senar = 0.498 * (senar + np.roll(senar, -1))
    return sampul(hasil[:n], 0.002, 0.08)


def kotak(f, durasi=0.2):
    """Gelombang kotak yang dilembutkan, suara ala game."""
    t = waktu(durasi)
    g = np.sign(np.sin(2 * np.pi * f * t))
    g = np.convolve(g, np.ones(8) / 8, "same")
    return sampul(g * (0.5 + 0.5 * np.exp(-8 * t)))


def bas(f, durasi):
    t = waktu(durasi)
    return sampul((2 / np.pi) * np.arcsin(np.sin(2 * np.pi * f * t)) * np.exp(-1.5 * t), 0.01, 0.05)


def bantal(akor, durasi):
    t = waktu(durasi)
    return sampul(sum(np.sin(2 * np.pi * hz(n) * t) for n in akor) / 3, 0.4, 0.5)


def kendang():
    t = waktu(0.18)
    return sampul(np.sin(2 * np.pi * (48 * t + 3 * (1 - np.exp(-25 * t)))) * np.exp(-16 * t))


def desis(durasi=0.06, redam=60):
    t = waktu(durasi)
    derau = np.diff(acak.uniform(-1, 1, len(t) + 1))
    return sampul(derau * np.exp(-redam * t), 0.002, 0.01)


AKOR = [  # akor, nada bas
    (("C4", "E4", "G4"), "C3"),
    (("B3", "D4", "G4"), "G2"),
    (("A3", "C4", "E4"), "A2"),
    (("A3", "C4", "F4"), "F2"),
]
MELODI = [  # 8 birama, 8 ketukan setengah per birama
    "E5 G5 -  A5 G5 -  E5 D5", "D5 -  D5 E5 G5 -  D5 - ",
    "C5 E5 -  A5 G5 -  E5 - ", "F5 -  A5 -  G5 E5 D5 - ",
    "E5 -  G5 C6 -  A5 G5 - ", "B4 D5 -  G5 -  D5 E5 - ",
    "A5 -  G5 E5 C5 -  D5 E5", "F5 E5 D5 C5 D5 -  G4 - ",
]


def susun(nama, bpm):
    lagu = np.zeros(int((PANJANG + 3) * SR))

    def taruh(t, bunyi, volume):
        i = int(t * SR)
        if i < len(lagu):
            n = min(len(bunyi), len(lagu) - i)
            lagu[i:i + n] += bunyi[:n] * volume

    setengah = 30 / bpm
    birama = 0
    while birama * 8 * setengah < PANJANG:
        t0 = birama * 8 * setengah
        akor, akar = AKOR[birama % 4]
        melodi = MELODI[birama % 8].split()

        if nama == "ceria":
            for k in (0, 2, 3, 5, 6, 7):
                urut = akor if k in (0, 2, 6) else akor[::-1]
                for j, n in enumerate(urut):
                    taruh(t0 + k * setengah + j * 0.014, petik(hz(n)), 0.22)
            for k in (0, 4):
                taruh(t0 + k * setengah, bas(hz(akar), 3 * setengah), 0.45)
                taruh(t0 + k * setengah, kendang(), 0.5)
            for k in range(8):
                taruh(t0 + k * setengah, desis(), 0.16 if k % 2 else 0.08)
            for k, n in enumerate(melodi):
                if n != "-":
                    taruh(t0 + k * setengah, marimba(hz(n)), 0.45)

        elif nama == "game":
            for k in range(16):
                n = akor[(0, 1, 2, 1)[k % 4]]
                taruh(t0 + k * setengah / 2, kotak(hz(n) * 2, setengah / 2), 0.07)
            for k in range(8):
                taruh(t0 + k * setengah, bas(hz(akar) * (2 if k % 2 else 1), setengah), 0.45)
                taruh(t0 + k * setengah, desis(0.04, 90), 0.14)
            for k in (0, 4):
                taruh(t0 + k * setengah, kendang(), 0.65)
                taruh(t0 + (k + 2) * setengah, desis(0.14, 28), 0.3)
            for k, n in enumerate(melodi):
                if n != "-":
                    taruh(t0 + k * setengah, kotak(hz(n), setengah * 1.3), 0.2)

        else:  # santai
            taruh(t0, bantal(akor, 8 * setengah), 0.3)
            taruh(t0, bas(hz(akar), 8 * setengah), 0.35)
            for k, n in enumerate(melodi):
                if n != "-" and k % 2 == 0:
                    taruh(t0 + k * setengah, lonceng(hz(n)), 0.3)
            for k in (2, 6):
                taruh(t0 + k * setengah, desis(0.1, 35), 0.1)
        birama += 1

    lagu = lagu[:PANJANG * SR]
    lagu[-SR:] *= np.linspace(1, 0, SR)
    return 0.9 * lagu / np.abs(lagu).max()


def tulis(jalur, data):
    with wave.open(str(jalur), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(data, -1, 1) * 32767).astype("<i2").tobytes())


def baca(jalur):
    with wave.open(str(jalur), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32767


def campur(berkas_suara, mulai_file, durasi, berkas_musik, keluaran):
    """Gabungkan dialog + musik. Musik otomatis mengecil saat ada yang bicara.

    mulai_file: detik ke berapa file suara diletakkan.
    """
    suara = aud.Sound(str(berkas_suara))
    rate = suara.specs[0]
    data = suara.data()[:, 0]
    data = np.interp(np.arange(int(len(data) * SR / rate)) / SR,
                     np.arange(len(data)) / rate, data)
    data *= 0.85 / np.abs(data).max()

    n = int(durasi * SR)
    bicara = np.zeros(n)
    i = int(mulai_file * SR)
    if i < 0:  # buang jeda hening di awal file
        data, i = data[-i:], 0
    m = min(len(data), n - i)
    bicara[i:i + m] = data[:m]

    aktif = (np.abs(bicara) > 0.02).astype(float)
    lebar = int(0.4 * SR)
    jumlah = np.cumsum(np.concatenate([np.zeros(lebar // 2 + 1), aktif, np.zeros(lebar // 2)]))
    rata = (jumlah[lebar:] - jumlah[:-lebar]) / lebar
    redam = np.clip(rata[:n] * 4, 0, 1)

    musik = np.resize(baca(berkas_musik), n) * (0.30 - 0.19 * redam)
    ekor = int(0.6 * SR)
    musik[-ekor:] *= np.linspace(1, 0, ekor)
    tulis(keluaran, bicara + musik)


def main():
    FOLDER.mkdir(exist_ok=True)
    for nama, bpm in (("ceria", 112), ("game", 128), ("santai", 88)):
        tulis(FOLDER / f"{nama}.wav", susun(nama, bpm))
        campur(PROYEK / "suara" / "01_momo.mp3", 0.3, 12,
               FOLDER / f"{nama}.wav", FOLDER / f"contoh_{nama}.wav")
        print("SELESAI", nama)


if __name__ == "__main__":
    main()
