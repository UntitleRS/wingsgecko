"""Iklan Wings: "Teman Kecil dari Wings" (pembuka + 6 adegan).

Urutan pakai (blender.exe -b --factory-startup -P animasi.py -- ...):
  --siapkan       hitung waktu tiap kalimat, campur suara + musik + efek
  --cek [N ...]   gambar contoh tiga momen per adegan (atau adegan tertentu)
  --adegan N      render frame adegan ke-N (0..6), frame yang sudah ada dilewati
  --rakit         gabungkan semua frame + suara menjadi video/wings_gecko.mp4
"""
import json
import math
import random
import sys
from pathlib import Path

import aud
import bpy
import numpy as np

PROYEK = Path(__file__).resolve().parent
sys.path.insert(0, str(PROYEK))
import buat_musik  # noqa: E402
from alat import FPS, LEBAR, TINGGI, kedip, mulus  # noqa: E402
from buat_dito import atur_ekspresi, buat_dito  # noqa: E402
from buat_momo import WARNA_MOMO, arahkan, atur_kelopak, bagian, buat_momo  # noqa: E402
from buat_suara import ADEGAN, berkas  # noqa: E402
from cerita import (GELAP, cat, dasar, kotak, latar_sinar, pancar, proyeksi,  # noqa: E402
                    taut, terrarium)

VIDEO = PROYEK / "video"
FRAME = VIDEO / "frame"
WAKTU = VIDEO / "waktu.json"
CAMPURAN = PROYEK / "musik" / "campuran_video.wav"
HASIL = VIDEO / "wings_gecko.mp4"
SR = buat_musik.SR

WARNA_GESER = ["#2A9D8F", "#FF7A45", "#FFC93C", "#7B3FE4", "#E0457B", "#46A6FF"]
# jeda sebelum tiap kalimat dan sisa waktu setelah kalimat terakhir (detik)
JEDA = [[0.75, 0.1], [0.95], [0.3, 0.1, 0.1], [0.8, 0.15], [0.25, 0.08, 0.08], [0.5], [0.2, 0.1]]
EKOR = [0.3, 0.45, 0.4, 0.6, 0.8, 1.0, 1.8]
KARAKTER = ("Momo", "Dito", "Kakak", "G1", "G2", "G3")

WARNA_GECKO = {
    "G1": {**WARNA_MOMO, "kulit": "#FF8A3D", "totol": "#8A3B12"},
    "G2": {**WARNA_MOMO, "kulit": "#EDE6DC", "totol": "#6F625C", "perut": "#FFFFFF"},
    "G3": {**WARNA_MOMO, "kulit": "#B07D46", "totol": "#35200F", "ekor": "#E9D5B5"},
}
WARNA_KAKAK = {
    "kulit": "#EFB98E", "rambut": "#231A16", "hoodie": "#FF7A45", "garis": "#D95B2B",
    "celana": "#3D3A4A", "sepatu": "#F6F4EF", "sol": "#2A9D8F", "mata": "#1D1412",
    "putih": "#FFFFFF", "pipi": "#E98B7C",
}


# ------------------------------------------------------------------ persiapan
def bunyi_adegan(n, w):
    """(detik, nama efek) untuk adegan ke-n; waktunya sama dengan yang dipakai gerak."""
    daftar = {
        0: lambda: [(0.25, "tok"), (0.55, "tok"), (w[1][0] - 0.2, "boing"), (w[1][0] + 0.45, "ting")],
        1: lambda: [(0.85, "tok"), (1.02, "tok"), (w[0][1] + 0.05, "pop")],
        2: lambda: [(0.1, "kling"), (w[0][0], "pop"), (w[2][0] + 0.4, "ting")],
        3: lambda: [(0.15, "pop"), (0.55, "pop"), (0.95, "pop"), (w[1][0] - 0.15, "tada"),
                    (w[1][0] + 0.2, "boing")],
        4: lambda: [(w[0][0], "pop"), (w[1][0], "pop"), (w[2][0], "pop"), (w[2][0] + 0.3, "jrik"),
                    (w[2][1] + 0.2, "wus")],
        5: lambda: [(0.35, "pop"), (w[0][1] + 0.45, "ting")],
        6: lambda: [(w[0][0], "boing"), (w[1][0], "tada")],
    }[n]()
    return daftar + ([(0.0, "wus")] if n else [])


def efek(nama):
    """Efek suara orisinal, disintesis."""
    acak = np.random.default_rng(3)

    def waktu(d):
        return np.arange(int(d * SR)) / SR

    def lonceng(nada, d=0.8):
        return buat_musik.lonceng(buat_musik.hz(nada), d)

    def gabung(*isi):
        hasil = np.zeros(max(int(t * SR) + len(b) for t, b in isi))
        for t, b in isi:
            hasil[int(t * SR):int(t * SR) + len(b)] += b
        return hasil

    if nama == "tok":
        t = waktu(0.14)
        return 0.75 * (np.sin(2 * np.pi * 190 * t) * np.exp(-38 * t)
                       + 0.6 * acak.uniform(-1, 1, len(t)) * np.exp(-170 * t))
    if nama == "pop":
        t = waktu(0.11)
        return 0.38 * np.sin(2 * np.pi * np.cumsum(350 + 5200 * t) / SR) * np.sin(np.pi * t / 0.11)
    if nama == "ting":
        return 0.22 * lonceng("E6")
    if nama == "kling":
        return 0.22 * gabung((0, lonceng("E6")), (0.18, lonceng("C6")))
    if nama == "tada":
        return 0.17 * gabung(*[(i * 0.08, lonceng(n)) for i, n in
                               enumerate(("C6", "E6", "G6", "C7"))])
    if nama == "wus":
        t = waktu(0.32)
        derau = np.convolve(acak.uniform(-1, 1, len(t)), np.ones(7) / 7, "same")
        return 0.4 * derau * np.sin(np.pi * t / 0.32) ** 2
    if nama == "boing":
        t = waktu(0.35)
        f = 230 + 260 * np.sin(np.pi * t / 0.35) + 45 * np.sin(2 * np.pi * 18 * t)
        return 0.28 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-4 * t)
    t = waktu(0.45)  # jrik
    return 0.1 * (np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 38 * t) > 0)
                  * ((t < 0.16) | (t > 0.27)))


def rapatkan(data, rate, batas=0.2, sisa=0.12):
    """Pendekkan hening panjang di tengah kalimat (suara AI suka berhenti lama di koma)."""
    aktif = np.flatnonzero(np.abs(data) > 0.01)
    potong = np.flatnonzero(np.diff(aktif) > batas * rate)
    hasil, awal, setengah = [], 0, int(sisa * rate / 2)
    for i in potong:
        hasil.append(data[awal:aktif[i] + setengah])
        awal = aktif[i + 1] - setengah
    return np.concatenate(hasil + [data[awal:]])


