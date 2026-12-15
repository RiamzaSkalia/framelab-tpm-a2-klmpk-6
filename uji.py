"""Pengujian fungsi OpenCV dengan satu video sintetis yang sama."""
from pathlib import Path
import csv
import json
import tempfile
import cv2
import numpy as np
from processing import informasi, ekstraksi, ambil_frame, beda_frame, proses_frame, proses_video, encode_mp4

ROOT = Path(__file__).parent / 'pengujian'
OUT = ROOT / 'hasil'
ROOT.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)
SRC = ROOT / 'video_asli.mp4'


def buat_video():
    if SRC.exists():
        return
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / 'raw.mp4'
        w = cv2.VideoWriter(str(raw), cv2.VideoWriter_fourcc(*'mp4v'), 15, (320, 240))
        assert w.isOpened()
        for i in range(120):
            f = np.full((240, 320, 3), (45, 58, 74), dtype=np.uint8)
            cv2.rectangle(f, (0, 170), (319, 239), (85, 115, 78), -1)
            cv2.circle(f, (25 + 2 * i, 100 + int(23 * np.sin(i / 10))), 19, (20, 180, 250), -1)
            cv2.rectangle(f, (245, 30), (290, 65), (200, 90, 40), -1)
            cv2.putText(f, 'UJI VIDEO TPM', (15, 25), cv2.FONT_HERSHEY_SIMPLEX, .55, (255,255,255), 1, cv2.LINE_AA)
            cv2.putText(f, f'Frame {i+1:03d} | {i/15:.2f} s', (12, 224), cv2.FONT_HERSHEY_SIMPLEX, .5, (255,255,255), 1, cv2.LINE_AA)
            w.write(f)
        w.release()
        encode_mp4(raw, SRC)


def simpan_gambar(nama, frame):
    assert cv2.imwrite(str(OUT / nama), frame)


