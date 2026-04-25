import yt_dlp
import os

def download_youtube(url, session_id):
    os.makedirs("temp", exist_ok=True)

    output_path = f"temp/video_{session_id}.%(ext)s"

    ydl_opts = {
        'format': 'worst[ext=mp4]',  # ⚡ faster
        'outtmpl': output_path
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        return ydl.prepare_filename(info)