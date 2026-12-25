"""Fungsi bersama untuk adegan-adegan animasi."""
import math
from pathlib import Path

import aud
import bpy
import numpy as np

from buat_momo import bahan

FPS = 24
LEBAR, TINGGI = 720, 1280


def mulus(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def kedip(t, mulai, tutup=0.1, tahan=0.05, buka=0.1):
    """Nilai kelopak 0..1 untuk satu kedipan."""
    d = t - mulai
    if d <= 0 or d >= tutup + tahan + buka:
        return 0.0
    if d < tutup:
        return mulus(d / tutup)
    if d < tutup + tahan:
        return 1.0
    return 1 - mulus((d - tutup - tahan) / buka)


def baca_suara(berkas, mulai_bicara, sisa):
    """Untuk gerak mulut.

    Kembalikan (kekuatan suara per frame 0..1, posisi file di garis waktu,
    detik selesai bicara, detik jeda terpanjang di tengah kalimat).
    """
    suara = aud.Sound(str(berkas))
    rate = int(suara.specs[0])
    data = np.abs(suara.data()).max(axis=1)
    aktif = np.flatnonzero(data > 0.01)
    awal, akhir = aktif[0] / rate, aktif[-1] / rate
    celah = np.diff(aktif)
    i = int(celah.argmax())
    jeda = (aktif[i] + celah[i] / 2) / rate

    geser = mulai_bicara - awal
    jumlah = int(round((mulai_bicara + akhir - awal + sisa) * FPS))
    kuat = np.zeros(jumlah)
    for f in range(jumlah):
        a = max(0, int((f / FPS - geser) * rate))
        b = max(0, int(((f + 1) / FPS - geser) * rate))
        if b > a and a < len(data):
            kuat[f] = np.sqrt(np.mean(data[a:b] ** 2))
    kuat /= np.percentile(kuat[kuat > 0.01], 90)
    return (np.clip(kuat, 0, 1), float(geser),
            float(mulai_bicara + akhir - awal), float(jeda + geser))


def kunci_tampil(obj, tampil, frame):
    obj.hide_render = obj.hide_viewport = not tampil
    obj.keyframe_insert("hide_render", frame=frame)
    obj.keyframe_insert("hide_viewport", frame=frame)


def subtitle(kamera, daftar, jumlah, y=-0.72):
    """daftar: (awal_detik, akhir_detik, teks).

    Kembalikan objek "layar" yang skalanya bisa diatur saat lensa berubah.
    """
    layar = bpy.data.objects.new("layar", None)
    bpy.context.collection.objects.link(layar)
    layar.parent = kamera
    huruf = Path("C:/Windows/Fonts/ariblk.ttf")
    lapisan = [("#FFFFFF", 0.0, 0.0, -5.0)] + [
        ("#2A1A12", 0.009 * math.cos(a * math.pi / 4), 0.009 * math.sin(a * math.pi / 4), -5.005)
        for a in range(8)]
    bahan_huruf = {}
    for warna in ("#FFFFFF", "#2A1A12"):
        mat = bahan(f"huruf_{warna}", warna)
        simpul = mat.node_tree.nodes
        pancar = simpul.new("ShaderNodeEmission")
        pancar.inputs["Color"].default_value = (
            simpul["Principled BSDF"].inputs["Base Color"].default_value)
        mat.node_tree.links.new(pancar.outputs["Emission"],
                                simpul["Material Output"].inputs["Surface"])
        bahan_huruf[warna] = mat

    for n, (awal, akhir, isi) in enumerate(daftar):
        for i, (warna, dx, dy, z) in enumerate(lapisan):
            kurva = bpy.data.curves.new(f"sub{n}_{i}", "FONT")
            kurva.body, kurva.size = isi, 0.14
            kurva.align_x, kurva.align_y = "CENTER", "CENTER"
            if huruf.exists():
                kurva.font = bpy.data.fonts.load(str(huruf), check_existing=True)
            kurva.materials.append(bahan_huruf[warna])
            obj = bpy.data.objects.new(kurva.name, kurva)
            bpy.context.collection.objects.link(obj)
            obj.parent = layar
            obj.location = (dx, y + dy, z)
            obj.visible_shadow = False
            for f in range(jumlah):
                kunci_tampil(obj, awal <= f / FPS < akhir, f + 1)
    return layar


def cek(adegan, frame_contoh, keluaran):
    """Render beberapa frame contoh dan jajarkan dalam satu gambar."""
    piksel = []
    sementara = keluaran.with_name("cek_sementara.png")
    for frame in frame_contoh:
        adegan.frame_set(frame)
        adegan.render.filepath = str(sementara)
        bpy.ops.render.render(write_still=True)
        gambar = bpy.data.images.load(str(sementara))
        data = np.empty(LEBAR * TINGGI * 4, dtype=np.float32)
        gambar.pixels.foreach_get(data)
        piksel.append(data.reshape(TINGGI, LEBAR, 4))
        bpy.data.images.remove(gambar)
        sementara.unlink()
    lembar = bpy.data.images.new("lembar", LEBAR * len(piksel), TINGGI, alpha=True)
    lembar.pixels.foreach_set(np.concatenate(piksel, axis=1).ravel())
    lembar.filepath_raw = str(keluaran)
    lembar.file_format = "PNG"
    lembar.save()


def render_video(adegan, folder, suara, keluaran, lanjut=False):
    """Render per frame (bisa dilanjutkan), lalu gabungkan dengan suara jadi MP4."""
    folder.mkdir(parents=True, exist_ok=True)
    if not lanjut:
        for lama in folder.glob("f_*.png"):
            lama.unlink()
    render = adegan.render
    render.image_settings.file_format = "PNG"
    render.filepath = str(folder / "f_")
    render.use_overwrite = False
    jumlah = adegan.frame_end
    bpy.ops.render.render(animation=True)

    bingkai = [folder / f"f_{i:04d}.png" for i in range(1, jumlah + 1)]
    kurang = [b for b in bingkai if not b.exists() or b.stat().st_size == 0]
    if kurang:
        raise RuntimeError(f"{len(kurang)} frame belum ada, jalankan lagi dengan --lanjut")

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
    urutan.new_sound("suara", str(suara), channel=1, frame_start=1)
    render.image_settings.media_type = "VIDEO"
    render.image_settings.file_format = "FFMPEG"
    render.ffmpeg.format = "MPEG4"
    render.ffmpeg.codec = "H264"
    render.ffmpeg.constant_rate_factor = "HIGH"
    render.ffmpeg.audio_codec = "AAC"
    render.filepath = str(keluaran)
    bpy.ops.render.render(animation=True)
