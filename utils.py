"""
Modul Utilitas untuk Pengolahan Citra Digital (Digital Image Processing)
---------------------------------------------------------------------

Modul ini mengimplementasikan berbagai teknik pengolahan citra digital menggunakan
OpenCV dan NumPy. Mencakup fungsi-fungsi untuk:

1. Konversi Format Gambar
   - Konversi antara format PIL (RGB) dan OpenCV (BGR)
   
2. Analisis Kualitas Gambar
   - Pengukuran eksposur
   - Deteksi noise
   - Evaluasi ketajaman
   
3. Perbaikan Gambar
   - Koreksi eksposur
   - White balance (Gray World)
   - Reduksi noise
   - Penajaman gambar

Author: Your Name
Date: November 2025
"""

import cv2  # Library OpenCV untuk pengolahan citra
import numpy as np  # Library NumPy untuk operasi numerik
from PIL import Image  # Library Pillow untuk manipulasi gambar

def pil_to_bgr(pil_img):
    """
    Mengkonversi gambar dari format PIL (RGB) ke format OpenCV (BGR).
    
    OpenCV menggunakan format BGR (Blue-Green-Red), sedangkan
    PIL menggunakan format RGB (Red-Green-Blue). Fungsi ini
    melakukan konversi yang diperlukan.
    
    Args:
        pil_img: Object gambar PIL dalam mode RGB
        
    Returns:
        ndarray: Array NumPy berformat BGR untuk diproses OpenCV
    """
    return cv2.cvtColor(np.array(pil_img.convert("RGB")), cv2.COLOR_RGB2BGR)

def bgr_to_pil(bgr):
    """
    Mengkonversi gambar dari format OpenCV (BGR) ke format PIL (RGB).
    
    Kebalikan dari fungsi pil_to_bgr, mengkonversi array NumPy BGR
    menjadi objek gambar PIL untuk ditampilkan atau disimpan.
    
    Args:
        bgr: Array NumPy berformat BGR dari OpenCV
        
    Returns:
        Image: Object gambar PIL dalam mode RGB
    """
    return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))

def exposure_score(bgr):
    """
    Menghitung skor eksposur (pencahayaan) dari gambar.
    
    Metode:
    1. Konversi gambar ke grayscale
    2. Hitung rata-rata intensitas piksel
    3. Normalisasi ke range 0-1
    
    Interpretasi skor:
    - 0.0: Sangat gelap (underexposed)
    - 0.5: Eksposur ideal
    - 1.0: Sangat terang (overexposed)
    
    Args:
        bgr: Array NumPy berformat BGR
        
    Returns:
        float: Skor eksposur dalam range 0-1
    """
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    mean = float(np.mean(gray)) / 255.0
    return mean

def noise_score(bgr):
    """
    Mengestimasi tingkat noise dalam gambar.
    
    Metode:
    1. Konversi ke grayscale untuk analisis intensitas
    2. Terapkan Gaussian blur untuk memisahkan noise
    3. Hitung komponen frekuensi tinggi (high_freq = asli - blur)
    4. Rata-rata absolut dari high_freq menunjukkan tingkat noise
    
    Interpretasi skor:
    - 0.0: Noise minimal
    - 0.5: Noise sedang
    - 1.0: Noise tinggi
    
    Args:
        bgr: Array NumPy berformat BGR
        
    Returns:
        float: Skor noise dalam range 0-1
    """
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    blurred = cv2.GaussianBlur(gray, (3,3), 0)
    high_freq = gray - blurred
    score = np.mean(np.abs(high_freq)) / 255.0
    return float(np.clip(score * 5.0, 0.0, 1.0))

def sharpness_score(bgr):
    """
    Mengukur tingkat ketajaman gambar menggunakan operator Laplacian.
    
    Metode:
    1. Konversi ke grayscale
    2. Terapkan operator Laplacian untuk deteksi tepi
    3. Hitung variansi dari hasil Laplacian
    
    Operator Laplacian mendeteksi perubahan intensitas di semua arah,
    sehingga variansi yang tinggi menunjukkan banyak detail tajam.
    
    Interpretasi skor:
    - 0.0: Gambar sangat blur
    - 0.5: Ketajaman sedang
    - 1.0: Gambar sangat tajam
    
    Args:
        bgr: Array NumPy berformat BGR
        
    Returns:
        float: Skor ketajaman dalam range 0-1
    """
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    var = float(lap.var())
    return float(np.clip((var - 50) / 200.0, 0.0, 1.0))

def adjust_exposure(bgr, factor):
    """
    Menyesuaikan tingkat eksposur (kecerahan) gambar.
    
    Metode:
    1. Konversi ke float32 untuk presisi perhitungan
    2. Kalikan setiap piksel dengan faktor eksposur
    3. Clip nilai ke range valid (0-255)
    
    Args:
        bgr: Array NumPy berformat BGR
        factor: Float, faktor pengali eksposur
               > 1.0: Tingkatkan kecerahan
               < 1.0: Kurangi kecerahan
               = 1.0: Tidak ada perubahan
        
    Returns:
        ndarray: Gambar BGR dengan eksposur yang disesuaikan
    """
    img = bgr.astype(np.float32) * factor
    img = np.clip(img, 0, 255).astype(np.uint8)
    return img

