import cv2
import numpy as np
import random

def nothing(x):
    pass

# ==========================================
# 1. PIPELINE MORFOLOGI MANUAL (NUMPY ARRAY SHIFTING)
# ==========================================
def manual_erode(img):
    out = img.copy()
    out[:-1, :] &= img[1:, :]   # Geser atas
    out[1:, :] &= img[:-1, :]   # Geser bawah
    out[:, :-1] &= img[:, 1:]   # Geser kiri
    out[:, 1:] &= img[:, :-1]   # Geser kanan
    return out

def manual_dilate(img):
    out = img.copy()
    out[:-1, :] |= img[1:, :]
    out[1:, :] |= img[:-1, :]
    out[:, :-1] |= img[:, 1:]
    out[:, 1:] |= img[:, :-1]
    return out

def manual_opening(img, iterations=2):
    out = img.copy()
    for _ in range(iterations): out = manual_erode(out)
    for _ in range(iterations): out = manual_dilate(out)
    return out

def manual_closing(img, iterations=2):
    out = img.copy()
    for _ in range(iterations): out = manual_dilate(out)
    for _ in range(iterations): out = manual_erode(out)
    return out

# ==========================================
# 2. METODE ALPHA BLENDING MANUAL (NUMPY MATH)
# ==========================================
def manual_alpha_blending(bg, fg, x, y):
    h, w = fg.shape[:2]
    bg_h, bg_w = bg.shape[:2]

    # Batasi koordinat agar tidak crash di tepi layar
    y1 = max(0, y - h // 2)
    y2 = min(bg_h, y + h // 2)
    x1 = max(0, x - w // 2)
    x2 = min(bg_w, x + w // 2)

    fg_y1 = max(0, -(y - h // 2))
    fg_y2 = h - max(0, (y + h // 2) - bg_h)
    fg_x1 = max(0, -(x - w // 2))
    fg_x2 = w - max(0, (x + w // 2) - bg_w)

    fg_crop = fg[fg_y1:fg_y2, fg_x1:fg_x2]
    bg_crop = bg[y1:y2, x1:x2]

    if fg_crop.size == 0 or bg_crop.size == 0:
        return bg

    # Rumus: Cout = Csrc * alpha + Cdst * (1 - alpha)
    alpha = fg_crop[:, :, 3] / 255.0
    alpha = np.expand_dims(alpha, axis=2)
    fg_rgb = fg_crop[:, :, :3]

    blended = (fg_rgb * alpha) + (bg_crop * (1 - alpha))
    bg[y1:y2, x1:x2] = blended.astype(np.uint8)
    return bg

# ==========================================
# 3. MAIN GAME LOOP
# ==========================================
def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Kamera tidak aktif.")
        return

    # --- JENDELA KONTROL PARAMETER HSV ---
    cv2.namedWindow("Kontrol_Warna")
    cv2.createTrackbar("H_Min", "Kontrol_Warna", 0, 179, nothing)
    cv2.createTrackbar("H_Max", "Kontrol_Warna", 20, 179, nothing)
    cv2.createTrackbar("S_Min", "Kontrol_Warna", 40, 255, nothing)
    cv2.createTrackbar("S_Max", "Kontrol_Warna", 255, 255, nothing)
    cv2.createTrackbar("V_Min", "Kontrol_Warna", 60, 255, nothing)
    cv2.createTrackbar("V_Max", "Kontrol_Warna", 255, 255, nothing)

# --- LOAD ASSETS DENGAN SYSTEM PROTEKSI ---
    
    # Fungsi proteksi untuk memastikan gambar selalu memiliki 4 channel (BGRA)
    def ensure_alpha_channel(img):
        if img is not None and img.shape[2] == 3: # Jika gambar hanya BGR (3 channel)
            # Buat array NumPy berisi nilai 255 (solid) untuk channel Alpha
            alpha_channel = np.ones((img.shape[0], img.shape[1], 1), dtype=np.uint8) * 255
            # Gabungkan secara matriks menjadi 4 channel
            return np.concatenate((img, alpha_channel), axis=2)
        return img

    # Sprite 1: Katana Yamato
    weapon_sprite = cv2.imread('katana.png', cv2.IMREAD_UNCHANGED)
    weapon_sprite = ensure_alpha_channel(weapon_sprite)
    if weapon_sprite is None:
        weapon_sprite = np.zeros((160, 30, 4), dtype=np.uint8)
        weapon_sprite[:, :, 0] = 255; weapon_sprite[:, :, 3] = 255 
    else:
        weapon_sprite = cv2.resize(weapon_sprite, (100, 180))

    # Sprite 2: Buah Target
    fruit_size = 50
    fruit_sprite = cv2.imread('fruit.png', cv2.IMREAD_UNCHANGED)
    fruit_sprite = ensure_alpha_channel(fruit_sprite)
    if fruit_sprite is None:
        fruit_sprite = np.zeros((fruit_size, fruit_size, 4), dtype=np.uint8)
        fruit_sprite[:, :, 2] = 255; fruit_sprite[:, :, 3] = 255 
    else:
        fruit_sprite = cv2.resize(fruit_sprite, (fruit_size, fruit_size))

    # --- VARIABEL CORE GAMEPLAY ---
    score = 0
    lives = 3            # NYAWA AWAL
    game_over = False    # STATUS GAME
    
    fruit_x = random.randint(50, 500)
    fruit_y = -50
    fruit_speed = 7

    # Variabel Posisi & Smoothing (EMA)
    smooth_x, smooth_y = 0, 0
    prev_x, prev_y = 0, 0
    smoothing_factor = 0.75  # Keseimbangan kecepatan & kehalusan gerak
    is_slashing = False

    while True:
        ret, frame = cap.read()
        if not ret: break
        frame = cv2.flip(frame, 1)
        h_frame, w_frame = frame.shape[:2]

        # Membuat salinan frame untuk digambar (mencegah distorsi deteksi warna)
        display_frame = frame.copy()

        # ==========================================
        # GAME LOGIC: PERGERAKAN BUAH DROPPING
        # ==========================================
        if not game_over:
            fruit_y += fruit_speed
            if fruit_y > h_frame: # Buah lolos dari layar
                lives -= 1        # Nyawa berkurang!
                fruit_y = -50
                fruit_x = random.randint(50, w_frame - 50)
                
                # Cek apakah nyawa habis
                if lives <= 0:
                    game_over = True

        # Gambar Buah ke Display Window
        fruit_center_x = fruit_x + (fruit_size // 2)
        fruit_center_y = fruit_y + (fruit_size // 2)
        display_frame = manual_alpha_blending(display_frame, fruit_sprite, fruit_center_x, fruit_center_y)

        # ==========================================
        # COMPUTER VISION PIPELINE (MURNI PADA FRAME UTAMA)
        # ==========================================
        hsv_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        h, s, v = hsv_frame[:, :, 0], hsv_frame[:, :, 1], hsv_frame[:, :, 2]

        # Ambil nilai batas dari Trackbar secara real-time
        h_min = cv2.getTrackbarPos("H_Min", "Kontrol_Warna")
        h_max = cv2.getTrackbarPos("H_Max", "Kontrol_Warna")
        s_min = cv2.getTrackbarPos("S_Min", "Kontrol_Warna")
        s_max = cv2.getTrackbarPos("S_Max", "Kontrol_Warna")
        v_min = cv2.getTrackbarPos("V_Min", "Kontrol_Warna")
        v_max = cv2.getTrackbarPos("V_Max", "Kontrol_Warna")

        # Segmentasi Warna Kulit Manual NumPy
        final_boolean_mask = (h >= h_min) & (h <= h_max) & (s >= s_min) & (s <= s_max) & (v >= v_min) & (v <= v_max)
        mask_img = np.zeros_like(h, dtype=np.uint8)
        mask_img[final_boolean_mask] = 255

        # Bersihkan data biner dengan Morfologi Manual
        clean_mask = manual_opening(mask_img, iterations=2)
        clean_mask = manual_closing(clean_mask, iterations=2)

        # ==========================================
        # TRACKING, GESTURE, & COLLISION DETECTION
        # ==========================================
        y_indices, x_indices = np.where(clean_mask == 255)

        if len(y_indices) > 500:  # Validasi objek terdeteksi
            raw_center_x = int(np.mean(x_indices))
            raw_center_y = int(np.mean(y_indices))

            #Exponential Moving Average (EMA)
            if smooth_x == 0 and smooth_y == 0:
                smooth_x, smooth_y = raw_center_x, raw_center_y
            else:
                smooth_x = int((smooth_x * (1 - smoothing_factor)) + (raw_center_x * smoothing_factor))
                smooth_y = int((smooth_y * (1 - smoothing_factor)) + (raw_center_y * smoothing_factor))

            # KALKULASI GESTURE RECOGNITION (Kecepatan Tebasan)
            distance = np.sqrt((smooth_x - prev_x)**2 + (smooth_y - prev_y)**2)
            
            # Deteksi Gerakan Cepat / Slash
            if distance > 25:
                is_slashing = True
                # EFEK VISUAL: Neon Slash Trail (Glow effect)
                cv2.line(display_frame, (prev_x, prev_y), (smooth_x, smooth_y), (255, 255, 0), 8, cv2.LINE_AA)
                cv2.line(display_frame, (prev_x, prev_y), (smooth_x, smooth_y), (255, 255, 255), 3, cv2.LINE_AA)
                cv2.putText(display_frame, "SLASH!", (w_frame - 220, 40), cv2.FONT_HERSHEY_TRIPLEX, 0.7, (0, 255, 255), 2)
            else:
                is_slashing = False

            # Simpan data posisi frame ini untuk kalkulasi frame berikutnya
            prev_x, prev_y = smooth_x, smooth_y

            # LOGIKA HITBOX
            sword_hitbox_top = smooth_y - 130
            sword_hitbox_bottom = smooth_y + 30
            sword_hitbox_left = smooth_x - 40
            sword_hitbox_right = smooth_x + 90

            hit_x = (fruit_center_x > sword_hitbox_left) and (fruit_center_x < sword_hitbox_right)
            hit_y = (fruit_center_y > sword_hitbox_top) and (fruit_center_y < sword_hitbox_bottom)

            if is_slashing and hit_x and hit_y:
                score += 10
                # Efek flash putih saat terpotong
                display_frame[max(0, fruit_y):min(fruit_y+fruit_size, h_frame), max(0, fruit_x):min(fruit_x+fruit_size, w_frame)] = [255, 255, 255]
                # Reset buah ke atas
                fruit_y = -50
                fruit_x = random.randint(50, w_frame - 50)

            # Tempel Gambar Katana Yamato tepat di koordinat tangan yang dihaluskan
            display_frame = manual_alpha_blending(display_frame, weapon_sprite, smooth_x, smooth_y)

        # ==========================================
        # UI
        # ==========================================
        # Efek Kaca Transparan di Atas Layar 
        display_frame[0:60, :, :] = (display_frame[0:60, :, :] * 0.4).astype(np.uint8)
        cv2.line(display_frame, (0, 60), (w_frame, 60), (0, 255, 0), 1)

        # Render UI Skor
        cv2.putText(display_frame, f"SCORE: {score}", (22, 42), cv2.FONT_HERSHEY_TRIPLEX, 0.7, (0, 0, 0), 2, cv2.LINE_AA)
        cv2.putText(display_frame, f"SCORE: {score}", (20, 40), cv2.FONT_HERSHEY_TRIPLEX, 0.7, (0, 255, 0), 2, cv2.LINE_AA)
        
        # Render UI Nyawa (Lives) di pojok kanan atas
        cv2.putText(display_frame, f"LIVES: {lives}", (w_frame - 150, 42), cv2.FONT_HERSHEY_TRIPLEX, 0.7, (0, 0, 0), 2, cv2.LINE_AA)
        cv2.putText(display_frame, f"LIVES: {lives}", (w_frame - 152, 40), cv2.FONT_HERSHEY_TRIPLEX, 0.7, (0, 0, 255), 2, cv2.LINE_AA)

        # ==========================================
        # GAME OVER SCREEN
        # ==========================================
        if game_over:
            # Gelapkan seluruh layar murni dengan NumPy math
            display_frame = (display_frame * 0.4).astype(np.uint8)
            # Teks Merah Tengah Layar
            cv2.putText(display_frame, "GAME OVER", (w_frame//2 - 130, h_frame//2), cv2.FONT_HERSHEY_TRIPLEX, 1.5, (0, 0, 255), 3, cv2.LINE_AA)
            cv2.putText(display_frame, "Press 'R' to Restart", (w_frame//2 - 100, h_frame//2 + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)

        # ==========================================
        # OUTPUT JENDELA (I/O DASAR OPENCV)
        # ==========================================
        cv2.imshow('Fruit Ninja: Low Level CV', display_frame)
        cv2.imshow('Masking Kamera (Debugging)', clean_mask)

        # Kontrol Keyboard
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'): # Keluar
            break
        elif key == ord('r') and game_over: # Restart Game
            game_over = False
            lives = 3
            score = 0
            fruit_y = -50
            smooth_x, smooth_y = 0, 0 # Reset posisi pedang agar tidak mental

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()