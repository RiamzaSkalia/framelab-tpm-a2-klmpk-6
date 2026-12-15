"""FrameLab — studio video Streamlit."""
from html import escape
from math import gcd
from pathlib import Path
import tempfile
import uuid

import cv2
import streamlit as st

from processing import informasi, ambil_frame, ekstraksi, beda_frame, proses_frame, proses_video

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "hasil_pengolahan"
st.set_page_config(page_title="FrameLab | Studio video", page_icon="🎞️", layout="wide",
                   initial_sidebar_state="auto")
st.markdown(f"<style>{(ROOT / 'studio.css').read_text(encoding='utf-8-sig')}</style>",
            unsafe_allow_html=True)
NAV = {
    "Studio": {"Beranda": "home", "Informasi video": "info"},
    "Analisis": {"Ekstraksi frame": "photo_library", "Perbandingan frame": "difference"},
    "Pengolahan": {"Skala abu-abu": "tonality", "Kecerahan & kontras": "tune",
                   "Transformasi": "aspect_ratio", "Potong video": "content_cut",
                   "Tanda air": "branding_watermark"},
    "Lainnya": {"Riwayat": "history", "Panduan": "help_outline"},
}
MODES = {"Skala abu-abu": "Grayscale", "Kecerahan & kontras": "Brightness & Contrast",
         "Perbandingan frame": "Frame Difference", "Potong video": "Slicing",
         "Tanda air": "Watermark"}
TRANSFORM = {"Ubah ukuran": "Resize", "Rotasi": "Rotasi", "Balik video": "Flip"}
s = st.session_state
s.setdefault("page", "Beranda")
s.setdefault("source", None)
s.setdefault("history", [])
s.setdefault("revision", 0)
if "temp" not in s:
    s.temp = tempfile.TemporaryDirectory(prefix="framelab_")


def reset():
    # Widget baru memulihkan nilai awal tanpa mengubah sumber video.
    s.revision += 1
    s.pop("result", None)


def go(page):
    if s.page != page:
        reset()
    s.page = page


def link(label, page, icon, primary=False):
    st.button(label, icon=f":material/{icon}:", on_click=go, args=(page,),
              type="primary" if primary else "secondary", use_container_width=True)


def frame_image(frame, label):
    st.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), caption=label, use_container_width=True)


def png(frame, name, label):
    ok, data = cv2.imencode(".png", frame)
    if ok:
        st.download_button(label, data.tobytes(), name, "image/png", key=name,
                           icon=":material/download:")


def history(limit=None):
    if not s.history:
        st.info("Belum ada hasil di sesi ini. Video yang selesai diproses akan muncul di sini.")
        return
    for entry in s.history[:limit]:
        path, title, duration, name = entry
        with st.container(border=True):
            a, b, c = st.columns([3, 2, 1.5], vertical_alignment="center")
            a.text(name)
            b.caption(f"{title} · {duration:.2f} detik")
            if path.is_file():
                with c:
                    if st.button("Buka hasil", key=f"open_{path.stem}", use_container_width=True):
                        s.selected = path
                if s.get("selected") == path:
                    st.video(str(path))
                    st.download_button("Unduh MP4", path.read_bytes(), path.name, "video/mp4",
                                       key=f"dl_{path.stem}", icon=":material/download:")
            else:
                c.warning("File tidak tersedia")


