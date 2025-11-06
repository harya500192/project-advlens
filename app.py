"""
Aplikasi Web untuk Pengolahan Citra Digital dengan Streamlit
---------------------------------------------------------

Aplikasi ini mendemonstrasikan konsep-konsep penting dalam pengolahan citra digital:
1. Analisis Kualitas Gambar:
   - Pengukuran eksposur
   - Deteksi noise
   - Evaluasi ketajaman
   
2. Perbaikan Otomatis:
   - Koreksi eksposur
   - Reduksi noise dengan Non-Local Means
   - White balance dengan metode Gray World
   - Penajaman dengan Unsharp Masking
   
3. Preset Processing:
   - Quick: Perbaikan ringan untuk hasil cepat
   - Balanced: Penyeimbangan semua parameter
   - Detail: Fokus pada detail dan ketajaman

Aplikasi menggunakan Streamlit untuk UI dan memanfaatkan
fungsi-fungsi pengolahan citra dari modul utils.py
"""

import streamlit as st
from PIL import Image
import io, time
from utils import (
    pil_to_bgr, bgr_to_pil,
    exposure_score, noise_score, sharpness_score,
    recommend_params,
    adjust_exposure, denoise_fallback, gray_world_wb, unsharp_mask
)

st.set_page_config(layout="wide", page_title="ADVLens", initial_sidebar_state="collapsed")

# Konfigurasi tema gelap dan menghilangkan background putih
st.markdown("""
    <style>
        /* Mengatur warna background utama */
        .stApp {
            background-color: #0e1117;
        }
        
        /* Menghilangkan background putih dari containers */
        div.css-1kyxreq, div.css-1y4p8pa, div.css-ocqkz7, div.css-1v0mbdj {
            background-color: transparent !important;
        }
        
        /* Mengatur warna teks */
        h1, h2, h3, h4, h5, h6, .css-10trblm, .css-qrbaxs {
            color: white !important;
        }
        
        /* Mengatur tampilan expander */
        .streamlit-expanderHeader {
            background-color: #262730 !important;
            color: white !important;
        }
        
        /* Mengatur padding dan margin untuk layout yang lebih rapat */
        .css-ocqkz7 {
            margin-top: 0 !important;
        }
        
        .css-10trblm {
            margin-bottom: 0 !important;
        }
        
        /* Mengatur warna teks dalam expander */
        .streamlit-expanderContent {
            background-color: #262730 !important;
            color: white !important;
        }
    </style>
""", unsafe_allow_html=True)

st.title("Aplikasi-ADVLens — Auto Photo Fixer")
st.caption("Slogan: Perbaiki foto secara otomatis, cepat, dan tanpa ribet")

