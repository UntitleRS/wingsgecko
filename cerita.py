"""Pembantu untuk adegan: warna, teks layar, cahaya, kamera, terrarium."""
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

PROYEK = Path(__file__).resolve().parent
sys.path.insert(0, str(PROYEK))
from buat_momo import arahkan, bagian, bahan  # noqa: E402

LEBAR, TINGGI = 720, 1280
LENSA, JARAK_TEKS = 60, 5.0
GELAP = "#2B1D4A"
_bahan = {}


def linear(hex_warna):
    rgb = [int(hex_warna[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb], 1)


def cat(warna):
    if warna not in _bahan:
        _bahan[warna] = bahan(f"cat_{warna}", warna, 0.75)
    return _bahan[warna]


def pancar(warna, tembus=0.0):
    """Warna polos tanpa bayangan, untuk teks, label, dan kaca."""
    kunci = ("pancar", warna, tembus)
    if kunci not in _bahan:
        mat = bahan(f"pancar_{warna}_{tembus}", warna)
        s, sambung = mat.node_tree.nodes, mat.node_tree.links
        nyala = s.new("ShaderNodeEmission")
        nyala.inputs["Color"].default_value = linear(warna)
        keluar = nyala.outputs["Emission"]
        if tembus:
            bening = s.new("ShaderNodeBsdfTransparent")
            campur = s.new("ShaderNodeMixShader")
            campur.inputs["Fac"].default_value = tembus
            sambung.new(keluar, campur.inputs[1])
            sambung.new(bening.outputs["BSDF"], campur.inputs[2])
            keluar = campur.outputs["Shader"]
            mat.surface_render_method = "BLENDED"
        sambung.new(keluar, s["Material Output"].inputs["Surface"])
        _bahan[kunci] = mat
    return _bahan[kunci]


def kotak(pusat, ukuran, warna, putar=(0, 0, 0), mat=None):
    obj = bagian("benda", pusat, [(pusat, ukuran, mat or cat(warna))])
    obj.rotation_euler = putar
    return obj


def taut(nama, data):
    obj = bpy.data.objects.new(nama, data)
    bpy.context.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------- teks & label
class Layar:
    """Elemen 2D yang menempel di kamera. Koordinat dalam piksel dari kiri atas."""

    def __init__(self, kamera):
        self.kamera = kamera
        self.k = 36 * JARAK_TEKS / LENSA / TINGGI

    def pasang(self, obj, cx, cy, lapis):
        obj.parent = self.kamera
        obj.location = ((cx - LEBAR / 2) * self.k, (TINGGI / 2 - cy) * self.k,
                        -(JARAK_TEKS - lapis * 0.003))
        obj.visible_shadow = False
        return obj

    def persegi(self, cx, cy, lebar, tinggi, sudut, warna, lapis, tembus=0.0):
        titik = []
        for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            px, py = sx * (lebar / 2 - sudut), sy * (tinggi / 2 - sudut)
            for j in range(9):
                a = math.radians(i * 90 + j * 11.25)
                titik.append(((px + sudut * math.cos(a)) * self.k,
                              (py + sudut * math.sin(a)) * self.k, 0))
        mesh = bpy.data.meshes.new("persegi")
        mesh.from_pydata(titik, [], [range(len(titik))])
        mesh.materials.append(pancar(warna, tembus))
        return self.pasang(taut("persegi", mesh), cx, cy, lapis)

    def tulis(self, isi, cx, cy, ukuran, warna="#FFFFFF", tepi=None, tebal=0, lapis=3,
              maks=680, sorot=(), huruf="ariblk"):
        """Kembalikan lebar teks dalam piksel."""
        berkas = Path(f"C:/Windows/Fonts/{huruf}.ttf")

        def kurva(warna_dasar):
            c = bpy.data.curves.new("teks", "FONT")
            c.body, c.size = isi, ukuran * self.k
            c.align_x, c.align_y = "CENTER", "CENTER"
            c.space_line = 1.1
            if berkas.exists():
                c.font = bpy.data.fonts.load(str(berkas), check_existing=True)
            c.materials.append(pancar(warna_dasar))
            return c

        utama = kurva(warna)
        if sorot:
            utama.materials.append(pancar("#FFE135"))
            for kata in sorot:
                awal = isi.find(kata)
                for i in range(awal, awal + len(kata)) if awal >= 0 else ():
                    utama.body_format[i].material_index = 1
        obj = self.pasang(taut("teks", utama), cx, cy, lapis)
        bpy.context.view_layer.update()
        lebar = obj.dimensions.x / self.k
        skala = min(1.0, maks / lebar)
        obj.scale = (skala, skala, 1)
        if tepi:
            garis = kurva(tepi)
            for a in range(16):
                sudut = a * math.tau / 16
                salinan = self.pasang(taut("tepi", garis), cx + tebal * math.cos(sudut),
                                      cy + tebal * math.sin(sudut), lapis - 1)
                salinan.scale = (skala, skala, 1)
        return lebar * skala

    def judul(self, isi, cy, ukuran, warna="#FFFFFF"):
        self.tulis(isi, LEBAR / 2, cy, ukuran, warna, GELAP, ukuran * 0.085)

    def lencana(self, isi, cx, cy, ukuran, warna):
        lebar = self.tulis(isi, cx, cy, ukuran, "#FFFFFF", GELAP, ukuran * 0.07, lapis=5,
                           maks=600)
        w, h = lebar + ukuran * 0.9, ukuran * 1.5
        self.persegi(cx, cy, w + 12, h + 12, h * 0.34, GELAP, 1)
        self.persegi(cx, cy, w, h, h * 0.3, warna, 2)

    def subtitle(self, isi, sorot=()):
        baris = isi.count("\n") + 1
        self.persegi(LEBAR / 2, 1062, 660, 50 * baris + 44, 26, "#3D2A55", 6, tembus=0.08)
        self.tulis(isi, LEBAR / 2, 1062, 44, lapis=8, maks=620, sorot=sorot, huruf="arialbd")


# -------------------------------------------------------------------- panggung
def latar_sinar(kamera, atas, bawah):
    """Langit bergaris sinar seperti di video referensi."""
    jarak = 60
    tinggi = 36 * jarak / LENSA * 1.05
    lebar = tinggi * LEBAR / TINGGI
    mesh = bpy.data.meshes.new("langit")
    mesh.from_pydata([(-lebar / 2, -tinggi / 2, 0), (lebar / 2, -tinggi / 2, 0),
                      (lebar / 2, tinggi / 2, 0), (-lebar / 2, tinggi / 2, 0)],
                     [], [(0, 1, 2, 3)])
    mat = bahan("langit", atas)
    s, sambung = mat.node_tree.nodes, mat.node_tree.links

    def hitung(operasi, a, b=None):
        n = s.new("ShaderNodeMath")
        n.operation = operasi
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif v is not None:
                sambung.new(v, n.inputs[i])
        return n.outputs[0]

    def campur(fac, a, b):
        n = s.new("ShaderNodeMix")
        n.data_type = "RGBA"
        for soket, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, (int, float, tuple)):
                soket.default_value = v
            else:
                sambung.new(v, soket)
        return n.outputs[2]

    koordinat = s.new("ShaderNodeTexCoord")
    pisah = s.new("ShaderNodeSeparateXYZ")
    sambung.new(koordinat.outputs["Object"], pisah.inputs[0])
    x, y = pisah.outputs["X"], pisah.outputs["Y"]
    sudut = hitung("ARCTAN2", hitung("SUBTRACT", y, tinggi * 0.02), x)
    sinar = hitung("GREATER_THAN", hitung("SINE", hitung("MULTIPLY", sudut, 16)), 0.25)
    gradasi = hitung("ADD", hitung("DIVIDE", y, tinggi * 0.6), 0.45)
    gradasi = hitung("MINIMUM", hitung("MAXIMUM", gradasi, 0), 1)
    dasar = campur(gradasi, linear(bawah), linear(atas))
    hasil = campur(hitung("MULTIPLY", sinar, 0.16), dasar, (1, 1, 1, 1))
    nyala = s.new("ShaderNodeEmission")
    sambung.new(hasil, nyala.inputs["Color"])
    sambung.new(nyala.outputs["Emission"], s["Material Output"].inputs["Surface"])
    mesh.materials.append(mat)
    obj = taut("langit", mesh)
    obj.parent = kamera
    obj.location = (0, 0, -jarak)
    obj.visible_shadow = False