def siapkan():
    """Susun garis waktu dari durasi suara, lalu campur dengan musik dan efek."""
    daftar, potongan, bunyi, mulai = [], [], [], 0
    for a, baris in enumerate(ADEGAN):
        t, waktu = 0.0, []
        for n in range(len(baris)):
            suara = aud.Sound(str(berkas(a, n)))
            rate = suara.specs[0]
            data = suara.data().mean(axis=1)
            data = data / np.abs(data).max()
            aktif = np.flatnonzero(np.abs(data) > 0.02)
            data = data[max(0, aktif[0] - int(0.03 * rate)):aktif[-1] + int(0.08 * rate)]
            data = rapatkan(data, rate, 0.35, 0.22)
            data = np.interp(np.arange(int(len(data) * SR / rate)) / SR,
                             np.arange(len(data)) / rate, data)
            # samakan kerasnya tiap kalimat, puncak dibatasi halus
            data *= 0.14 / np.sqrt(np.mean(data[np.abs(data) > 0.02] ** 2))
            lebih = np.maximum(np.abs(data) - 0.7, 0)
            data = np.where(lebih > 0, np.sign(data) * (0.7 + 0.25 * np.tanh(lebih / 0.25)), data)
            t += JEDA[a][n]
            panjang = len(data) / SR
            waktu.append([round(t, 3), round(t + panjang, 3)])
            potongan.append((mulai / FPS + t, data))
            t += panjang
        jumlah = int(round((t + EKOR[a]) * FPS))
        bunyi += [(mulai / FPS + d, nama) for d, nama in bunyi_adegan(a, waktu)]
        daftar.append({"mulai": mulai, "jumlah": jumlah, "baris": waktu})
        mulai += jumlah

    total = mulai / FPS
    panjang_total = int(total * SR) + 1

    def taruh(jalur, detik, data):
        i = int(detik * SR)
        n = min(len(data), len(jalur) - i)
        if n > 0:
            jalur[i:i + n] += data[:n]

    bicara, sela = np.zeros(panjang_total), np.zeros(panjang_total)
    for awal, data in potongan:
        taruh(bicara, awal, data)
    for awal, nama in bunyi:
        taruh(sela, awal, efek(nama))

    # kekuatan suara per frame untuk gerak mulut
    tepi = [int(i * SR / FPS) for i in range(mulai + 1)]
    kuat = np.array([np.sqrt(np.mean(bicara[tepi[i]:tepi[i + 1]] ** 2)) for i in range(mulai)])
    kuat = np.clip(kuat / np.percentile(kuat[kuat > 0.01], 90), 0, 1)
    for d in daftar:
        d["kuat"] = [round(float(v), 3) for v in kuat[d["mulai"]:d["mulai"] + d["jumlah"]]]

    # musik sepanjang video, mengecil saat ada yang bicara
    buat_musik.PANJANG = int(math.ceil(total))
    musik = buat_musik.susun("santai", 88)[:panjang_total]
    lebar = int(0.5 * SR)
    jumlah_aktif = np.cumsum(np.concatenate(
        [np.zeros(lebar // 2 + 1), (np.abs(bicara) > 0.02).astype(float), np.zeros(lebar // 2)]))
    redam = np.clip((jumlah_aktif[lebar:] - jumlah_aktif[:-lebar]) / lebar * 4, 0, 1)
    campuran = bicara[:len(musik)] + sela[:len(musik)] + musik * (0.30 - 0.19 * redam[:len(musik)])
    campuran *= min(1.0, 0.97 / np.abs(campuran).max())
    CAMPURAN.parent.mkdir(exist_ok=True)
    buat_musik.tulis(CAMPURAN, campuran)

    VIDEO.mkdir(exist_ok=True)
    WAKTU.write_text(json.dumps({"total": mulai, "adegan": daftar}))
    print(f"SELESAI siapkan: {mulai} frame, {total:.1f} dtk")


# ------------------------------------------------------------------- bantuan
def pop(t, mulai, lama=0.3):
    """0 sebelum muncul, membesar sedikit kebablasan, lalu 1."""
    x = (t - mulai) / lama
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2


def naik(t, awal, lama):
    return mulus((t - awal) / lama)


def lompat(t, awal, lama, tinggi):
    x = (t - awal) / lama
    return tinggi * math.sin(math.pi * x) if 0 < x < 1 else 0.0


def antara(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def kamera_ke(kamera, posisi, target):
    kamera.location = posisi
    arahkan(kamera, target)


def ukur(obj, s):
    s = max(s, 1e-4)
    obj.scale = (s, s, s)
    for benda in [obj, *obj.children_recursive]:
        if benda.type != "EMPTY" and not benda.name.startswith(KARAKTER):
            benda.hide_render = s <= 1e-3


def kosong(nama, pusat, induk=None):
    obj = taut(nama, None)
    obj["pivot"] = pusat
    if induk:
        obj.parent = induk
    obj.location = pusat
    return obj


def balok(grup, pusat, ukuran, warna, putar=(0, 0, 0), mat=None):
    obj = bagian("balok", pusat, [(pusat, ukuran, mat or cat(warna))], grup)
    obj.rotation_euler = putar
    return obj


def teks3d(isi, pusat, ukuran, warna, induk=None):
    """Huruf timbul yang berdiri menghadap depan."""
    c = bpy.data.curves.new("teks3d", "FONT")
    c.body, c.size, c.extrude = isi, ukuran, ukuran * 0.08
    c.align_x, c.align_y = "CENTER", "CENTER"
    huruf = Path("C:/Windows/Fonts/ariblk.ttf")
    if huruf.exists():
        c.font = bpy.data.fonts.load(str(huruf), check_existing=True)
    c.materials.append(pancar(warna))
    obj = taut("teks3d", c)
    obj.rotation_euler.x = math.pi / 2
    obj.location = pusat
    if induk:
        obj.parent = induk
        obj.location = [a - b for a, b in zip(pusat, induk["pivot"])]
    return obj


class Kelompok:
    """Sekumpulan elemen 2D yang bisa dimunculkan bersama (skala dari pusatnya)."""

    def __init__(self, layar, cx, cy, isi):
        sebelum = set(bpy.data.objects)
        isi()
        baru = [o for o in bpy.data.objects if o not in sebelum]
        self.pusat = ((cx - LEBAR / 2) * layar.k, (TINGGI / 2 - cy) * layar.k, -5.0)
        self.obj = taut("kelompok", None)
        self.obj.parent = layar.kamera
        self.obj.location = self.pusat
        for o in baru:
            o.parent = self.obj
            o.location = [a - b for a, b in zip(o.location, self.pusat)]

    def atur(self, s):
        ukur(self.obj, s)


def lencana(layar, isi, cx, cy, ukuran, warna):
    return Kelompok(layar, cx, cy, lambda: layar.lencana(isi, cx, cy, ukuran, warna))


def tulisan(layar, isi, cx, cy, ukuran, warna="#FFFFFF"):
    return Kelompok(layar, cx, cy,
                    lambda: layar.tulis(isi, cx, cy, ukuran, warna, GELAP, ukuran * 0.085))


def cincin(layar, cx, cy):
    """Lingkaran tipis untuk efek ketukan; skalanya = jari-jari dalam piksel."""
    titik, muka, n = [], [], 40
    for r in (1.0, 0.87):
        titik += [(r * layar.k * math.cos(i * math.tau / n),
                   r * layar.k * math.sin(i * math.tau / n), 0) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        muka.append((i, j, n + j, n + i))
    mesh = bpy.data.meshes.new("cincin")
    mesh.from_pydata(titik, [], muka)
    mesh.materials.append(pancar("#FFFFFF"))
    return layar.pasang(taut("cincin", mesh), cx, cy, 4)


def buat_hati(x, y, z, s):
    """Hati dari kubus-kubus, titik skalanya di tengah."""
    pola = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]
    pusat = (x, y, z - 2.5 * s)
    grup = kosong("hati", pusat)
    bagian("isi_hati", pusat, [((x + (i - 3) * s, y, z - j * s), (s, s * 1.6, s), cat("#FF4F81"))
                               for j, baris in enumerate(pola)
                               for i, v in enumerate(baris) if v == "1"], grup)
    return grup


def konfeti(jumlah=70):
    acak = random.Random(9)
    daftar = []
    for _ in range(jumlah):
        x, y, z = acak.uniform(-2.5, 2.5), acak.uniform(-2.5, -0.5), acak.uniform(0.2, 8.5)
        warna = acak.choice(["#FF4F81", "#FFE135", "#3FD46B", "#46A6FF", "#B77BFF"])
        obj = bagian("konfeti", (x, y, z), [((x, y, z), (0.15, 0.04, 0.09), cat(warna))])
        obj.visible_shadow = False
        daftar.append((obj, x, y, z, acak.uniform(1.0, 2.0), acak.uniform(2, 7)))

    def gerak(t, ada):
        for obj, x, y, z, laju, putar in daftar:
            obj.hide_render = not ada
            obj.location = (x + 0.15 * math.sin(t * 2 + z), y, (z - laju * t) % 8.5 + 0.1)
            obj.rotation_euler = (t * putar, t * putar * 0.6, z)

    return gerak


# ------------------------------------------------------------------- karakter
def gecko(nama, posisi, skala, putar):
    akar = buat_momo(nama, WARNA_GECKO.get(nama, WARNA_MOMO))
    akar.location, akar.scale = posisi, (skala, skala, skala)
    akar.rotation_euler.z = putar
    bpy.data.objects[f"{nama}_kepala"].rotation_euler.z = -putar * 0.85
    return akar


def orang(nama, posisi, skala, putar):
    if nama == "Kakak":
        akar = buat_dito("Kakak", WARNA_KAKAK)
        badan, kepala = bpy.data.objects["Kakak_badan"], bpy.data.objects["Kakak_kepala"]
        teal = cat("#2A9D8F")
        bagian("Kakak_celemek", (0, -0.47, 2.2), [
            ((0, -0.47, 2.1), (1.3, 0.08, 1.15), teal),
            ((0, -0.47, 2.85), (0.6, 0.06, 0.45), teal)], badan)
        teks3d("WINGS", (0, -0.56, 2.3), 0.27, "#FFFFFF", badan)
        bagian("Kakak_topi", (0, 0, 4.9), [
            ((0, 0.02, 4.98), (1.9, 1.64, 0.5), teal),
            ((0, -0.92, 4.8), (1.2, 0.55, 0.12), teal)], kepala)
        bagian("Kakak_kuncir", (0, 0.9, 4.4), [
            ((0, 1.0, 3.85), (0.62, 0.42, 1.35), cat(WARNA_KAKAK["rambut"]))], kepala)
    else:
        akar = buat_dito()
    akar.location, akar.scale = posisi, (skala, skala, skala)
    akar.rotation_euler.z = putar
    return akar


def mulut_gecko(nama, buka):
    o = bpy.data.objects
    bicara = buka > 0.12
    o[f"{nama}_senyum"].hide_render = bicara
    o[f"{nama}_mulut"].hide_render = not bicara
    o[f"{nama}_mulut"].scale.z = 0.3 + 0.7 * buka


def hidup_gecko(nama, t, kuat=0.0, merem=0.0, fase=0.0, miring=0.0):
    """Gerak dasar gecko: ekor goyang, kepala bergerak, kedip, mulut."""
    o = bpy.data.objects
    kepala = o[f"{nama}_kepala"]
    kepala.rotation_euler.x = -0.07 * kuat + 0.025 * math.sin(t * 2.9 + fase)
    kepala.rotation_euler.y = 0.05 * math.sin(t * 1.9 + fase) + miring
    tutup = max(merem, kedip((t + fase) % 2.8, 2.2))
    for sisi in ("kiri", "kanan"):
        atur_kelopak(o[f"{nama}_kelopak_{sisi}"], tutup)
    for i, awal in enumerate((-0.22, -0.26, -0.3, -0.34)):
        o[f"{nama}_ekor{i + 1}"].rotation_euler.z = awal + 0.18 * math.sin(t * 5.5 - i * 0.8 + fase)
    mulut_gecko(nama, kuat)


def hidup_orang(nama, t, kuat=0.0, ekspresi="senyum", fase=0.0):
    """Gerak dasar orang. Lengan dan kaki dikembalikan ke posisi santai."""
    o = bpy.data.objects
    atur_ekspresi(ekspresi, nama)
    mulut = o[f"{nama}_mulut"]
    if kuat > 0.12:
        for jenis in ("senyum", "sedih"):
            o[f"{nama}_{jenis}"].hide_render = True
        mulut.hide_render = mulut.hide_viewport = False
        mulut.scale.z = 0.3 + 0.7 * kuat
    else:
        mulut.scale.z = 1
    kepala = o[f"{nama}_kepala"]
    kepala.rotation_euler = (0.06 * kuat, 0.05 * math.sin(t * 2.1 + fase), 0)
    tutup = kedip((t + 1.1 + fase) % 3.1, 2.4)
    for sisi in ("kiri", "kanan"):
        atur_kelopak(o[f"{nama}_kelopak_{sisi}"], tutup)
        o[f"{nama}_kaki_{sisi}"].rotation_euler = (0, 0, 0)
    napas = 0.04 * math.sin(t * 2.6 + fase)
    o[f"{nama}_lengan_kiri"].rotation_euler = (0, -0.06 - napas, 0)
    o[f"{nama}_lengan_kanan"].rotation_euler = (0, 0.06 + napas, 0)


def lengan(nama, sisi, x=0.0, y=0.0):
    bpy.data.objects[f"{nama}_lengan_{sisi}"].rotation_euler = (x, y, 0)


def berjalan(nama, t):
    ayun = 0.55 * math.sin(t * 12)
    for sisi, arah in (("kiri", 1), ("kanan", -1)):
        bpy.data.objects[f"{nama}_kaki_{sisi}"].rotation_euler.x = ayun * arah
        bpy.data.objects[f"{nama}_lengan_{sisi}"].rotation_euler.x = -0.8 * ayun * arah


def langkah_gecko(nama, t, jalan):
    ayun = 0.35 * math.sin(t * 13) if jalan else 0.0
    for kaki, arah in (("depan_kiri", 1), ("belakang_kanan", 1),
                       ("depan_kanan", -1), ("belakang_kiri", -1)):
        bpy.data.objects[f"{nama}_kaki_{kaki}"].rotation_euler.x = ayun * arah


# ----------------------------------------------------------------------- latar
def toko_luar(papan=True):
    """Bagian depan toko Wings: papan nama, kanopi, pintu, dan etalase."""
    kotak((0, -4, -0.4), (40, 30, 0.8), "#CFC8BC")
    for x in range(-6, 7, 2):
        kotak((x, -5, 0.0), (0.04, 12, 0.02), "#AFA89C")
    krem, teal = "#FFE3B0", "#2A9D8F"
    for pusat, ukuran in (((-2.45, 0.25, 2.15), (0.6, 0.5, 4.3)),
                          ((-0.35, 0.25, 2.15), (0.4, 0.5, 4.3)),
                          ((2.55, 0.25, 2.15), (0.8, 0.5, 4.3)),
                          ((1.0, 0.25, 0.5), (2.3, 0.5, 1.0)),
                          ((0, 0.27, 3.9), (6.0, 0.5, 0.8)),
                          ((0, 0.3, 5.7), (6.0, 0.5, 2.8))):
        kotak(pusat, ukuran, krem)
    # etalase
    kotak((1.0, 2.1, 2.25), (2.5, 0.1, 2.7), "#2F5D62")
    for x in (-0.22, 2.22):
        kotak((x, 1.3, 2.25), (0.1, 1.6, 2.6), "#3C6E71")
    kotak((1.0, 1.0, 0.92), (2.3, 2.0, 0.16), "#E9B96E")
    for pusat, ukuran in (((1.0, -0.04, 3.5), (2.5, 0.12, 0.16)),
                          ((1.0, -0.04, 1.0), (2.5, 0.12, 0.16)),
                          ((-0.17, -0.04, 2.25), (0.16, 0.12, 2.66)),
                          ((2.17, -0.04, 2.25), (0.16, 0.12, 2.66))):
        kotak(pusat, ukuran, teal)
    for x, tebal in ((0.3, 0.09), (0.52, 0.04)):
        kilau = kotak((x, -0.02, 3.0), (tebal, 0.02, 0.8), "#FFFFFF", (0, 0.6, 0),
                      pancar("#FFFFFF", 0.6))
        kilau.visible_shadow = False
    # pintu
    kotak((-1.35, 0.2, 1.75), (1.6, 0.2, 3.5), teal)
    kotak((-1.35, 0.08, 2.35), (1.1, 0.08, 1.5), "#BDF3FF")
    kotak((-0.75, 0.03, 1.45), (0.14, 0.14, 0.14), "#FFD93D")
    kotak((-1.35, 0.02, 2.4), (0.85, 0.06, 0.4), "#FFFFFF")
    teks3d("BUKA", (-1.35, -0.04, 2.4), 0.26, "#E0457B")
    # kanopi belang
    for i in range(12):
        kotak((-2.48 + i * 0.45, -0.3, 3.95), (0.45, 0.85, 0.12),
              "#FF6B6B" if i % 2 else "#FFFFFF", (0.45, 0, 0))
    # papan nama
    if papan:
        kotak((0, -0.02, 5.2), (3.95, 0.16, 1.65), "#FFD93D")
        kotak((0, -0.08, 5.2), (3.75, 0.14, 1.45), "#2B1D4A")
        teks3d("WINGS", (0, -0.2, 5.45), 0.82, "#FFE135")
        teks3d("GECKO SHOP", (0, -0.2, 4.8), 0.36, "#FFFFFF")
    for x in (-2.35, 2.5):
        kotak((x, -0.55, 0.3), (0.55, 0.55, 0.6), "#B5651D")
        for dx, dz, s in ((-0.14, 0.75, 0.34), (0.16, 0.85, 0.3), (0.0, 1.05, 0.36)):
            kotak((x + dx, -0.55, dz), (s, s, s), "#3FA34D")


def toko_dalam():
    """Dalam toko: rak berisi terrarium dengan empat gecko (Momo paling kanan)."""
    kotak((0, -4, -0.4), (40, 30, 0.8), "#D9A066")
    for x in range(-8, 9):
        kotak((x * 0.9, -5, 0.0), (0.03, 12, 0.02), "#BD8450")
    kotak((0, 3.3, 6), (26, 0.4, 12), "#BFE8D9")
    kotak((0, 3.07, 0.5), (26, 0.08, 1.0), "#2A9D8F")
    kotak((0, 3.0, 6.3), (4.1, 0.2, 1.0), "#2B1D4A")
    teks3d("WINGS GECKO", (0, 2.85, 6.3), 0.46, "#FFE135")
    for z in (1.35, 3.35):
        kotak((0, 2.2, z), (13, 1.7, 0.16), "#8B5A33")
    warna = ["#FF7A45", "#7B3FE4", "#46A6FF", "#FFD93D", "#E0457B", "#3FA34D"]
    for i in range(12):
        x = -5.5 + i
        if i % 2:
            kotak((x, 2.1, 1.75), (0.55, 0.55, 0.62), warna[i % 6])
        else:
            kotak((x, 2.1, 1.6), (0.36, 0.36, 0.32), "#B5651D")
            kotak((x, 2.1, 1.95), (0.46, 0.4, 0.46), "#3FA34D")
    for x, nama in ((-3.6, "G1"), (-1.2, "G2"), (1.2, "G3"), (3.6, "Momo")):
        kotak((x, 2.1, 3.52), (2.15, 1.45, 0.18), "#5B4478")
        kotak((x, 2.1, 3.63), (1.96, 1.3, 0.08), "#E9B96E")
        for dx in (-1.02, 1.02):
            for y in (1.44, 2.76):
                kotak((x + dx, y, 4.4), (0.08, 0.08, 1.65), "#5B4478")
        for y in (1.44, 2.76):
            kotak((x, y, 5.25), (2.15, 0.1, 0.14), "#5B4478")
        kotak((x + 0.75, 2.55, 3.95), (0.26, 0.2, 0.55), "#3FA34D")
        gecko(nama, (x - 0.12, 1.98, 3.66), 0.3, -0.55)


def ruang_rumah():
    """Kamar di rumah Dito dengan terrarium baru."""
    kotak((0, -4, -0.4), (40, 30, 0.8), "#B98455")
    kotak((0, 3.4, 6), (26, 0.4, 12), "#FFD9C0")
    kotak((1.3, 3.12, 5.6), (2.0, 0.1, 1.8), "#FFFFFF")
    kotak((1.3, 3.05, 5.6), (1.7, 0.06, 1.5), "#8FD3FF")
    kotak((1.75, 3.0, 6.0), (0.4, 0.05, 0.4), "#FFE135")
    kotak((1.3, 3.0, 5.6), (0.08, 0.05, 1.5), "#FFFFFF")
    kotak((1.3, 3.0, 5.6), (1.7, 0.05, 0.08), "#FFFFFF")
    kotak((-1.5, 3.12, 5.3), (1.3, 0.1, 1.3), "#2A9D8F")
    buat_hati(-1.5, 3.0, 5.65, 0.14)
    kotak((0, 0, 0.3), (3.7, 3.0, 0.6), "#8B5A33")
    terrarium(3.2, z=0.6)
    coklat = "#9C7358"
    for x in (-0.78, 0.78):
        kotak((x, 0.85, 1.78), (0.32, 0.8, 1.15), coklat)
    kotak((0, 0.85, 2.5), (1.95, 0.85, 0.32), coklat)
    kotak((1.15, -0.65, 1.3), (0.6, 0.5, 0.22), "#8C93A8")
    kotak((1.15, -0.65, 1.43), (0.45, 0.36, 0.05), "#46C6E8")
    for dx, dz in ((-0.15, 1.5), (0.12, 1.65), (0.0, 1.9)):
        kotak((-1.2 + dx, 0.2, dz), (0.3, 0.3, 0.36), "#3FA34D")


# ---------------------------------------------------------------------- adegan
# Tiap fungsi menyusun panggung lalu mengembalikan (adegan, layar, gerak(t, suara));
# suara(nama) = kekuatan suara 0..1 kalau tokoh itu sedang bicara.
def adegan0(w):
    """Pembuka: Momo dekat sekali, mengetuk layar."""
    adegan, kamera, layar = dasar()
    latar_sinar(kamera, "#FF8F2E", "#FFD36E")
    kotak((0, -4, -0.4), (40, 30, 0.8), "#F2A65A")
    momo = gecko("Momo", (0, 0, 0), 1.0, -0.25)
    diam, ketuk = (0.55, -2.3, 0.7), (0.22, -3.6, 1.22)
    cakar = kosong("cakar", diam)
    balok(cakar, diam, (0.62, 0.34, 0.5), "#FFC928")
    for dx in (-0.2, 0.0, 0.2):
        balok(cakar, (diam[0] + dx, diam[1] - 0.12, diam[2] + 0.32), (0.17, 0.24, 0.22), "#FFF1CC")
    p0, t0 = (-0.2, -9.0, 2.6), (-0.2, -1.4, 1.95)
    p1, t1 = (-0.1, -11.8, 3.2), (-0.1, -1.0, 2.05)
    p2, t2 = (-0.2, -9.4, 2.7), (-0.2, -1.4, 2.0)
    kamera_ke(kamera, p0, t0)
    cx, cy = proyeksi(adegan, kamera, ketuk)
    ketukan = (0.25, 0.55)
    riak = [cincin(layar, cx, cy) for _ in ketukan]
    halo = tulisan(layar, "EH, KAK!", 360, 225, 124)
    bawa = tulisan(layar, "BAWA AKU", 360, 170, 100)
    pulang = tulisan(layar, "PULANG!", 360, 290, 122, "#FFE135")
    hati = [buat_hati(-1.2, -1.2, 3.35, 0.085), buat_hati(1.05, -1.0, 3.1, 0.065)]

    def gerak(t, suara):
        mundur = naik(t, w[1][0] - 0.2, 0.45)
        dekat = naik(t, w[1][1] - 0.35, 0.6)
        posisi = antara(antara(p0, p1, mundur), p2, dekat)
        target = antara(antara(t0, t1, mundur), t2, dekat)
        getar = sum(0.1 * math.sin((t - k) * 70) * math.exp(-(t - k) * 11)
                    for k in ketukan if t > k)
        kamera_ke(kamera, (posisi[0] + getar, posisi[1], posisi[2] + getar * 0.6), target)
        kena = max(0.0, *[1 - abs(t - k) / 0.14 for k in ketukan])
        cakar.location = antara(diam, ketuk, mulus(kena))
        ukur(cakar, 1.0 if t < w[0][0] + 0.1 else 0.0)
        for r, k in zip(riak, ketukan):
            x = t - k
            r.hide_render = not 0 <= x < 0.4
            r.scale = (40 + 380 * max(x, 0),) * 3
        halo.atur(pop(t, -0.15) if t < w[1][0] - 0.1 else 0.0)
        bawa.atur(pop(t, w[1][0] - 0.05))
        pulang.atur(pop(t, w[1][0] + 0.4))
        for i, h in enumerate(hati):
            ukur(h, pop(t, w[1][0] + 0.45 + i * 0.2) * (1 + 0.1 * math.sin(t * 9 + i)))
        momo.location = (0, 0, lompat(t, w[1][0] - 0.2, 0.4, 0.45))
        hidup_gecko("Momo", t, suara("momo"), kedip(t, w[0][1] + 0.02, 0.08, 0.06, 0.08),
                    miring=0.17 * naik(t, w[1][0], 0.3))

    return adegan, layar, gerak


def adegan1(w):
    """Depan toko: Dito lewat, lalu mundur karena dipanggil."""
    adegan, kamera, layar = dasar()
    latar_sinar(kamera, "#6EC6FF", "#D6F0FF")
    toko_luar()
    momo = gecko("Momo", (1.05, 1.1, 1.0), 0.52, -0.3)
    dito = orang("Dito", (-3.4, -1.5, 0), 0.6, math.pi / 2)

    def gerak(t, suara):
        turun = naik(t, 0.15, 1.0)
        maju = naik(t, w[0][1], 0.6)
        posisi = antara(antara((0, -12.6, 5.6), (0, -14.6, 4.3), turun), (0.45, -11.7, 3.8), maju)
        target = antara(antara((0, 0, 4.7), (0, 0, 2.7), turun), (0.45, 0, 2.4), maju)
        kamera_ke(kamera, posisi, target)

        hadap = naik(t, 0.95, 0.3)
        x = -3.4 + 4.1 * min(t / 0.85, 1.0) - 1.55 * naik(t, 1.1, 0.55)
        dito.location = (x, -1.5, lompat(t, 0.88, 0.28, 0.25))
        dito.rotation_euler.z = math.pi / 2 * (1 - hadap) + 0.2 * hadap
        kaget = 0.88 < t < w[0][1]
        hidup_orang("Dito", t, suara("dito"), "kaget" if kaget else "senyum")
        if t < 0.85 or 1.1 < t < 1.65:
            berjalan("Dito", t)
        bpy.data.objects["Dito_kepala"].rotation_euler.z = (
            0.9 * naik(t, 0.9, 0.2) - 0.7 * naik(t, w[0][1] + 0.3, 0.3))
        if t > w[0][1]:
            lengan("Dito", "kiri", y=-1.75 * naik(t, w[0][1], 0.25))

        momo.location = (1.05, 1.1, 1.0 + lompat(t, 0.8, 0.2, 0.18) + lompat(t, 1.0, 0.2, 0.18))
        hidup_gecko("Momo", t)
        kaki = bpy.data.objects["Momo_kaki_depan_kanan"]
        kaki.rotation_euler.y = 1.75 + 0.4 * math.sin(t * 13)

    return adegan, layar, gerak


def adegan2(w):
    """Masuk toko: disambut Kakak Wings."""
    adegan, kamera, layar = dasar()
    toko_dalam()
    dito = orang("Dito", (-1.05, -0.9, 0), 0.62, 0.4)
    orang("Kakak", (1.05, -0.7, 0), 0.66, -0.35)
    datang = lencana(layar, "SELAMAT DATANG!", 360, 290, 52, "#FF7A45")
    tenang = lencana(layar, "TENANG, DIAJARIN!", 360, 290, 48, "#2FAF62")
    total = w[2][1] + EKOR[2]

    def gerak(t, suara):
        u = mulus(t / total)
        fokus = naik(t, w[1][0] - 0.1, 0.4) - naik(t, w[2][0] - 0.1, 0.4)
        posisi = antara((0, -15.0, 4.8), (0, -13.6, 4.4), u)
        kamera_ke(kamera, (posisi[0] - 0.45 * fokus, posisi[1] + 1.6 * fokus, posisi[2]),
                  (-0.45 * fokus, 0, 2.75))
        datang.atur(pop(t, w[0][0]) if t < w[1][0] - 0.1 else 0.0)
        tenang.atur(pop(t, w[2][0] + 0.35))

        dito.location = (-2.9 + 1.85 * min(t / 0.45, 1.0), -0.9,
                         lompat(t, w[2][1] + 0.05, 0.35, 0.35))
        ragu = w[1][0] - 0.1 < t < w[2][0] + 0.6
        hidup_orang("Dito", t, suara("dito"), "sedih" if ragu else "senyum")
        if t < 0.45:
            berjalan("Dito", t)
        if w[1][0] < t < w[1][1]:  # garuk kepala
            lengan("Dito", "kanan", y=2.75 + 0.12 * math.sin(t * 18))
        hidup_orang("Kakak", t, suara("kakak"), fase=1.3)
        if t < w[1][0] - 0.1:  # melambai
            lengan("Kakak", "kiri", y=-(2.35 + 0.3 * math.sin(t * 9)) * naik(t, w[0][0] - 0.2, 0.25))
        elif t > w[2][0]:
            lengan("Kakak", "kanan", x=-1.35 * naik(t, w[2][0], 0.25))
        for i, nama in enumerate(("G1", "G2", "G3", "Momo")):
            hidup_gecko(nama, t, fase=i * 0.7)

    return adegan, layar, gerak


def adegan3(w):
    """Pilih gecko: kamera menyusuri rak, berhenti di Momo."""
    adegan, kamera, layar = dasar()
    toko_dalam()
    orang("Dito", (2.72, -0.3, 1.3), 0.5, 0.3)
    pilih = lencana(layar, "PILIH TEMANMU!", 360, 215, 54, "#7B3FE4")
    dipilih = tulisan(layar, "DIPILIH!", 360, 225, 116, "#FFE135")
    hati = [buat_hati(2.82, 1.3, 5.3, 0.065), buat_hati(4.35, 1.3, 5.0, 0.05),
            buat_hati(3.6, 1.3, 5.75, 0.045)]

    def gerak(t, suara):
        x = -3.6 + 6.95 * mulus(t / 1.3)
        dekat = naik(t, w[1][0] - 0.15, 0.45)
        kamera_ke(kamera, (x, -7.6 + 0.9 * dekat, 4.65), (x, 1.95, 3.72 + 0.12 * dekat))
        pilih.atur(pop(t, 0.1) if t < w[1][0] - 0.2 else 0.0)
        dipilih.atur(pop(t, w[1][0] - 0.15))
        for i, h in enumerate(hati):
            ukur(h, pop(t, w[1][0] + i * 0.15) * (1 + 0.12 * math.sin(t * 9 + i * 2)))

        hidup_orang("Dito", t, suara("dito"))
        lengan("Dito", "kiri", y=-(2.3 + 0.08 * math.sin(t * 8)) * naik(t, w[0][0], 0.25))
        o = bpy.data.objects
        for i, nama in enumerate(("G1", "G2", "G3")):
            hidup_gecko(nama, t, fase=i * 0.9)
            o[nama].location.z = 3.66 + lompat(t, 0.15 + i * 0.4, 0.3, 0.25)
        merem = kedip(t, w[0][1] + 0.02, 0.08, 0.1, 0.08)
        senang = t > w[1][1] + 0.1
        hidup_gecko("Momo", t, suara("momo"), 1.0 if senang else merem)
        o["Momo"].location.z = 3.66 + lompat(t, w[1][0] + 0.2, 0.35, 0.35) + lompat(
            t, w[1][0] + 0.6, 0.3, 0.22)

    return adegan, layar, gerak


def adegan4(w):
    """Persiapan: perlengkapan muncul satu per satu, lalu masuk tas."""
    adegan, kamera, layar = dasar()
    toko_dalam()
    kotak((0, -1.0, 0.72), (6.0, 1.2, 1.44), "#8B5A33")
    kotak((0, -1.0, 1.49), (6.2, 1.4, 0.12), "#E9B96E")
    teks3d("WINGS", (0, -1.64, 0.78), 0.52, "#FFE135")
    orang("Kakak", (0, 0.1, 0), 0.68, 0.0)

    tas = kosong("tas", (-1.35, -1.1, 1.55))
    balok(tas, (-1.35, -1.1, 2.05), (0.95, 0.6, 1.0), "#FF7A45")
    for dx in (-0.22, 0.22):
        balok(tas, (-1.35 + dx, -1.1, 2.68), (0.09, 0.09, 0.3), "#7A3A1E")
    balok(tas, (-1.35, -1.1, 2.83), (0.53, 0.09, 0.09), "#7A3A1E")
    teks3d("WINGS", (-1.35, -1.47, 2.05), 0.22, "#FFFFFF", tas)

    kandang = kosong("kandang", (1.3, -1.1, 1.55))
    balok(kandang, (1.3, -1.1, 1.66), (1.05, 0.75, 0.22), "#5B4478")
    for dx in (-0.49, 0.49):
        balok(kandang, (1.3 + dx, -1.4, 2.15), (0.07, 0.07, 0.8), "#5B4478")
    balok(kandang, (1.3, -1.4, 2.58), (1.05, 0.09, 0.1), "#5B4478")
    balok(kandang, (1.3, -0.8, 2.12), (0.98, 0.05, 0.8), "#BDF3FF")
    balok(kandang, (1.12, -1.05, 1.95), (0.42, 0.35, 0.36), "#9C7358")

    air = kosong("air", (0.45, -1.3, 1.55))
    balok(air, (0.45, -1.3, 1.68), (0.56, 0.44, 0.24), "#8C93A8")
    balok(air, (0.45, -1.3, 1.82), (0.42, 0.3, 0.06), "#46C6E8")

    pakan = kosong("pakan", (-0.42, -1.3, 1.55))
    balok(pakan, (-0.42, -1.3, 1.82), (0.55, 0.26, 0.24), "#8A5A2B")
    balok(pakan, (-0.74, -1.3, 1.9), (0.22, 0.24, 0.22), "#6E4420")
    balok(pakan, (-0.8, -1.44, 1.93), (0.06, 0.04, 0.06), GELAP)
    for dx, sudut in ((0.14, 0.7), (0.32, -0.7)):
        balok(pakan, (-0.42 + dx, -1.44, 1.86), (0.07, 0.06, 0.46), "#5A371A", (0, sudut, 0))
    for dx in (-0.18, 0.02):
        balok(pakan, (-0.42 + dx, -1.4, 1.64), (0.06, 0.06, 0.18), "#5A371A")

    barang = (kandang, air, pakan)
    awal = [tuple(g.location) for g in barang]
    label = [lencana(layar, isi, 360, y, 42, warna) for isi, y, warna in
             (("KANDANG HANGAT", 215, "#E0457B"), ("AIR BERSIH", 315, "#2D8FD8"),
              ("JANGKRIK / ULAT", 415, "#7B3FE4"))]

    def gerak(t, suara):
        u = mulus(t / (w[2][1] + EKOR[4]))
        kamera_ke(kamera, antara((0, -13.2, 5.1), (0, -12.0, 4.8), u), (0, 0, 2.8))
        hidup_orang("Kakak", t, suara("kakak"))
        for i, (grup, asal, teks) in enumerate(zip(barang, awal, label)):
            datang = naik(t, w[i][0], 0.35)
            masuk = naik(t, w[2][1] + 0.15 + i * 0.1, 0.3)
            posisi = antara((asal[0], asal[1], asal[2] + 2.0 * (1 - datang)), (-1.35, -1.1, 2.6), masuk)
            grup.location = (posisi[0], posisi[1], posisi[2] + 1.1 * math.sin(math.pi * masuk))
            if i == 2 and w[2][0] + 0.35 < t < w[2][1]:  # jangkrik melompat
                grup.location.z += 0.45 * abs(math.sin((t - w[2][0]) * 7))
            ukur(grup, pop(t, w[i][0]) * (1 - masuk))
            teks.atur(pop(t, w[i][0] + 0.1))
        tas.scale = (1, 1, 1 + 0.12 * lompat(t, w[2][1] + 0.45, 0.3, 1.0))
        if w[1][0] < t < w[1][1]:
            lengan("Kakak", "kiri", x=-1.1)
        elif w[0][0] < t < w[0][1] or w[2][0] < t < w[2][1]:
            lengan("Kakak", "kanan", x=-1.1)
        for i, nama in enumerate(("G1", "G2", "G3", "Momo")):
            hidup_gecko(nama, t, fase=i * 0.7)

    return adegan, layar, gerak


def adegan5(w):
    """Di rumah: Momo keluar pelan dari tempat ngumpet."""
    adegan, kamera, layar = dasar()
    ruang_rumah()
    momo = gecko("Momo", (0, 1.5, 1.2), 0.45, -0.2)
    dito = orang("Dito", (-1.42, -1.9, 0), 0.5, 0.75)
    rumah = lencana(layar, "RUMAH BARU", 360, 160, 58, "#2A9D8F")
    hati = buat_hati(0.95, -0.9, 3.3, 0.085)

    def gerak(t, suara):
        lebar = naik(t, 0.2, 1.1)
        kamera_ke(kamera, antara((0, -8.0, 3.7), (0, -13.4, 4.5), lebar),
                  antara((0, 0, 2.0), (0, 0, 2.55), lebar))
        rumah.atur(pop(t, w[0][0]))
        keluar = naik(t, 0.55, 1.3)
        momo.location = (0.1 * keluar, 1.5 - 1.45 * keluar, 1.2)
        kedip_pelan = kedip(t, w[0][1] + 0.15, 0.25, 0.3, 0.25)
        senang = t > w[0][1] + 1.0
        hidup_gecko("Momo", t, 0.0, 1.0 if senang else kedip_pelan)
        langkah_gecko("Momo", t, 0.55 < t < 1.85)
        bpy.data.objects["Momo_kepala"].rotation_euler.z = 0.17 + 0.45 * math.sin(
            (t - 2.0) * 3.2) * (naik(t, 2.0, 0.3) - naik(t, w[0][1], 0.3))
        hidup_orang("Dito", t, suara("dito"))
        dito.location = (-1.42, -1.9, 0.08 * abs(math.sin(t * 4)) if t > w[0][1] else 0.0)
        lengan("Dito", "kiri", x=-1.2 * naik(t, w[0][0], 0.3))
        ukur(hati, pop(t, w[0][1] + 0.45) * (1 + 0.1 * math.sin(t * 9)))

    return adegan, layar, gerak


def adegan6(w):
    """Ajakan: semua di depan toko."""
    adegan, kamera, layar = dasar()
    latar_sinar(kamera, "#6EC6FF", "#D6F0FF")
    toko_luar(papan=False)
    gecko("G1", (1.15, 1.05, 1.0), 0.44, -0.3)
    momo = gecko("Momo", (0.3, -2.1, 0), 0.54, -0.35)
    dito = orang("Dito", (-1.35, -1.3, 0), 0.55, 0.25)
    orang("Kakak", (1.55, -1.0, 0), 0.55, -0.3)
    hujan = konfeti()

    def kartu():
        layar.persegi(360, 232, 636, 276, 46, GELAP, 1)
        layar.persegi(360, 232, 620, 260, 40, "#FFFFFF", 2)
        layar.tulis("WINGS", 360, 185, 128, "#E0457B", GELAP, 6, lapis=4, maks=560)
        layar.tulis("GECKO SHOP", 360, 312, 58, "#2A9D8F", GELAP, 4, lapis=4, maks=540)

    nama = Kelompok(layar, 360, 232, kartu)
    tombol = lencana(layar, "DM SEKARANG!", 360, 440, 54, "#2FAF62")

    def gerak(t, suara):
        u = mulus(t / (w[1][1] + EKOR[6]))
        kamera_ke(kamera, antara((0, -13.2, 4.0), (0, -14.6, 4.2), u), (0, 0, 1.9))
        nama.atur(pop(t, 0.2, 0.45))
        denyut = 1 + 0.07 * max(0.0, math.sin((t - w[1][0]) * 7)) if t > w[1][0] + 0.3 else 1.0
        tombol.atur(pop(t, w[1][0]) * denyut)
        hujan(t, t > w[1][0])
        momo.location = (0.3, -2.1, lompat(t, w[0][0], 0.35, 0.4)
                         + (0.22 * abs(math.sin(t * 5.5)) if t > w[1][0] else 0.0))
        hidup_gecko("Momo", t, suara("momo"), 1.0 if t > w[1][1] + 0.6 else 0.0)
        hidup_gecko("G1", t, fase=1.4)
        hidup_orang("Dito", t, suara("dito"))
        hidup_orang("Kakak", t, suara("kakak"), fase=1.3)
        lengan("Dito", "kanan", y=(2.4 + 0.3 * math.sin(t * 8)) * naik(t, 0.3, 0.3))
        lengan("Kakak", "kiri", y=-(2.4 + 0.3 * math.sin(t * 8 + 1)) * naik(t, w[1][0] - 0.2, 0.3))
        dito.location.z = 0.12 * abs(math.sin(t * 5.5 + 1.2)) if t > w[1][0] else 0.0

    return adegan, layar, gerak


SUSUN = [adegan0, adegan1, adegan2, adegan3, adegan4, adegan5, adegan6]


def bangun(nomor, data):
    """Panggung adegan ke-`nomor` lengkap dengan subtitle dan transisi.

    Kembalikan (adegan, atur) dengan atur(f) untuk frame lokal ke-f.
    """
    info = data["adegan"][nomor]
    w, kuat, jumlah = info["baris"], info["kuat"], info["jumlah"]
    adegan, layar, gerak = SUSUN[nomor](w)
    adegan.eevee.taa_render_samples = 20

    subtitle = [Kelompok(layar, 360, 1062, lambda s=s, sorot=sorot: layar.subtitle(s, sorot))
                for _, s, _, sorot in ADEGAN[nomor]]

    # bidang miring berwarna yang menyapu layar saat pindah adegan
    def buat_geser(warna):
        mesh = bpy.data.meshes.new("geser")
        titik = [(-520, -700), (440, -700), (520, 700), (-440, 700)]
        mesh.from_pydata([(x * layar.k, y * layar.k, 0) for x, y in titik], [], [(0, 1, 2, 3)])
        mesh.materials.append(pancar(warna))
        return layar.pasang(taut("geser", mesh), 360, 640, 30)

    masuk = buat_geser(WARNA_GESER[nomor - 1]) if nomor > 0 else None
    keluar = buat_geser(WARNA_GESER[nomor]) if nomor < len(SUSUN) - 1 else None
    lama = 0.2

    def atur(f):
        t = f / FPS

        def suara(nama):
            for (awal, akhir), baris in zip(w, ADEGAN[nomor]):
                if baris[0] == nama and awal <= t <= akhir:
                    return kuat[f]
            return 0.0

        gerak(t, suara)
        for i, grup in enumerate(subtitle):
            awal = w[i][0] - 0.08
            akhir = w[i + 1][0] - 0.08 if i + 1 < len(w) else w[i][1] + 1.2
            grup.atur(0.85 + 0.15 * mulus((t - awal) / 0.14) if awal <= t < akhir else 0.0)
        for obj, posisi in ((masuk, 360 + 1010 * mulus(t / lama)),
                            (keluar, 360 - 1010 * (1 - mulus((t - jumlah / FPS + lama) / lama)))):
            if obj:
                obj.location.x = (posisi - LEBAR / 2) * layar.k
                obj.hide_render = not -640 < posisi < 1360

    return adegan, atur


def render_frame(adegan, atur, f, tujuan):
    atur(f)
    sementara = tujuan.with_name("sedang_dibuat.png")
    adegan.render.filepath = str(sementara)
    bpy.ops.render.render(write_still=True)
    sementara.replace(tujuan)


def cek(data, pilihan):
    """Lembar contoh: tiap kolom satu adegan, tiga momen dari atas ke bawah."""
    sementara = PROYEK / "pratinjau" / "cek.png"
    sementara.parent.mkdir(exist_ok=True)
    kolom = []
    for n in pilihan:
        info = data["adegan"][n]
        adegan, atur = bangun(n, data)
        gambar_list = []
        for titik in (0.12, 0.55, 0.9):
            render_frame(adegan, atur, int(info["jumlah"] * titik), sementara)
            g = bpy.data.images.load(str(sementara))
            isi = np.empty(LEBAR * TINGGI * 4, dtype=np.float32)
            g.pixels.foreach_get(isi)
            gambar_list.append(isi.reshape(TINGGI, LEBAR, 4)[::3, ::3].copy())
            sementara.unlink()
        kolom.append(np.concatenate(gambar_list[::-1], axis=0))
    isi = np.concatenate(kolom, axis=1).astype(np.float32)
    lembar = bpy.data.images.new("lembar", isi.shape[1], isi.shape[0], alpha=True)
    lembar.pixels.foreach_set(isi.ravel())
    lembar.filepath_raw = str(PROYEK / "pratinjau" / "cek_animasi.png")
    lembar.file_format = "PNG"
    lembar.save()
    print("SELESAI cek")


def render_adegan(nomor, data):
    FRAME.mkdir(parents=True, exist_ok=True)
    info = data["adegan"][nomor]
    jalur = [FRAME / f"f_{info['mulai'] + f + 1:05d}.png" for f in range(info["jumlah"])]
    if all(j.exists() for j in jalur):
        print("SELESAI adegan", nomor, "(sudah ada)")
        return
    adegan, atur = bangun(nomor, data)
    for f, tujuan in enumerate(jalur):
        if not tujuan.exists():
            render_frame(adegan, atur, f, tujuan)
    print("SELESAI adegan", nomor)


def rakit(data):
    jumlah = data["total"]
    bingkai = [FRAME / f"f_{i:05d}.png" for i in range(1, jumlah + 1)]
    kurang = [b.name for b in bingkai if not b.exists()]
    if kurang:
        raise RuntimeError(f"{len(kurang)} frame belum ada, mulai dari {kurang[0]}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    adegan = bpy.context.scene
    adegan.view_settings.view_transform = "Standard"
    render = adegan.render
    render.resolution_x, render.resolution_y, render.fps = LEBAR, TINGGI, FPS
    adegan.frame_start, adegan.frame_end = 1, jumlah
    urutan = adegan.sequence_editor_create().strips
    gambar = urutan.new_image("gambar", str(bingkai[0]), channel=2, frame_start=1)
    for b in bingkai[1:]:
        gambar.elements.append(b.name)
    urutan.new_sound("suara", str(CAMPURAN), channel=1, frame_start=1)
    render.image_settings.media_type = "VIDEO"
    render.image_settings.file_format = "FFMPEG"
    render.ffmpeg.format = "MPEG4"
    render.ffmpeg.codec = "H264"
    render.ffmpeg.constant_rate_factor = "HIGH"
    render.ffmpeg.audio_codec = "AAC"
    render.filepath = str(HASIL)
    bpy.ops.render.render(animation=True)
    print("SELESAI video", HASIL)


def main():
    argumen = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--siapkan" in argumen:
        siapkan()
        return
    data = json.loads(WAKTU.read_text())
    if "--cek" in argumen:
        pilihan = [int(a) for a in argumen[argumen.index("--cek") + 1:]]
        cek(data, pilihan or list(range(len(SUSUN))))
    elif "--adegan" in argumen:
        render_adegan(int(argumen[argumen.index("--adegan") + 1]), data)
    elif "--rakit" in argumen:
        rakit(data)


if __name__ == "__main__":
    main()
