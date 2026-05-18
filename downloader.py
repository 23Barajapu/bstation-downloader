import yt_dlp
import os

def download_bstation_video(video_url, output_folder="Unduhan_Bstation"):
    # Membuat folder penyimpanan jika belum ada
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
        
    # Konfigurasi yt-dlp
    ydl_opts = {
        # Mengunduh kualitas video dan audio terbaik lalu menggabungkannya
        'format': 'bestvideo+bestaudio/best',
        # Format penamaan file: Judul_Video.Ekstensi
        'outtmpl': os.path.join(output_folder, '%(title)s.%(ext)s'),
        # Mengabaikan error enkripsi/sertifikat jika ada
        'nocheckcertificate': True,
        # Menambahkan user-agent agar tidak diblokir oleh server
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }

    try:
        print("\n[Info] Menghubungkan ke Bstation...")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Mengunduh video
            ydl.download([video_url])
        print(f"\n[Sukses] Video berhasil didownload dan disimpan di folder: '{output_folder}'")
        
    except Exception as e:
        print(f"\n[Error] Terjadi kesalahan saat mendownload: {e}")

if __name__ == "__main__":
    print("BERHASIL MASUK KE DOWNLOADEER BSTATION")
    url_input = input("Masukkan URL video Bstation : ").strip()
    
    if url_input:
        download_bstation_video(url_input)
    else:
        print("[Gagal] URL tidak boleh kosong.")