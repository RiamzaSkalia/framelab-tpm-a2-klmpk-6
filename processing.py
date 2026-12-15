"""Fungsi dasar pengolahan video dengan OpenCV."""
from pathlib import Path
import subprocess
import cv2
import numpy as np
import imageio_ffmpeg


def buka_video(path):
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        cap.release()
        raise ValueError('Video tidak dapat dibuka. Pastikan file MP4 valid.')
    return cap


def informasi(path):
    cap = buka_video(path)
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if not np.isfinite(fps) or fps <= 0 or min(n, w, h) <= 0:
            raise ValueError('Metadata video tidak valid atau video kosong.')
        return {'lebar': w, 'tinggi': h, 'fps': fps, 'frame': n, 'durasi': n / fps}
    finally:
        cap.release()


def ambil_frame(path, indeks):
    cap = buka_video(path)
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(indeks))
        ok, frame = cap.read()
        if not ok:
            raise ValueError(f'Frame {indeks} tidak dapat dibaca.')
        return frame
    finally:
        cap.release()


def ekstraksi(path):
    m = informasi(path)
    if m['frame'] < 3:
        raise ValueError('Video harus memiliki setidaknya tiga frame.')
    indices = [0, m['frame'] // 2, m['frame'] - 1]
    return [(i, ambil_frame(path, i)) for i in indices]


def beda_frame(a, b):
    return cv2.absdiff(a, b)


def proses_frame(frame, mode, p=None):
    p = p or {}
    if mode == 'Grayscale':
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    if mode == 'Brightness & Contrast':
        # I baru = alpha * I lama + beta; klip agar piksel tetap 0–255.
        return np.clip(frame.astype(np.float32) * p['contrast'] + p['brightness'], 0, 255).astype(np.uint8)
    if mode == 'Resize':
        size = (int(p['lebar']), int(p['tinggi']))
        if min(size) < 2:
            raise ValueError('Ukuran video tidak valid.')
        return cv2.resize(frame, size, interpolation=cv2.INTER_AREA if size[0] < frame.shape[1] else cv2.INTER_LINEAR)
    if mode == 'Rotasi':
        arah = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}
        return cv2.rotate(frame, arah[p['sudut']])
    if mode == 'Flip':
        return cv2.flip(frame, 1 if p['arah'] == 'Horizontal' else 0)
    if mode == 'Watermark':
        result = frame.copy()
        h, w = result.shape[:2]
        teks = p['teks'].strip()
        if not teks:
            raise ValueError('Teks watermark tidak boleh kosong.')
        font = cv2.FONT_HERSHEY_SIMPLEX
        scale = float(p['ukuran'])
        tebal = 2
        margin = max(2, min(w, h) // 35)
        (tw, th), baseline = cv2.getTextSize(teks, font, scale, tebal)
        scale *= min(1, max(1, w - 2 * margin) / max(1, tw), max(1, h - 2 * margin) / max(1, th + baseline))
        (tw, th), baseline = cv2.getTextSize(teks, font, scale, tebal)
        pos = p['posisi']
        x = margin if 'kiri' in pos else w - tw - margin if 'kanan' in pos else (w - tw) // 2
        y = margin + th if 'Atas' in pos else h - baseline - margin if 'Bawah' in pos else (h + th) // 2
        xy = (max(0, x), max(th, y))
        cv2.putText(result, teks, xy, font, scale, (0, 0, 0), tebal + 2, cv2.LINE_AA)
        cv2.putText(result, teks, xy, font, scale, (255, 255, 255), tebal, cv2.LINE_AA)
        return result
    if mode in ('Slicing', 'Salin video'):
        return frame.copy()
    raise ValueError('Fitur tidak dikenali.')


def encode_mp4(src, dst):
    # MP4 dengan H.264 dan yuv420p agar cocok untuk preview browser.
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', str(src),
           '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
           '-movflags', '+faststart', '-an', str(dst)]
    subprocess.run(cmd, check=True, capture_output=True)


def proses_video(src, dst, mode, p=None, progress=None):
    p = p or {}
    src, dst = Path(src), Path(dst)
    if src.resolve() == dst.resolve() or dst.exists():
        raise ValueError('Gunakan nama file output baru.')
    m = informasi(src)
    fps, n = m['fps'], m['frame']
    start, end = 0, n
    if mode == 'Slicing':
        a, b = float(p['mulai']), float(p['selesai'])
        if not 0 <= a < b <= m['durasi'] + 1e-7:
            raise ValueError('Waktu mulai harus lebih kecil dari waktu selesai dan berada dalam durasi video.')
        start, end = int(round(a * fps)), min(n, int(round(b * fps)))
        if start >= end:
            raise ValueError('Potongan terlalu pendek untuk menghasilkan frame.')
    if mode == 'Frame Difference' and n < 2:
        raise ValueError('Frame difference membutuhkan setidaknya dua frame.')
    cap = buka_video(src)
    writer = None
    dst.parent.mkdir(parents=True, exist_ok=True)
    temp = dst.with_name(dst.stem + '_sementara.mp4')
    prev, count = None, 0
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES, start)
        for i in range(start, end):
            ok, frame = cap.read()
            if not ok:
                raise ValueError(f'Video gagal dibaca pada frame {i}.')
            if mode == 'Frame Difference':
                if prev is None:
                    prev = frame
                    continue
                result = beda_frame(prev, frame)
                prev = frame
            else:
                result = proses_frame(frame, mode, p)
            if writer is None:
                h, w = result.shape[:2]
                # Codec MP4 umumnya memerlukan dimensi genap. Tambahkan satu piksel jika perlu.
                size = (w + w % 2, h + h % 2)
                writer = cv2.VideoWriter(str(temp), cv2.VideoWriter_fourcc(*'mp4v'), fps, size)
                if not writer.isOpened():
                    raise ValueError('VideoWriter tidak dapat membuat file.')
            h, w = result.shape[:2]
            result = cv2.copyMakeBorder(result, 0, h % 2, 0, w % 2, cv2.BORDER_REPLICATE)
            writer.write(result)
            count += 1
            if progress and (count % 10 == 0 or i == end - 1):
                progress((i - start + 1) / (end - start))
        if not count:
            raise ValueError('Tidak ada frame yang berhasil diproses.')
        writer.release()
        writer = None
        encode_mp4(temp, dst)
        informasi(dst)
        if progress:
            progress(1.0)
        return dst
    except Exception:
        dst.unlink(missing_ok=True)
        raise
    finally:
        cap.release()
        if writer is not None:
            writer.release()
        temp.unlink(missing_ok=True)