def home():
    with st.container(key="upload", border=True):
        st.markdown("""<div class="hero"><div class="film"><i></i><b>▶</b><i></i></div>
        <h2>Pilih video untuk mulai</h2>
        <p>Seret file ke area unggah atau pilih dari perangkat.</p></div>""", unsafe_allow_html=True)
        file = st.file_uploader("Unggah MP4, maksimal 100 MB", type=["mp4"],
                                label_visibility="collapsed", key=f"file_{s.revision}")
        example = st.button("Coba video contoh", icon=":material/play_circle:",
                            use_container_width=True)
        if file is not None or example:
            try:
                if example:
                    path = ROOT / "pengujian" / "video_asli.mp4"
                    name = path.name
                else:
                    path = Path(s.temp.name) / f"{uuid.uuid4().hex}.mp4"
                    path.write_bytes(file.getbuffer())
                    name = file.name
                meta = informasi(path)
                ambil_frame(path, 0)
                if s.source and s.source[0].parent == Path(s.temp.name):
                    s.source[0].unlink(missing_ok=True)
                s.source = (path, name, meta)
                if s.page == "Beranda":
                    go("Informasi video")
                else:
                    reset()
                st.rerun()
            except (OSError, ValueError, cv2.error) as err:
                st.error(f"Video tidak dapat dibuka. Coba MP4 lain. {err}")
    st.markdown("""<div class="steps"><span>Unggah video</span><span>Pilih alat</span>
        <span>Atur pratinjau</span><span>Proses & unduh</span></div>""", unsafe_allow_html=True)
    if s.history:
        st.subheader("Hasil terbaru")
        history(2)


def guide():
    for title, detail in [
        ("1. Pilih video", "Buka Beranda dan unggah MP4 hingga 100 MB atau gunakan video contoh. Ganti video dari Beranda kapan saja."),
        ("2. Periksa dan bandingkan frame", "Informasi video menampilkan resolusi, FPS, durasi, dan jumlah frame. Ekstraksi menghasilkan tiga gambar PNG. Perbandingan menampilkan perubahan piksel antara dua frame berurutan."),
        ("3. Atur tampilan", "Pilih skala abu-abu atau sesuaikan kecerahan dan kontras. Geser nomor frame untuk memeriksa hasil. Atur ulang mengembalikan nilai awal."),
        ("4. Ubah bentuk, potong, atau beri tanda air", "Transformasi mencakup ukuran, rotasi, dan pembalikan. Untuk memotong, tentukan awal dan akhir dalam detik. Untuk tanda air, isi teks, ukuran, dan posisi."),
        ("5. Simpan hasil", "Proses & simpan membuat MP4 baru tanpa audio di folder hasil_pengolahan. Unduh langsung atau buka Riwayat selama sesi ini. Untuk menggabungkan efek, unggah kembali hasilnya.")]:
        with st.expander(title, expanded=title.startswith("1.")):
            st.write(detail)


def info():
    w, h = m["lebar"], m["tinggi"]
    values = [("Resolusi", f"{w} × {h}"), ("Durasi", f"{m['durasi']:.2f} dtk"),
              ("FPS", f"{m['fps']:.2f}"), ("Jumlah frame", str(n))]
    st.markdown('<div class="stats">' + "".join(
        f"<div>{k}<strong>{v}</strong></div>" for k, v in values) + "</div>", unsafe_allow_html=True)
    left, right = st.columns([2.2, 1])
    with left:
        st.video(str(src))
        with st.expander("Video tidak tampil? Lihat frame pertama"):
            frame_image(ambil_frame(src, 0), "Frame pertama")
    with right, st.container(border=True):
        st.subheader("Detail video")
        ratio = gcd(w, h)
        st.text(nama)
        st.caption(f"MP4  ·  {src.stat().st_size / 1048576:.2f} MB  ·  {w//ratio}:{h//ratio}")
        link("Ekstrak frame", "Ekstraksi frame", "photo_library", True)
        link("Atur kecerahan", "Kecerahan & kontras", "tune")
        link("Ganti video", "Beranda", "swap_horiz")


def extract():
    frames = ekstraksi(src)
    st.caption("Tiga frame awal, tengah, dan akhir dipilih otomatis. Ubah nomornya untuk memilih gambar lain.")
    with st.container(key="preview"):
        for j, (col, (idx, default)) in enumerate(zip(st.columns(3), frames)):
            with col:
                pos = st.number_input(f"Frame {j+1} · nomor", 1, n, idx+1, key=f"extract_{j}_{s.revision}") - 1
                frame = default if pos == idx else ambil_frame(src, pos)
                frame_image(frame, f"Frame {pos+1} · {pos / fps:.2f} detik")
                png(frame, f"pilihan_{j+1}_frame_{pos+1}.png", "Unduh PNG")
    st.button("Atur ulang", icon=":material/restart_alt:", on_click=reset)


