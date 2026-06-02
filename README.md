# Fruit May Cry: Low-Level Computer Vision

Mini-game interaktif berbasis OpenCV dan Python murni, dikembangkan untuk mendemonstrasikan penguasaan pemrosesan citra tingkat rendah (Low-Level Computer Vision). Proyek ini dibangun tanpa menggunakan game engine atau framework tingkat tinggi.

## Fitur Utama & Implementasi Teknis

Proyek ini mengimplementasikan manipulasi piksel dari awal (from scratch) menggunakan operasi vektorisasi NumPy:

* **Skin Color Masking (HSV):** Segmentasi warna kulit secara real-time yang diimplementasikan murni menggunakan boolean indexing NumPy, menggantikan fungsi konvensional `cv2.inRange`. Dilengkapi dengan UI Trackbar dinamis untuk kalibrasi pencahayaan ruangan.
* **Operasi Morfologi Manual:** Pembersihan noise (titik putih) dan penambalan lubang (holes) pada raw mask biner. Algoritma `Opening` dan `Closing` dibangun menggunakan teknik Array Shifting (Bitwise Operations) NumPy untuk efisiensi komputasi, tanpa `cv2.erode` atau `cv2.dilate`.
* **Manual Alpha Blending:** Integrasi sprite senjata transparan (.png) ke dalam frame kamera menggunakan kalkulasi matriks Alpha Channel secara manual, menggantikan `cv2.addWeighted`.
* **Gesture Recognition & Scoring:** Pengenalan gestur "Tebasan Cepat" (Slash) berbasis kalkulasi jarak Euclidean antar-frame, terintegrasi dengan sistem deteksi tabrakan (collision detection), sistem skor (score system), dan nyawa (lives/game over).

---

## Arsitektur & Pipeline Sistem

Sistem ini memproses setiap frame tangkapan kamera melalui beberapa tahapan berurutan (*pipeline*) untuk mencapai deteksi dan interaksi *real-time*:

1. **Image Acquisition & Pre-processing**
   Frame kamera ditangkap dan diflip secara horizontal (efek cermin). Ruang warna dikonversi dari BGR menjadi HSV untuk memisahkan informasi intensitas cahaya dari warna, membuat deteksi lebih kebal terhadap perubahan bayangan.

2. **Vectorized Color Segmentation**
   Pemisahan *channel* H, S, dan V dilakukan menggunakan *array slicing*. Pembuatan citra biner (*mask*) dihitung murni melalui *boolean logic* bersyarat dari nilai Trackbar yang diatur secara *real-time*.
   
3. **Manual Morphological Filtering**
   *Mask* mentah dibersihkan menggunakan fungsi morfologi manual:
   * **Opening:** Menghapus *noise* statis di latar belakang dengan urutan *Erosion* dilanjutkan *Dilation*.
   * **Closing:** Menutup celah/lubang pada area tangan yang terdeteksi dengan urutan *Dilation* dilanjutkan *Erosion*.

4. **Tracking & Gesture Analysis**
   Koordinat pusat objek (*centroid*) diekstrak dari rata-rata indeks piksel putih. Untuk mencegah lonjakan koordinat (*jitter*), diterapkan teknik penghalusan **Exponential Moving Average (EMA)**. Kecepatan tebasan dikalkulasi menggunakan rumus jarak Euclidean antara koordinat saat ini ($x_t, y_t$) dan frame sebelumnya ($x_{t-1}, y_{t-1}$):
   $$d = \sqrt{(x_t - x_{t-1})^2 + (y_t - y_{t-1})^2}$$

5. **Collision Detection & Alpha Blending**
   Jika jarak ($d$) melewati *threshold* kecepatan dan area *hitbox* senjata beririsan dengan *hitbox* target, kondisi "terpotong" terpenuhi. Aset visual digabungkan ke layar utama menggunakan rumus *Alpha Blending* secara matriks:
   $$C_{out} = C_{src} \cdot \alpha + C_{dst} \cdot (1 - \alpha)$$

---

## Cara Menjalankan Program

1. Pastikan Python dan library yang dibutuhkan sudah terinstal: `pip install opencv-python numpy`
2. Letakkan file `katana.png` dan `fruit.png` di direktori yang sama dengan skrip Python.
3. Jalankan skrip utama program (misal: `python main.py`).
4. Gunakan Trackbar untuk menyesuaikan deteksi warna dengan pencahayaan ruangan Anda hingga tangan terlihat sebagai siluet putih solid di jendela masking.
5. Ayunkan tangan untuk memotong target!

## 📸 Dokumentasi

* **Video Demonstrasi:** https://drive.google.com/file/d/1Ma-3lNhFVJ_woi0DaDdWsNp5CrxuYb9P/view?usp=sharing