def dasar():
    """Adegan kosong dengan cahaya, matahari, dan kamera. Kembalikan (adegan, kamera, layar)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _bahan.clear()
    adegan = bpy.context.scene
    adegan.render.engine = "BLENDER_EEVEE"
    adegan.view_settings.view_transform = "Standard"
    adegan.render.resolution_x, adegan.render.resolution_y = LEBAR, TINGGI

    dunia = bpy.data.worlds.new("cahaya")
    adegan.world = dunia
    if dunia.node_tree is None:
        dunia.use_nodes = True
    dunia.node_tree.nodes["Background"].inputs["Color"].default_value = linear("#FFF4EA")
    dunia.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    matahari = bpy.data.lights.new("matahari", "SUN")
    matahari.energy, matahari.angle = 2.2, 0.15
    lampu = taut("matahari", matahari)
    lampu.location = (4, -8, 7)
    arahkan(lampu, (0, 0, 0))

    kamera = taut("kamera", bpy.data.cameras.new("kamera"))
    adegan.camera = kamera
    kamera.data.lens = LENSA
    kamera.location = (0, -14, 4.5)
    arahkan(kamera, (0, 0, 2.2))
    return adegan, kamera, Layar(kamera)


def terrarium(lebar, z=0.0):
    ungu = "#5B4478"
    kotak((0, 0, z + 0.3), (lebar, 2.6, 0.6), "#E9B96E")
    kotak((0, 0, z + 0.04), (lebar + 0.2, 2.8, 0.16), ungu)
    for sx in (-1, 1):
        for y in (-1.3, 1.3):
            kotak((sx * lebar / 2, y, z + 1.9), (0.14, 0.14, 3.6), ungu)
    for y in (-1.3, 1.3):
        kotak((0, y, z + 3.75), (lebar + 0.28, 0.22, 0.3), ungu)
    for sx in (-1, 1):
        kotak((sx * lebar / 2, 0, z + 3.75), (0.22, 2.6, 0.3), ungu)
    kaca = kotak((0, 1.32, z + 2.1), (lebar, 0.04, 3.1), "#BDF3FF",
                 mat=pancar("#BDF3FF", 0.45))
    kaca.visible_shadow = False


def proyeksi(adegan, kamera, titik):
    """Posisi piksel dari sebuah titik 3D."""
    bpy.context.view_layer.update()
    p = world_to_camera_view(adegan, kamera, Vector(titik))
    return p.x * LEBAR, (1 - p.y) * TINGGI