def settings(mode):
    uid = f"{mode}_{s.revision}"
    p = {}
    if mode == "Brightness & Contrast":
        p["brightness"] = st.slider("Kecerahan", -100, 100, 0, key=uid+"_0")
        p["contrast"] = st.slider("Kontras", 0.5, 2.0, 1.0, 0.1, key=uid+"_1")
    elif mode == "Resize":
        size = st.selectbox("Ukuran hasil", ["50%", "75%", "100%", "640 × 360", "1280 × 720"], key=uid+"_2")
        if "%" in size:
            scale = int(size[:-1]) / 100
            for dim in ("lebar", "tinggi"):
                p[dim] = max(2, round(m[dim] * scale / 2) * 2)
        else:
            p["lebar"], p["tinggi"] = map(int, size.split(" × "))
        st.caption(f"Hasil {p['lebar']} × {p['tinggi']} px")
    elif mode == "Rotasi":
        p["sudut"] = st.radio("Searah jarum jam", [90, 180, 270], format_func=lambda v: f"{v}°", horizontal=True, key=uid+"_3")
    elif mode == "Flip":
        p["arah"] = st.radio("Arah pembalikan", ["Horizontal", "Vertikal"], key=uid+"_4")
    elif mode == "Slicing":
        for k, label, value in (("mulai", "Mulai", 0.0), ("selesai", "Selesai", m["durasi"])):
            p[k] = st.number_input(f"{label} (detik)", 0.0, m["durasi"], value, 0.1, format="%.3f", key=uid+k)
        count = round(p["selesai"] * fps) - round(p["mulai"] * fps)
        if count < 1:
            st.error("Pilih waktu akhir setelah waktu mulai dengan jarak minimal satu frame.")
            return None
        st.caption(f"Durasi hasil {count/fps:.2f} detik")
    elif mode == "Watermark":
        p["teks"] = st.text_input("Teks tanda air", "FrameLab", max_chars=80, key=uid+"_5")
        p["ukuran"] = st.slider("Ukuran teks", 0.4, 3.0, 0.5, 0.1, key=uid+"_6")
        positions = {"Atas kiri": "↖", "Atas kanan": "↗", "Tengah": "⊙",
                     "Bawah kiri": "↙", "Bawah kanan": "↘"}
        with st.container(key="positions"):
            p["posisi"] = st.radio("Posisi tanda air", list(positions), index=4,
                                   format_func=lambda x: f"{positions[x]} {x}", key=uid+"_7")
        if not p["teks"].strip():
            st.error("Masukkan teks untuk tanda air.")
            return None
    elif mode == "Frame Difference":
        st.write("Area terang menunjukkan perubahan antara dua frame berurutan.")
    else:
        st.write("Ubah seluruh video menjadi skala abu-abu dengan mempertahankan tingkat terang tiap piksel.")
    return p


