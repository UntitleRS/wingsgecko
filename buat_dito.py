"""Membuat karakter Dito (anak kos gaya kotak-kotak) dan gambar pratinjaunya.

Jalankan:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup -P buat_dito.py

Dito menghadap ke arah -Y, lantai di Z = 0, tingginya sekitar 4,9.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

PROYEK = Path(__file__).resolve().parent
sys.path.insert(0, str(PROYEK))
from buat_momo import arahkan, atur_kelopak, bagian, bahan, buat_momo, siapkan_panggung  # noqa: E402

WARNA_DITO = {
    "kulit": "#E5AC7E",
    "rambut": "#35231C",
    "hoodie": "#23B5AA",
    "garis": "#178A82",
    "celana": "#35415E",
    "sepatu": "#F6F4EF",
    "sol": "#E5484D",
    "mata": "#1D1412",
    "putih": "#FFFFFF",
    "pipi": "#E98B7C",
}


def buat_dito(nama="Dito", warna=WARNA_DITO):
    m = {k: bahan(f"{nama}_{k}", v) for k, v in warna.items()}
    akar = bpy.data.objects.new(nama, None)
    bpy.context.collection.objects.link(akar)
    akar["pivot"] = Vector((0, 0, 0))

    for sx, sisi in ((1, "kiri"), (-1, "kanan")):
        x = sx * 0.38
        bagian(f"{nama}_kaki_{sisi}", (x, 0, 1.5), [
            ((x, 0, 0.91), (0.68, 0.7, 1.22), m["celana"]),
            ((x, -0.08, 0.27), (0.72, 0.88, 0.34), m["sepatu"]),
            ((x, -0.08, 0.08), (0.75, 0.92, 0.16), m["sol"]),
        ], akar)

    badan = bagian(f"{nama}_badan", (0, 0, 1.5), [
        ((0, 0, 2.35), (1.56, 0.86, 1.74), m["hoodie"]),
        ((0, -0.45, 1.92), (0.92, 0.07, 0.46), m["garis"]),   # saku
        ((-0.18, -0.46, 2.82), (0.07, 0.05, 0.5), m["putih"]),  # tali hoodie
        ((0.18, -0.46, 2.87), (0.07, 0.05, 0.4), m["putih"]),
        ((0, 0.5, 3.0), (1.3, 0.32, 0.6), m["garis"]),          # tudung
    ], akar)

    for sx, sisi in ((1, "kiri"), (-1, "kanan")):
        x = sx * 1.08
        bagian(f"{nama}_lengan_{sisi}", (sx * 0.98, 0, 2.98), [
            ((x, 0, 2.55), (0.56, 0.62, 1.12), m["hoodie"]),
            ((x, 0, 1.97), (0.6, 0.66, 0.18), m["garis"]),
            ((x, 0, 1.67), (0.5, 0.56, 0.46), m["kulit"]),
        ], badan)

    kepala = bagian(f"{nama}_kepala", (0, 0, 3.2), [
        ((0, 0, 3.95), (1.66, 1.4, 1.5), m["kulit"]),
        ((0, 0.02, 4.72), (1.8, 1.54, 0.42), m["rambut"]),
        ((-0.2, -0.68, 4.56), (1.32, 0.22, 0.3), m["rambut"]),
        ((0.62, -0.68, 4.63), (0.5, 0.22, 0.2), m["rambut"]),
        ((0, 0.66, 4.12), (1.78, 0.3, 1.2), m["rambut"]),
        ((0.82, 0.14, 4.34), (0.18, 1.06, 0.68), m["rambut"]),
        ((-0.82, 0.14, 4.34), (0.18, 1.06, 0.68), m["rambut"]),
        ((0.25, 0.05, 5.0), (0.8, 0.8, 0.24), m["rambut"]),
        ((-0.56, -0.71, 3.68), (0.22, 0.05, 0.12), m["pipi"]),
        ((0.56, -0.71, 3.68), (0.22, 0.05, 0.12), m["pipi"]),
    ], badan)

    for sx, sisi in ((1, "kiri"), (-1, "kanan")):
        x = sx * 0.37
        bagian(f"{nama}_mata_{sisi}", (x, -0.72, 3.98), [
            ((x, -0.72, 3.98), (0.25, 0.08, 0.36), m["mata"]),
            ((x - 0.05, -0.765, 4.08), (0.09, 0.03, 0.1), m["putih"]),
        ], kepala)
        kelopak = bagian(f"{nama}_kelopak_{sisi}", (x, -0.79, 4.19), [
            ((x, -0.79, 3.98), (0.31, 0.05, 0.42), m["kulit"]),
            ((x, -0.82, 3.86), (0.24, 0.03, 0.05), m["mata"]),
        ], kepala)
        atur_kelopak(kelopak, 0)
        bagian(f"{nama}_alis_{sisi}", (x, -0.74, 4.31), [
            ((x, -0.74, 4.31), (0.38, 0.07, 0.09), m["rambut"]),
        ], kepala)

    def mulut(jenis, kotak):
        return bagian(f"{nama}_{jenis}", (0, -0.72, 3.6), kotak, kepala)

    mulut("senyum", [((0, -0.72, 3.48), (0.34, 0.05, 0.08), m["mata"]),
                     ((-0.2, -0.72, 3.54), (0.1, 0.05, 0.1), m["mata"]),
                     ((0.2, -0.72, 3.54), (0.1, 0.05, 0.1), m["mata"])])
    mulut("sedih", [((0, -0.72, 3.52), (0.3, 0.05, 0.08), m["mata"]),
                    ((-0.18, -0.72, 3.46), (0.1, 0.05, 0.1), m["mata"]),
                    ((0.18, -0.72, 3.46), (0.1, 0.05, 0.1), m["mata"])])
    mulut("mulut", [((0, -0.72, 3.46), (0.42, 0.06, 0.32), m["mata"]),
                    ((0, -0.75, 3.37), (0.24, 0.03, 0.1), m["pipi"])])
    atur_ekspresi("senyum", nama)
    return akar


def atur_ekspresi(ekspresi, nama="Dito"):
    """ekspresi: "senyum", "sedih", atau "kaget"."""
    o = bpy.data.objects
    tampil = {"senyum": "senyum", "sedih": "sedih", "kaget": "mulut"}[ekspresi]
    for jenis in ("senyum", "sedih", "mulut"):
        benda = o[f"{nama}_{jenis}"]
        benda.hide_render = benda.hide_viewport = jenis != tampil
    for sx, sisi in ((1, "kiri"), (-1, "kanan")):
        alis = o[f"{nama}_alis_{sisi}"]
        alis.location.z = alis["pivot"][2] - o[f"{nama}_kepala"]["pivot"][2]
        alis.location.z += 0.13 if ekspresi == "kaget" else 0.0
        alis.rotation_euler.y = sx * 0.32 if ekspresi == "sedih" else 0.0


def pratinjau():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dito = buat_dito()
    momo = buat_momo()
    adegan, kamera = siapkan_panggung()
    lebar, tinggi = 480, 640
    adegan.render.resolution_x, adegan.render.resolution_y = lebar, tinggi
    kamera.location = (0, -17, 4.6)
    arahkan(kamera, (0, 0, 2.65))
    kamera.data.lens = 82

    o = bpy.data.objects
    sendi = [o[f"Dito_{n}"] for n in ("badan", "kepala", "lengan_kiri", "lengan_kanan",
                                       "kaki_kiri", "kaki_kanan")]

    def netral():
        dito.location, dito.rotation_euler = (0, 0, 0), (0, 0, -0.35)
        for s in sendi:
            s.rotation_euler = (0, 0, 0)
        atur_ekspresi("senyum")
        for benda in [momo, *momo.children_recursive]:
            benda.hide_render = True

    def santai():
        pass

    def lesu():
        atur_ekspresi("sedih")
        o["Dito_kepala"].rotation_euler.x = 0.24
        o["Dito_badan"].rotation_euler.x = 0.1
        for s in ("kiri", "kanan"):
            o[f"Dito_lengan_{s}"].rotation_euler.x = -0.2

    def kaget():
        atur_ekspresi("kaget")
        dito.location.z = 0.55
        o["Dito_kepala"].rotation_euler.x = -0.12
        o["Dito_lengan_kiri"].rotation_euler.y = -2.45
        o["Dito_lengan_kanan"].rotation_euler.y = 2.45
        o["Dito_kaki_kiri"].rotation_euler.y = -0.3
        o["Dito_kaki_kanan"].rotation_euler.y = 0.3

    def pegang_momo():
        o["Dito_lengan_kiri"].rotation_euler.x = -1.12
        o["Dito_kepala"].rotation_euler = (0.16, 0, 0.3)
        for benda in [momo, *momo.children_recursive]:
            tersembunyi = benda.name.endswith("_mulut") or "_kelopak_" in benda.name
            benda.hide_render = tersembunyi
        # telapak tangan setelah lengan diangkat, dalam koordinat dunia
        bpy.context.view_layer.update()
        lengan = o["Dito_lengan_kiri"]
        telapak = lengan.matrix_world @ (Vector((1.08, 0, 1.67)) - Vector(lengan["pivot"]))
        momo.scale = (0.3, 0.3, 0.3)
        momo.location = telapak + Vector((0, 0, 0.26))
        momo.rotation_euler.z = -0.5

    piksel = []
    for nama, pose in (("santai", santai), ("lesu", lesu), ("kaget", kaget),
                       ("momo", pegang_momo)):
        netral()
        pose()
        adegan.render.filepath = str(PROYEK / "pratinjau" / f"dito_{nama}.png")
        bpy.ops.render.render(write_still=True)
        gambar = bpy.data.images.load(adegan.render.filepath)
        data = np.empty(lebar * tinggi * 4, dtype=np.float32)
        gambar.pixels.foreach_get(data)
        piksel.append(data.reshape(tinggi, lebar, 4))
        Path(adegan.render.filepath).unlink()

    lembar = bpy.data.images.new("lembar", lebar * len(piksel), tinggi, alpha=True)
    lembar.pixels.foreach_set(np.concatenate(piksel, axis=1).ravel())
    lembar.filepath_raw = str(PROYEK / "pratinjau" / "dito.png")
    lembar.file_format = "PNG"
    lembar.save()

    netral()
    bpy.ops.wm.save_as_mainfile(filepath=str(PROYEK / "karakter" / "dito.blend"))
    print("SELESAI", lembar.filepath_raw)


if __name__ == "__main__":
    pratinjau()