def gray_world_wb(bgr):
    """
    Menerapkan white balance menggunakan algoritma Gray World.
    
    Teori Gray World:
    Mengasumsikan bahwa rata-rata warna dalam scene seharusnya abu-abu,
    yang berarti rata-rata komponen R, G, dan B seharusnya sama.
    
    Metode:
    1. Pisahkan channel BGR
    2. Hitung rata-rata masing-masing channel
    3. Hitung faktor skala untuk menyamakan rata-rata
    4. Terapkan faktor skala ke setiap channel
    
    Args:
        bgr: Array NumPy berformat BGR
        
    Returns:
        ndarray: Gambar BGR dengan white balance yang disesuaikan
    """
    b,g,r = cv2.split(bgr.astype(np.float32))
    mb = b.mean(); mg = g.mean(); mr = r.mean()
    m = (mb+mg+mr)/3.0
    kb, kg, kr = m/mb if mb>0 else 1.0, m/mg if mg>0 else 1.0, m/mr if mr>0 else 1.0
    b = np.clip(b * kb, 0, 255)
    g = np.clip(g * kg, 0, 255)
    r = np.clip(r * kr, 0, 255)
    return cv2.merge([b,g,r]).astype(np.uint8)

def denoise_fallback(bgr, h=10):
    """
    Mengurangi noise pada gambar menggunakan Non-Local Means Denoising.
    
    Metode Non-Local Means:
    - Mencari patch (area kecil) yang mirip di seluruh gambar
    - Menghitung rata-rata tertimbang dari patch yang mirip
    - Menghasilkan gambar dengan noise berkurang tapi detail terjaga
    
    Args:
        bgr: Array NumPy berformat BGR
        h: Float, parameter filter strength (10-20 typical)
           Nilai lebih tinggi = denoise lebih kuat, tapi bisa blur
        
    Returns:
        ndarray: Gambar BGR dengan noise berkurang
    """
    return cv2.fastNlMeansDenoisingColored(bgr, None, h, h, 7, 21)

def unsharp_mask(bgr, amount=0.5):
    """
    Mempertajam gambar menggunakan teknik Unsharp Masking.
    
    Teori Unsharp Masking:
    1. Buat versi blur dari gambar asli
    2. Kurangkan versi blur dari asli untuk dapat 'mask'
    3. Tambahkan mask yang telah diskala ke gambar asli
    
    Formula: sharpened = original + amount * (original - blurred)
    
    Args:
        bgr: Array NumPy berformat BGR
        amount: Float 0-1, intensitas penajaman
               0.0: Tidak ada penajaman
               1.0: Penajaman maksimal
        
    Returns:
        ndarray: Gambar BGR yang dipertajam
    """
    img = bgr.astype(np.float32)
    blurred = cv2.GaussianBlur(img, (0,0), 3)
    sharpened = img + amount * (img - blurred)
    return np.clip(sharpened, 0, 255).astype(np.uint8)

def recommend_params(bgr):
    """
    Menganalisis gambar dan merekomendasikan parameter perbaikan otomatis.
    
    Proses Analisis:
    1. Evaluasi eksposur, noise, dan ketajaman
    2. Tentukan parameter berdasarkan hasil analisis:
       - Faktor eksposur untuk koreksi kecerahan
       - Intensitas denoise berdasarkan tingkat noise
       - Tingkat penajaman yang sesuai
       - Kebutuhan white balance
    
    Logika Rekomendasi:
    - Eksposur: Sesuaikan ke target 0.5 (ideal)
    - Denoise: Lebih kuat jika noise tinggi
    - Sharpen: Lebih kuat jika noise rendah
    - WB: Aktif jika ada color cast signifikan
    
    Args:
        bgr: Array NumPy berformat BGR
        
    Returns:
        dict: Parameter-parameter yang direkomendasikan:
            - exposure: Float, faktor koreksi eksposur
            - denoise_h: Float, intensitas denoising
            - sharpen: Float, tingkat penajaman
            - wb: Boolean, perlu white balance atau tidak
            - reason: String, penjelasan singkat parameter
    """
    # Hitung skor-skor kualitas gambar
    esc = exposure_score(bgr)  # Eksposur
    nsc = noise_score(bgr)     # Noise
    ssc = sharpness_score(bgr) # Ketajaman
    
    params = {}
    
    # Tentukan faktor eksposur
    if esc < 0.45:  # Terlalu gelap
        params["exposure"] = 1.0 + (0.5 - esc) * 2.0
    elif esc > 0.75:  # Terlalu terang
        params["exposure"] = 1.0 - (esc - 0.7) * 1.5
    else:  # Eksposur sudah baik
        params["exposure"] = 1.0
    
    # Parameter lainnya
    params["denoise_h"] = float(np.clip(nsc * 20.0, 0.0, 30.0))
    params["sharpen"] = float(np.clip(0.4 + (0.5 - nsc), 0.0, 1.0))
    
    # Cek kebutuhan white balance
    params["wb"] = True if abs((bgr[:,:,2].mean()-bgr[:,:,0].mean())/255.0) > 0.05 else False
    
    # Ringkasan parameter
    params["reason"] = f"exp{params['exposure']:.2f} denoise{params['denoise_h']:.1f} sharpen{params['sharpen']:.2f} wb{params['wb']}"
    return params