def compare(mode, p):
    diff = mode == "Frame Difference"
    maximum = n - int(diff)
    if maximum < 1:
        raise ValueError("Perbandingan memerlukan minimal dua frame.")
    control = st.container(key="preview")
    if mode == "Slicing":
        first = round(p["mulai"] * fps)
        last = round(p["selesai"] * fps) - 1
        with control:
            for col, idx, label in zip(st.columns(2), (first, last), ("Awal", "Akhir")):
                with col:
                    frame_image(ambil_frame(src, idx), f"{label} · {idx/fps:.2f} dtk")
        st.video(str(src), start_time=p["mulai"], end_time=p["selesai"])
        return
    title = "Frame pertama" if diff else "Frame pratinjau"
    idx = (st.slider(title, 1, maximum, 1 if diff else max(1, n//2),
                     key=f"idx_{mode}_{s.revision}") - 1 if maximum > 1 else 0)
    original = ambil_frame(src, idx)
    if diff:
        second = ambil_frame(src, idx+1)
        result = beda_frame(original, second)
        images = [(original, f"Frame {idx+1}"), (second, f"Frame {idx+2}"), (result, "Selisih")]
    else:
        result = proses_frame(original, mode, p)
        images = [(original, "Sebelum"), (result, "Sesudah")]
    with control:
        for col, (frame, label) in zip(st.columns(len(images)), images):
            with col:
                frame_image(frame, label)
    png(result, f"{mode.replace(' ', '_')}_{idx+1}.png", "Unduh frame PNG")


def editor():
    title = s.page
    if title == "Transformasi":
        with st.container(key="transform"):
            title = st.radio("Jenis transformasi", list(TRANSFORM), horizontal=True,
                             label_visibility="collapsed")
        mode = TRANSFORM[title]
    else:
        mode = MODES[title]
    with st.container(key="workspace"):
        left, right = st.columns([2.35, 1])
        with right, st.container(border=True, key="settings"):
            st.subheader("Pengaturan")
            p = settings(mode)
            st.button("Atur ulang", icon=":material/restart_alt:", on_click=reset, use_container_width=True)
            action = st.container()
            st.caption("Hasil disimpan sebagai MP4 baru tanpa audio.")
        with left, st.container(border=True, key="viewer"):
            st.subheader("Pratinjau")
            if p is None:
                frame_image(ambil_frame(src, 0), "Video asli")
                return
            compare(mode, p)
    sig = (src, mode, tuple(sorted(p.items())))
    if action.button("Proses & simpan", icon=":material/movie:", type="primary", use_container_width=True):
        s.pop("result", None)
        OUTPUT.mkdir(exist_ok=True)
        slug = {"Brightness & Contrast": "brightness_contrast", "Frame Difference": "frame_difference"}.get(mode, mode.lower())
        path = OUTPUT / f"{slug}_{uuid.uuid4().hex[:10]}.mp4"
        bar = st.progress(0.0, text="Menyiapkan video…")
        try:
            proses_video(src, path, mode, p, lambda x: bar.progress(min(1.0, x), text="Mengolah video…"))
            out = informasi(path)
            s.result = (sig, path)
            s.history.insert(0, (path, title, out["durasi"], nama))
        finally:
            bar.empty()
    if s.get("result") and s.result[0] == sig and s.result[1].exists():
        path = s.result[1]
        st.success(f"Video tersimpan di hasil_pengolahan/{path.name}")
        st.download_button("Unduh hasil MP4", path.read_bytes(), f"{Path(nama).stem}_{path.name}",
                           "video/mp4", icon=":material/download:")
        for col, file, label in zip(st.columns(2), (src, path), ("Video asli", "Video hasil")):
            with col:
                st.write(label)
                st.video(str(file))


with st.sidebar:
    st.markdown('<div class="brand"><span>▶</span>FrameLab</div>', unsafe_allow_html=True)
    for section, items in NAV.items():
        st.markdown(f'<div class="group">{section}</div>', unsafe_allow_html=True)
        for page, icon in items.items():
            link(page, page, icon, page == s.page)

badge = ""
if s.source:
    src, nama, m = s.source
    n, fps = m["frame"], m["fps"]
    badge = f'<span class="status">● &nbsp;{escape(nama)}</span>'
st.markdown(f'<div class="heading"><h1>{escape(s.page)}</h1>{badge}</div>', unsafe_allow_html=True)

try:
    if s.page == "Panduan":
        guide()
    elif s.page == "Riwayat":
        st.caption("Video yang diproses dalam sesi ini. File tetap tersedia di folder hasil_pengolahan.")
        history()
    elif s.page == "Beranda" or not s.source:
        if s.page != "Beranda":
            st.info("Pilih video untuk menggunakan alat ini.")
        elif s.source:
            link("Kembali ke video aktif", "Informasi video", "arrow_forward")
        home()
    elif s.page == "Informasi video":
        info()
    else:
        st.caption(f"{m['lebar']} × {m['tinggi']} px   ·   {fps:.2f} FPS   ·   {n} frame   ·   {m['durasi']:.2f} detik")
        if s.page == "Ekstraksi frame":
            extract()
        else:
            editor()
except Exception as err:
    st.error(f"Proses gagal. Periksa video atau pengaturan, lalu coba lagi. {err}")
