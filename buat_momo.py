"""Membuat karakter Momo (leopard gecko kotak-kotak) dan gambar pratinjaunya.

Jalankan:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup -P buat_momo.py

Rig-nya sederhana: tiap bagian adalah objek dengan titik putar di sendinya.
Momo menghadap ke arah -Y, lantai di Z = 0.
"""
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

PROYEK = Path(__file__).resolve().parent

WARNA_MOMO = {
    "kulit": "#FFC928",
    "perut": "#FFF1CC",
    "totol": "#4A2E22",
    "ekor": "#FFF6E0",
    "mata": "#1D1412",
    "kilau": "#FFFFFF",
    "pipi": "#FF8FA3",
}


def bahan(nama, hex_warna, kasar=0.55):
    """Material polos. Warna hex (sRGB) diubah ke linear untuk Blender."""
    def linear(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    rgb = [linear(int(hex_warna[i:i + 2], 16) / 255) for i in (1, 3, 5)]
    mat = bpy.data.materials.new(nama)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = kasar
    return mat


def bagian(nama, pivot, kotak, induk=None):
    """Gabungan beberapa kotak bersudut tumpul menjadi satu objek.

    kotak: daftar (pusat_dunia, ukuran, material). pivot: titik putar (dunia).
    """
    pivot = Vector(pivot)
    titik, muka, indeks, daftar_bahan = [], [], [], []
    for pusat, ukuran, mat in kotak:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=ukuran, verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(0.11, min(ukuran) * 0.28),
                        segments=3, profile=0.5, affect="EDGES")
        bm.verts.index_update()
        awal = len(titik)
        geser = Vector(pusat) - pivot
        titik += [v.co + geser for v in bm.verts]
        if mat not in daftar_bahan:
            daftar_bahan.append(mat)
        for f in bm.faces:
            muka.append([awal + v.index for v in f.verts])
            indeks.append(daftar_bahan.index(mat))
        bm.free()

    mesh = bpy.data.meshes.new(nama)
    mesh.from_pydata(titik, [], muka)
    for mat in daftar_bahan:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", indeks)
    mesh.update()

    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)
    obj["pivot"] = pivot
    if induk:
        obj.parent = induk
        obj.location = pivot - Vector(induk["pivot"])
    else:
        obj.location = pivot
    return obj


def atur_kelopak(obj, tutup):
    """tutup: 0 = melek, 1 = merem. Saat melek kelopak disembunyikan."""
    obj.scale.z = max(tutup, 0.001)
    obj.hide_render = obj.hide_viewport = tutup < 0.05


