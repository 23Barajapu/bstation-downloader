import queue
import threading
import json
import os
import yt_dlp
from flask import Flask, render_template, request, Response

app = Flask(__name__)

# Logger kustom untuk menangkap log dari yt-dlp dan membagikannya ke antrian (Queue)
class SSELogger:
    def __init__(self, q):
        self.q = q

    def debug(self, msg):
        # Saring pesan verbose yang tidak perlu
        msg_str = str(msg).strip()
        if msg_str:
            self.q.put({"type": "log", "message": msg_str})

    def warning(self, msg):
        msg_str = str(msg).strip()
        if msg_str:
            self.q.put({"type": "log", "message": f"[WARNING] {msg_str}"})

    def error(self, msg):
        msg_str = str(msg).strip()
        if msg_str:
            self.q.put({"type": "error", "message": msg_str})

# Hook kustom untuk memantau progres download secara real-time
def make_progress_hook(q):
    def progress_hook(d):
        if d['status'] == 'downloading':
            # 1. Hitung persentase secara presisi
            downloaded = d.get('downloaded_bytes', 0)
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            if total > 0:
                percent = round((downloaded / total) * 100, 1)
            else:
                percent_str = d.get('_percent_str', '0.0%').replace('%', '').strip()
                try:
                    percent = float(percent_str)
                except ValueError:
                    percent = 0.0
            
            # 2. Format kecepatan tarik (Speed) mentah
            speed_bytes = d.get('speed')
            if speed_bytes is not None:
                if speed_bytes > 1024 * 1024:
                    speed = f"{speed_bytes / (1024 * 1024):.2f} MB/s"
                elif speed_bytes > 1024:
                    speed = f"{speed_bytes / 1024:.2f} KB/s"
                else:
                    speed = f"{speed_bytes:.2f} B/s"
            else:
                speed_str = d.get('_speed_str', '')
                speed = speed_str.strip() if speed_str else 'Menghitung...'
            
            # 3. Format perkiraan waktu sisa (ETA) mentah
            eta_seconds = d.get('eta')
            if eta_seconds is not None:
                minutes = int(eta_seconds) // 60
                seconds = int(eta_seconds) % 60
                if minutes > 0:
                    eta = f"{minutes}m {seconds}s"
                else:
                    eta = f"{seconds}s"
            else:
                eta_str = d.get('_eta_str', '')
                eta = eta_str.strip() if eta_str else 'N/A'
            
            filename = os.path.basename(d.get('filename', ''))
            
            q.put({
                "type": "progress",
                "percent": percent,
                "speed": speed,
                "eta": eta,
                "filename": filename
            })
        elif d['status'] == 'finished':
            q.put({
                "type": "progress",
                "percent": 100.0,
                "status": "finished"
            })
    return progress_hook

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/stream')
def stream_download():
    video_url = request.args.get('url')
    if not video_url:
        return Response("data: " + json.dumps({"type": "error", "message": "URL tidak boleh kosong!"}) + "\n\n", mimetype="text/event-stream")

    def event_generator():
        q = queue.Queue()

        def start_download():
            output_folder = "Unduhan_Bstation"
            if not os.path.exists(output_folder):
                os.makedirs(output_folder)
            
            # Konfigurasi yt-dlp dengan logger kustom dan progress hook
            ydl_opts = {
                'format': 'bestvideo+bestaudio/best',
                'outtmpl': os.path.join(output_folder, '%(title)s.%(ext)s'),
                'nocheckcertificate': True,
                'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'logger': SSELogger(q),
                'progress_hooks': [make_progress_hook(q)],
            }

            try:
                q.put({"type": "status", "message": "Menghubungkan ke Bstation..."})
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([video_url])
                
                # Mengirimkan pesan sukses
                q.put({
                    "type": "success", 
                    "message": "Video berhasil didownload dan disimpan di folder 'Unduhan_Bstation'!"
                })
            except Exception as e:
                q.put({"type": "error", "message": str(e)})
            finally:
                # Menandakan bahwa proses selesai
                q.put({"type": "done"})

        # Menjalankan proses download di thread terpisah agar tidak memblokir Flask
        download_thread = threading.Thread(target=start_download)
        download_thread.start()

        # Dengarkan antrian (Queue) dan kirimkan datanya ke halaman web lewat SSE
        while True:
            try:
                # Batas waktu tunggu data baru 120 detik
                item = q.get(timeout=120.0)
                yield f"data: {json.dumps(item)}\n\n"
                
                if item.get("type") == "done":
                    break
            except queue.Empty:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Proses download timeout!'})}\n\n"
                break

    return Response(
        event_generator(),
        mimetype="text/event-stream",
        headers={
            'Cache-Control': 'no-cache',
            'Content-Type': 'text/event-stream',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )

@app.route('/open-folder')
def open_folder():
    folder_path = os.path.abspath("Unduhan_Bstation")
    if os.path.exists(folder_path):
        # Perintah khusus Windows untuk membuka file explorer
        os.startfile(folder_path)
        return {"status": "success"}
    return {"status": "error", "message": "Folder unduhan belum dibuat!"}, 404

if __name__ == '__main__':
    print("==================================================")
    print(" BSTATION HUNTER WEB SERVER BERJALAN!")
    print("==================================================")
    app.run(debug=True, port=5000)