def main():
    buat_video()
    import hashlib
    original_hash = hashlib.sha256(SRC.read_bytes()).hexdigest()
    m = informasi(SRC)
    assert (m['lebar'], m['tinggi'], m['frame']) == (320, 240, 120)
    assert abs(m['fps'] - 15) < .01 and abs(m['durasi'] - 8) < .01
    rows = [('Input dan informasi', 'Lulus', '320x240, 15 FPS, 120 frame, 8 detik', 'video_asli.mp4')]
    frames = ekstraksi(SRC)
    assert len(frames) == 3 and len(set(i for i, f in frames)) == 3
    for i, f in frames:
        simpan_gambar(f'ekstraksi_frame_{i+1}.png', f)
    rows.append(('Ekstraksi frame', 'Lulus', 'Tiga frame berbeda: 1, 61, 120', 'ekstraksi_frame_*.png'))
    (OUT / 'informasi_video.json').write_text(json.dumps(m, indent=2), encoding='utf-8')
    a, b = ambil_frame(SRC, 20), ambil_frame(SRC, 21)
    d = beda_frame(a, b)
    assert np.any(d) and np.array_equal(d, np.abs(a.astype(int)-b.astype(int)).astype(np.uint8))
    simpan_gambar('difference_frame_21.png', a)
    simpan_gambar('difference_frame_22.png', b)
    simpan_gambar('difference_hasil.png', d)
    gray = proses_frame(a, 'Grayscale')
    assert np.array_equal(gray[:,:,0], gray[:,:,1]) and np.array_equal(gray[:,:,1], gray[:,:,2])
    bc = proses_frame(a, 'Brightness & Contrast', {'brightness':25,'contrast':1.2})
    assert bc.mean() > a.mean()
    simpan_gambar('grayscale_frame.png', gray)
    simpan_gambar('brightness_contrast_frame.png', bc)
    tests = [
      ('Grayscale','grayscale',{},(320,240,120)),
      ('Brightness & Contrast','brightness_contrast',{'brightness':25,'contrast':1.2},(320,240,120)),
      ('Frame Difference','frame_difference',{},(320,240,119)),
      ('Resize','resize',{'lebar':160,'tinggi':120},(160,120,120)),
      ('Rotasi','rotasi_90',{'sudut':90},(240,320,120)),
      ('Rotasi','rotasi_180',{'sudut':180},(320,240,120)),
      ('Rotasi','rotasi_270',{'sudut':270},(240,320,120)),
      ('Flip','flip_horizontal',{'arah':'Horizontal'},(320,240,120)),
      ('Flip','flip_vertikal',{'arah':'Vertikal'},(320,240,120)),
      ('Slicing','slicing',{'mulai':2,'selesai':5},(320,240,45)),
      ('Watermark','watermark',{'teks':'TPM A2','posisi':'Bawah kanan','ukuran':0.7},(320,240,120)),
      ('Salin video','salinan',{},(320,240,120)),
    ]
    for mode, name, p, target in tests:
        # Pengujian ulang menggunakan direktori sementara, lalu mengganti bukti uji lama.
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / (name + '.mp4')
            proses_video(SRC, dst, mode, p)
            out = informasi(dst)
            assert (out['lebar'],out['tinggi'],out['frame']) == target, (name,out,target)
            cap = cv2.VideoCapture(str(dst))
            count = 0
            while True:
                ok, f = cap.read()
                if not ok: break
                count += 1
            cap.release()
            assert count == target[2]
            if mode == 'Rotasi':
                k = {90:3,180:2,270:1}[p['sudut']]
                assert np.array_equal(proses_frame(a,mode,p), np.rot90(a,k))
            if mode == 'Flip':
                assert np.array_equal(proses_frame(a,mode,p), np.flip(a,axis=1 if p['arah']=='Horizontal' else 0))
            if mode == 'Watermark':
                mark = proses_frame(a,mode,p)
                assert np.any(mark[150:,160:] != a[150:,160:])
                assert np.array_equal(mark[:120],a[:120])
                simpan_gambar('watermark_frame.png', mark)
            if mode == 'Slicing':
                x = ambil_frame(dst,0).astype(float)
                y = ambil_frame(SRC,30).astype(float)
                assert np.abs(x-y).mean() < 8
            if mode == 'Grayscale':
                x = ambil_frame(dst,20).astype(int)
                assert np.abs(x[:,:,0]-x[:,:,2]).mean() < 4
            (OUT / dst.name).write_bytes(dst.read_bytes())
        rows.append((name,'Lulus',f'{target[0]}x{target[1]}, {count} frame terbaca, {out["durasi"]:.2f} detik',f'hasil/{name}.mp4'))
        print(name, 'LULUS')
    try:
        proses_video(SRC, SRC, 'Grayscale')
        raise AssertionError('File asli tidak boleh ditimpa')
    except ValueError:
        pass
    with tempfile.TemporaryDirectory() as tmp:
        for mode,p in [('Slicing',{'mulai':5,'selesai':2}),('Watermark',{'teks':' ','posisi':'Atas kiri','ukuran':1})]:
            try:
                proses_video(SRC,Path(tmp)/'invalid.mp4',mode,p)
                raise AssertionError('Parameter tidak valid diterima')
            except ValueError: pass
        invalid = Path(tmp)/'rusak.mp4'
        invalid.write_bytes(b'not a video')
        try:
            informasi(invalid)
            raise AssertionError('Video rusak diterima')
        except ValueError: pass
    assert original_hash == hashlib.sha256(SRC.read_bytes()).hexdigest()
    rows.append(('Validasi kesalahan dan keamanan file','Lulus','Video rusak, slicing terbalik, watermark kosong dan penimpaan file asli ditolak; hash input tidak berubah','-'))
    with (ROOT/'hasil_pengujian.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f); writer.writerow(['Fitur','Status','Hasil aktual','Bukti']); writer.writerows(rows)
    print('Semua pengujian fungsi lulus.')

if __name__ == '__main__': main()