def buat_momo(nama="Momo", warna=WARNA_MOMO):
    m = {k: bahan(f"{nama}_{k}", v, 0.15 if k == "mata" else 0.55) for k, v in warna.items()}
    bsdf = m["kilau"].node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    bsdf.inputs["Emission Strength"].default_value = 0.6
    kulit, perut, totol = m["kulit"], m["perut"], m["totol"]

    akar = bpy.data.objects.new(nama, None)
    bpy.context.collection.objects.link(akar)
    akar["pivot"] = Vector((0, 0, 0))

    def titik_atas(z, daftar):
        return [((x, y, z), (s, s * 0.85, 0.07), totol) for x, y, s in daftar]

    badan = bagian(f"{nama}_badan", (0, 0.45, 0.95), [
        ((0, 0.45, 0.98), (1.5, 2.0, 0.9), kulit),
        ((0, 0.45, 0.62), (1.56, 1.9, 0.3), perut),
        *titik_atas(1.43, [(-0.35, -0.05, 0.3), (0.3, 0.25, 0.24), (-0.15, 0.6, 0.2),
                           (0.38, 0.85, 0.32), (-0.42, 1.1, 0.24), (0.05, 1.25, 0.16)]),
        ((0.76, 0.2, 1.1), (0.07, 0.26, 0.24), totol),
        ((0.76, 0.95, 0.98), (0.07, 0.2, 0.18), totol),
        ((-0.76, 0.55, 1.12), (0.07, 0.28, 0.24), totol),
    ], akar)

    kepala = bagian(f"{nama}_kepala", (0, -0.55, 1.3), [
        ((0, -1.1, 1.72), (2.1, 1.6, 1.4), kulit),
        ((0, -1.11, 1.2), (2.14, 1.64, 0.46), perut),
        *titik_atas(2.42, [(-0.55, -1.35, 0.28), (0.25, -1.55, 0.18), (0.55, -0.95, 0.3),
                           (-0.1, -0.8, 0.22), (-0.65, -0.65, 0.16)]),
        ((1.06, -0.9, 1.95), (0.07, 0.3, 0.26), totol),
        ((-1.06, -0.7, 1.75), (0.07, 0.24, 0.2), totol),
        # lubang hidung dan pipi
        ((-0.13, -1.93, 1.55), (0.07, 0.05, 0.07), m["mata"]),
        ((0.13, -1.93, 1.55), (0.07, 0.05, 0.07), m["mata"]),
        ((-0.77, -1.93, 1.50), (0.27, 0.05, 0.14), m["pipi"]),
        ((0.77, -1.93, 1.50), (0.27, 0.05, 0.14), m["pipi"]),
    ], badan)

    bagian(f"{nama}_senyum", (0, -1.935, 1.22), [
        ((0, -1.935, 1.20), (0.46, 0.05, 0.07), m["mata"]),
        ((-0.26, -1.935, 1.25), (0.12, 0.05, 0.11), m["mata"]),
        ((0.26, -1.935, 1.25), (0.12, 0.05, 0.11), m["mata"]),
    ], kepala)
    # Mulut terbuka: titik putar di bibir atas supaya membuka ke bawah
    mulut = bagian(f"{nama}_mulut", (0, -1.94, 1.36), [
        ((0, -1.94, 1.19), (0.50, 0.07, 0.34), m["mata"]),
        ((0, -1.975, 1.09), (0.30, 0.03, 0.11), m["pipi"]),
    ], kepala)
    mulut.hide_render = mulut.hide_viewport = True

    for sisi, x in (("kiri", 0.55), ("kanan", -0.55)):
        bagian(f"{nama}_mata_{sisi}", (x, -1.93, 1.95), [
            ((x, -1.92, 1.95), (0.56, 0.12, 0.66), m["mata"]),
            ((x - 0.11, -1.99, 2.12), (0.18, 0.04, 0.2), m["kilau"]),
            ((x + 0.12, -1.99, 1.80), (0.09, 0.04, 0.1), m["kilau"]),
        ], kepala)
        # Kelopak diatur lewat atur_kelopak()
        kelopak = bagian(f"{nama}_kelopak_{sisi}", (x, -2.02, 2.31), [
            ((x, -2.02, 1.95), (0.64, 0.08, 0.74), kulit),
            ((x, -2.07, 1.80), (0.46, 0.04, 0.08), m["mata"]),
        ], kepala)
        atur_kelopak(kelopak, 0)

    for sx, lr in ((1, "kiri"), (-1, "kanan")):
        for y, db in ((-0.15, "depan"), (1.1, "belakang")):
            jari = [((sx * (1.2 + dx), y - 0.45, 0.1), (0.13, 0.24, 0.16), perut)
                    for dx in (-0.17, 0.0, 0.17)]
            bagian(f"{nama}_kaki_{db}_{lr}", (sx * 0.65, y, 0.8), [
                ((sx * 0.94, y, 0.68), (0.56, 0.42, 0.38), kulit),
                ((sx * 1.14, y, 0.42), (0.34, 0.38, 0.56), kulit),
                ((sx * 1.2, y - 0.12, 0.15), (0.52, 0.52, 0.26), kulit),
                *jari,
            ], badan)

    # Ekor gemuk berbelang, tiap ruas menempel pada ruas sebelumnya
    ruas = [  # (awal_y, panjang, lebar, tinggi, material)
        (1.40, 0.70, 0.80, 0.62, kulit),
        (2.02, 0.80, 1.00, 0.74, m["ekor"]),
        (2.74, 0.70, 0.74, 0.56, kulit),
        (3.36, 0.60, 0.40, 0.32, m["ekor"]),
    ]
    induk = badan
    for i, (y, p, l, t, mat) in enumerate(ruas, 1):
        z = 0.88
        kotak = [((0, y + p / 2, z), (l, p, t), mat)]
        if i < 4:
            kotak += [((-l * 0.18, y + p * 0.38, z + t / 2), (l * 0.28, 0.2, 0.07), totol),
                      ((l * 0.2, y + p * 0.68, z + t / 2), (l * 0.22, 0.18, 0.07), totol)]
        induk = bagian(f"{nama}_ekor{i}", (0, y + 0.06, z), kotak, induk)
        induk.rotation_euler.z = (-0.22, -0.26, -0.3, -0.34)[i - 1]

    return akar