# Inisialisasi session state default
defaults = {
    "processed": False,
    "out_image": None,
    "last_params": None,
    "uploaded_file": None,
    "do_auto": False,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# Layout
left, right = st.columns([1, 2])

with left:
    with st.expander("Cara pakai singkat (klik untuk buka)"):
        st.write("1. Unggah gambar; 2. Pilih preset; 3. Klik Auto Fix; 4. Unduh hasil atau pilih preset lain untuk memproses ulang.")

    st.header("Input & Pengaturan")

    # Upload (jangan otomatis memicu do_auto)
    uploaded = st.file_uploader("Unggah gambar (jpg / png) atau seret ke sini", type=["jpg", "jpeg", "png"], accept_multiple_files=False)
    if uploaded is not None:
        # simpan file di session_state tapi jangan set do_auto di sini
        st.session_state["uploaded_file"] = uploaded
        try:
            Image.open(uploaded)
            st.success("Gambar berhasil diunggah ✅")
            try:
                uploaded.seek(0)
            except Exception:
                pass
            # pastikan processed=False karena ini upload baru
            st.session_state["processed"] = False
            st.session_state["out_image"] = None
            st.session_state["last_params"] = None
        except Exception:
            st.error("Gagal memuat file. Pastikan file gambar valid (jpg/png) ❌")
            st.session_state["uploaded_file"] = None

    st.markdown("### Pilih Preset Pemrosesan")
    preset = st.radio("", ["Quick", "Balanced", "Detail"], index=0, horizontal=True)
    
    st.markdown("#### Penjelasan Preset:")
    if preset == "Quick":
        st.markdown("""
        **Quick - Perbaikan Cepat & Ringan**
        - 🔄 Reduksi noise: Minimal (30% dari rekomendasi)
        - 🎨 Koreksi warna: Dasar
        - ✨ Penajaman: Ringan (70% dari normal)
        - ⚡ Waktu proses: Tercepat
        - 👥 Cocok untuk: Preview cepat, foto untuk media sosial
        """)
    elif preset == "Balanced":
        st.markdown("""
        **Balanced - Penyeimbangan Optimal**
        - 🔄 Reduksi noise: Moderat (sesuai rekomendasi)
        - 🎨 Koreksi warna: Menyeluruh
        - ✨ Penajaman: Standard (100%)
        - ⚡ Waktu proses: Medium
        - 👥 Cocok untuk: Penggunaan umum, foto dokumentasi
        """)
    else:
        st.markdown("""
        **Detail - Kualitas Maksimal**
        - 🔄 Reduksi noise: Agresif (140% dari rekomendasi)
        - 🎨 Koreksi warna: Presisi tinggi
        - ✨ Penajaman: Kuat (140% dari normal)
        - ⚡ Waktu proses: Paling lama
        - 👥 Cocok untuk: Foto profesional, cetak berkualitas tinggi
        """)

    st.markdown("---")
    # Tombol Auto Fix: hanya set trigger saat ditekan
    if st.button("Auto Fix (Satu Klik)"):
        # hanya set trigger jika ada file uploaded
        if st.session_state.get("uploaded_file", None) is not None:
            st.session_state["do_auto"] = True
        else:
            st.warning("Silakan unggah gambar terlebih dahulu sebelum menekan Auto Fix.")

    # Tombol reset: KOSONGKAN semua gambar (sebelum & sesudah) dan tetap tampilkan preview placeholder
    if st.button("Kembali ke Asli (Kosongkan Semua)"):
        st.session_state["uploaded_file"] = None
        st.session_state["out_image"] = None
        st.session_state["last_params"] = None
        st.session_state["processed"] = False
        st.session_state["do_auto"] = False
        st.success("Semua gambar dan hasil telah dikosongkan. UI kembali ke keadaan awal.")

with right:
    st.header("Preview")

    # Placeholder helper
    def placeholder_box(text="Preview kosong"):
        return f"<div style='height:360px; border:1px dashed #ddd; display:flex; align-items:center; justify-content:center; color:#777;'>{text}</div>"

    # sumber gambar persist
    src = st.session_state.get("uploaded_file", None)
    if src is None and uploaded is not None:
        # jika user baru saja mengupload, gunakan uploaded; (but upload handling sudah menyimpan ke session_state di atas)
        src = uploaded
        st.session_state["uploaded_file"] = uploaded

    # Hitung metrik jika ada sumber; jika tidak, tampilkan '-'
    eks_val = "-"
    noise_val = "-"
    sharp_val = "-"
    if src is not None:
        try:
            if hasattr(src, "read"):
                pil_metrics = Image.open(src).convert("RGB")
                try:
                    src.seek(0)
                except Exception:
                    pass
            else:
                pil_metrics = Image.open(src).convert("RGB")
            bgr_metrics = pil_to_bgr(pil_metrics)
            eks_val = f"{exposure_score(bgr_metrics):.2f}"
            noise_val = f"{noise_score(bgr_metrics):.2f}"
            sharp_val = f"{sharpness_score(bgr_metrics):.2f}"
        except Exception:
            eks_val = "Err"; noise_val = "Err"; sharp_val = "Err"

    # Metrik di atas gambar
    mcol1, mcol2, mcol3 = st.columns(3)
    mcol1.metric("Eksposur (sebelum)", eks_val)
    mcol2.metric("Noise (sebelum)", noise_val)
    mcol3.metric("Ketajaman (sebelum)", sharp_val)
    st.caption("Catatan: angka diambil dari foto sebelum diproses (akan '-' jika belum ada gambar).")

    # Tambahkan CSS untuk menghilangkan background putih
    st.markdown("""
        <style>
        .stApp {
            background-color: #0e1117;
        }
        .css-1kyxreq {
            background-color: transparent !important;
        }
        .css-1y4p8pa {
            max-width: 100% !important;
        }
        .css-1v0mbdj {
            width: 100% !important;
        }
        .css-ocqkz7 {
            margin-top: 0 !important;
        }
        .css-10trblm {
            margin-bottom: 0 !important;
            color: white !important;
        }
        </style>
    """, unsafe_allow_html=True)

    # preview split selalu ada
    col_before, col_after = st.columns(2)

    # Kasus: belum upload sama sekali -> tampilkan dua placeholder
    if src is None:
        with col_before:
            st.subheader("Sebelum")
            st.markdown(placeholder_box("Preview kosong"), unsafe_allow_html=True)
        with col_after:
            st.subheader("Sesudah")
            st.markdown(placeholder_box("Preview kosong"), unsafe_allow_html=True)
        st.info("Belum ada gambar terunggah. Silakan unggah gambar di panel kiri untuk memulai.")
        st.stop()

    # muat preview 'sebelum'
    try:
        if hasattr(src, "read"):
            pil = Image.open(src).convert("RGB")
            try:
                src.seek(0)
            except Exception:
                pass
        else:
            pil = Image.open(src).convert("RGB")
    except Exception:
        with col_before:
            st.subheader("Sebelum")
            st.markdown(placeholder_box("Gagal memuat preview"), unsafe_allow_html=True)
        with col_after:
            st.subheader("Sesudah")
            st.markdown(placeholder_box("Gagal memuat preview"), unsafe_allow_html=True)
        st.error("Gagal memuat gambar. Pastikan file valid.")
        st.stop()

    # Jika trigger do_auto diset, jalankan pemrosesan sekali lalu reset trigger
    if st.session_state.get("do_auto", False):
        # proteksi: pastikan ada pil di scope
        try:
            rec = recommend_params(pil_to_bgr(pil))
            preset_mul = {"Quick": 0.7, "Balanced": 1.0, "Detail": 1.4}.get(preset, 1.0)
            exposure = rec["exposure"]
            denoise_value = rec["denoise_h"] * preset_mul
            wb_use = rec["wb"]
            sharpen = min(rec["sharpen"] * preset_mul, 1.0)
            # safety tweak
            try:
                noise_float = float(noise_val) if noise_val not in ("-", "Err") else 0.0
            except Exception:
                noise_float = 0.0
            if preset == "Detail" and noise_float < 0.12:
                denoise_value *= 0.6

            with st.spinner("Memproses gambar..."):
                t0 = time.perf_counter()
                
                # Tampilkan proses preprocessing
                st.markdown("""
                <div style='text-align: center'>
                    <h2>Tahapan Preprocessing</h2>
                </div>
                """, unsafe_allow_html=True)
                
                # Container untuk hasil preprocessing
                with st.container():
                    # Baris pertama: Gambar Asli dan Noise Reduction
                    row1_col1, row1_col2 = st.columns(2)
                    
                    # Gambar awal
                    img = pil_to_bgr(pil)
                    with row1_col1:
                        st.markdown("<h3 style='text-align: center'>1. Gambar Asli</h3>", unsafe_allow_html=True)
                        st.image(bgr_to_pil(img), use_container_width=True)
                        st.markdown("""
                        <div style='background-color: #f0f2f6; padding: 10px; border-radius: 5px'>
                            <div style='font-weight: bold; margin-bottom: 5px; text-align: center'>📸 Gambar Input Original</div>
                            <hr style='margin: 5px 0'>
                            <div style='text-align: left; font-size: 0.9em'>
                            • Format: RGB (3 channel warna)<br>
                            • Resolusi: Original<br>
                            • Status: Belum diproses
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    # Denoise
                    if denoise_value and denoise_value > 0:
                        img = denoise_fallback(img, h=int(denoise_value))
                        with row1_col2:
                            st.markdown("<h3 style='text-align: center'>2. Hasil Reduksi Noise</h3>", unsafe_allow_html=True)
                            st.image(bgr_to_pil(img), use_container_width=True)
                            st.markdown(f"""
                            <div style='background-color: #f0f2f6; padding: 10px; border-radius: 5px'>
                                <div style='font-weight: bold; margin-bottom: 5px; text-align: center'>🔄 Reduksi Noise</div>
                                <hr style='margin: 5px 0'>
                                <div style='text-align: left; font-size: 0.9em'>
                                • Metode: Non-Local Means Denoising<br>
                                • Intensitas: {int(denoise_value)} (skala 0-30)<br>
                                • Efek: {'Kuat' if denoise_value > 20 else 'Sedang' if denoise_value > 10 else 'Ringan'} 
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                    
                    # Baris kedua: White Balance, Exposure, dan Sharpening
                    row2_col1, row2_col2, row2_col3 = st.columns(3)
                    
                    # White Balance
                    if wb_use:
                        img_before_wb = img.copy()
                        img = gray_world_wb(img)
                        with row2_col1:
                            st.markdown("<h3 style='text-align: center'>3. Penyeimbangan Warna</h3>", unsafe_allow_html=True)
                            st.image(bgr_to_pil(img), use_container_width=True)
                            r_diff = abs(img[:,:,2].mean() - img_before_wb[:,:,2].mean())
                            b_diff = abs(img[:,:,0].mean() - img_before_wb[:,:,0].mean())
                            st.markdown(f"""
                            <div style='background-color: #f0f2f6; padding: 10px; border-radius: 5px'>
                                <div style='font-weight: bold; margin-bottom: 5px; text-align: center'>🎨 Penyeimbangan Warna</div>
                                <hr style='margin: 5px 0'>
                                <div style='text-align: left; font-size: 0.9em'>
                                • Metode: Gray World White Balance<br>
                                • Koreksi Merah: {r_diff:.2f}<br>
                                • Koreksi Biru: {b_diff:.2f}<br>
                                • Status: {"Seimbang" if r_diff < 0.1 and b_diff < 0.1 else "Dikoreksi"}
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                    
                    # Exposure
                    img_before_exp = img.copy()
                    img = adjust_exposure(img, exposure)
                    with row2_col2:
                        st.markdown("<h3 style='text-align: center'>4. Koreksi Pencahayaan</h3>", unsafe_allow_html=True)
                        st.image(bgr_to_pil(img), use_container_width=True)
                        exp_type = "terang" if exposure > 1.0 else "gelap" if exposure < 1.0 else "normal"
                        st.markdown(f"""
                        <div style='background-color: #f0f2f6; padding: 10px; border-radius: 5px'>
                            <div style='font-weight: bold; margin-bottom: 5px; text-align: center'>☀️ Koreksi Pencahayaan</div>
                            <hr style='margin: 5px 0'>
                            <div style='text-align: left; font-size: 0.9em'>
                            • Faktor: {exposure:.2f}x<br>
                            • Perubahan: {abs(exposure-1.0)*100:.0f}%<br>
                            • Tipe: {exp_type.title()}kan<br>
                            • Status: {"Ideal" if 0.9 <= exposure <= 1.1 else "Dikoreksi"}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    # Sharpening
                    img = unsharp_mask(img, amount=float(sharpen))
                    with row2_col3:
                        st.markdown("<h3 style='text-align: center'>5. Hasil Penajaman</h3>", unsafe_allow_html=True)
                        st.image(bgr_to_pil(img), use_container_width=True)
                        st.markdown(f"""
                        <div style='background-color: #f0f2f6; padding: 10px; border-radius: 5px'>
                            <div style='font-weight: bold; margin-bottom: 5px; text-align: center'>✨ Hasil Penajaman</div>
                            <hr style='margin: 5px 0'>
                            <div style='text-align: left; font-size: 0.9em'>
                            • Metode: Unsharp Masking<br>
                            • Intensitas: {sharpen:.2f} (skala 0-1)<br>
                            • Peningkatan: {sharpen*100:.0f}% lebih tajam<br>
                            • Level: {'Kuat' if sharpen > 0.7 else 'Sedang' if sharpen > 0.4 else 'Ringan'}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                
                t1 = time.perf_counter()

            out_pil = bgr_to_pil(img)
            st.session_state["processed"] = True
            st.session_state["out_image"] = out_pil
            st.session_state["last_params"] = {
                "preset": preset,
                "exposure": exposure,
                "denoise_h": denoise_value,
                "wb": wb_use,
                "sharpen": sharpen,
                "time": t1 - t0
            }
            # reset trigger agar tidak memproses lagi
            st.session_state["do_auto"] = False
            st.success("Auto Fix selesai — hasil sudah ditampilkan ✅")
        except Exception as e:
            st.session_state["do_auto"] = False
            st.error("Terjadi kesalahan saat memproses gambar. Coba ulang atau unggah gambar lain.")
            print("Auto Fix error:", e)
            st.stop()

    # tampilkan preview sesuai status processed
    if not st.session_state["processed"]:
        with col_before:
            st.subheader("Sebelum")
            st.image(pil, use_container_width=True)
        with col_after:
            st.subheader("Sesudah")
            st.markdown(placeholder_box("Belum diproses"), unsafe_allow_html=True)
        st.info("Foto telah diunggah. Klik 'Auto Fix (Satu Klik)' untuk memproses.")
    else:
        with col_before:
            st.subheader("Sebelum")
            try:
                if hasattr(src, "read"):
                    src.seek(0)
                    img_before = Image.open(src).convert("RGB")
                else:
                    img_before = Image.open(src).convert("RGB")
                st.image(img_before, use_container_width=True)
            except Exception:
                st.markdown(placeholder_box("Gagal memuat preview"), unsafe_allow_html=True)

        with col_after:
            st.subheader(f"Sesudah — diproses dalam {st.session_state['last_params']['time']:.2f}s")
            if st.session_state["out_image"] is not None:
                st.image(st.session_state["out_image"], use_container_width=True)
            else:
                st.markdown(placeholder_box("Hasil kosong"), unsafe_allow_html=True)

        with st.expander("Detail Tahapan Preprocessing"):
            st.markdown("### 1. Gambar Input Original")
            st.write("""
            • Format: RGB (3 channel warna)
            • Resolusi: Original
            • Status: Input awal untuk preprocessing
            """)
            
            st.markdown("### 2. Reduksi Noise")
            if denoise_value and denoise_value > 0:
                st.write(f"""
                • Metode: Non-Local Means Denoising
                • Intensitas: {int(denoise_value)} (skala 0-30)
                • Efek: {'Kuat' if denoise_value > 20 else 'Sedang' if denoise_value > 10 else 'Ringan'}
                • Detail: Mengurangi noise sambil mempertahankan detail gambar
                """)
            else:
                st.write("Tahap ini dilewati - tidak diperlukan reduksi noise")
            
            st.markdown("### 3. Penyeimbangan Warna")
            if wb_use:
                st.write(f"""
                • Metode: Gray World White Balance
                • Koreksi Merah: {r_diff:.2f}
                • Koreksi Biru: {b_diff:.2f}
                • Status: {"Seimbang" if r_diff < 0.1 and b_diff < 0.1 else "Dikoreksi"}
                • Detail: Menyeimbangkan komponen warna untuk menghilangkan color cast
                """)
            else:
                st.write("Tahap ini dilewati - warna sudah seimbang")
            
            st.markdown("### 4. Koreksi Pencahayaan")
            st.write(f"""
            • Faktor: {exposure:.2f}x
            • Perubahan: {abs(exposure-1.0)*100:.0f}%
            • Tipe: {exp_type.title()}kan
            • Status: {"Ideal" if 0.9 <= exposure <= 1.1 else "Dikoreksi"}
            • Detail: Menyesuaikan tingkat kecerahan keseluruhan gambar
            """)
            
            st.markdown("### 5. Penajaman")
            st.write(f"""
            • Metode: Unsharp Masking
            • Intensitas: {sharpen:.2f} (skala 0-1)
            • Peningkatan: {sharpen*100:.0f}% lebih tajam
            • Level: {'Kuat' if sharpen > 0.7 else 'Sedang' if sharpen > 0.4 else 'Ringan'}
            • Detail: Meningkatkan ketajaman dan detail gambar
            """)

        with st.expander("Ringkasan Parameter"):
            p = st.session_state["last_params"]
            if p:
                st.write(f"- Preset: **{p['preset']}**")
                st.write(f"- Exposure diterapkan: **{p['exposure']:.2f}**")
                st.write(f"- Intensitas denoise (h): **{int(p['denoise_h'])}**")
                st.write(f"- Tingkat penajaman: **{p['sharpen']:.2f}**")
                st.write(f"- Koreksi warna otomatis: **{'Ya' if p['wb'] else 'Tidak'}**")

        if st.session_state["out_image"] is not None:
            buf = io.BytesIO()
            st.session_state["out_image"].save(buf, format="JPEG")
            st.download_button("Unduh Hasil", data=buf.getvalue(), file_name="advlens_edited.jpg", help="Klik untuk menyimpan hasil")