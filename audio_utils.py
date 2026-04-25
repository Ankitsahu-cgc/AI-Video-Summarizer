import subprocess

def extract_audio(video_path, session_id):
    audio_path = f"temp/audio_{session_id}.wav"

    subprocess.run([
        "ffmpeg", "-y",
        "-i", video_path,
        "-t", "90",   # ⚡ shorter = faster
        "-ar", "16000",
        "-ac", "1",
        audio_path
    ])

    return audio_path