def arahkan(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def siapkan_panggung():
    adegan = bpy.context.scene
    adegan.render.engine = "BLENDER_EEVEE"
    adegan.view_settings.view_transform = "Standard"

    dunia = bpy.data.worlds.new("Langit")
    adegan.world = dunia
    if dunia.node_tree is None:
        dunia.use_nodes = True
    latar = dunia.node_tree.nodes["Background"]
    latar.inputs["Color"].default_value = (1.0, 0.95, 0.9, 1)
    latar.inputs["Strength"].default_value = 0.48
    simpul, sambung = dunia.node_tree.nodes, dunia.node_tree.links
    langit = simpul.new("ShaderNodeBackground")
    langit.inputs["Color"].default_value = (0.30, 0.65, 0.92, 1)
    campur = simpul.new("ShaderNodeMixShader")
    jalur = simpul.new("ShaderNodeLightPath")
    sambung.new(jalur.outputs["Is Camera Ray"], campur.inputs["Fac"])
    sambung.new(latar.outputs["Background"], campur.inputs[1])
    sambung.new(langit.outputs["Background"], campur.inputs[2])
    sambung.new(campur.outputs["Shader"], simpul["World Output"].inputs["Surface"])

    matahari = bpy.data.lights.new("Matahari", "SUN")
    matahari.energy = 2.4
    matahari.angle = 0.2
    lampu = bpy.data.objects.new("Matahari", matahari)
    adegan.collection.objects.link(lampu)
    lampu.location = (3, -8, 6)
    arahkan(lampu, (0, 0, 0))

    bagian("Lantai", (0, 0, -0.25),
           [((0, 0, -0.25), (60, 60, 0.5), bahan("lantai", "#8BD17C", 0.9))])

    kamera = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera"))
    adegan.collection.objects.link(kamera)
    adegan.camera = kamera
    return adegan, kamera


def pratinjau():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    buat_momo()
    adegan, kamera = siapkan_panggung()
    adegan.render.resolution_x = adegan.render.resolution_y = 640

    folder = PROYEK / "pratinjau"
    folder.mkdir(exist_ok=True)
    kelopak = [o for o in bpy.data.objects if "_kelopak_" in o.name]

    def potret(nama, posisi, target, lensa, merem=False):
        kamera.location = posisi
        arahkan(kamera, target)
        kamera.data.lens = lensa
        for k in kelopak:
            atur_kelopak(k, 1 if merem else 0)
        adegan.render.filepath = str(folder / f"{nama}.png")
        bpy.ops.render.render(write_still=True)
        return adegan.render.filepath

    berkas = [
        potret("momo_samping", (11.5, -3.5, 4.5), (0, 0.6, 1.1), 62),
        potret("momo_merem", (0, -10, 2.6), (0, -0.8, 1.35), 85, merem=True),
        potret("momo_depan", (4.6, -9.5, 4.6), (0, 0.1, 1.15), 68),
    ]

    # Satukan tiga gambar menjadi satu lembar: depan | merem | samping
    piksel = []
    for jalur in (berkas[2], berkas[1], berkas[0]):
        gambar = bpy.data.images.load(jalur)
        data = np.empty(640 * 640 * 4, dtype=np.float32)
        gambar.pixels.foreach_get(data)
        piksel.append(data.reshape(640, 640, 4))
    lembar = bpy.data.images.new("lembar", 1920, 640, alpha=True)
    lembar.pixels.foreach_set(np.concatenate(piksel, axis=1).ravel())
    lembar.filepath_raw = str(folder / "momo.png")
    lembar.file_format = "PNG"
    lembar.save()
    for jalur in berkas:
        Path(jalur).unlink()

    # Simpan file .blend dalam keadaan melek, kamera tampak depan
    (PROYEK / "karakter").mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(PROYEK / "karakter" / "momo.blend"))
    print("SELESAI", folder / "momo.png")


if __name__ == "__main__":
    pratinjau()
