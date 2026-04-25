from faster_whisper import WhisperModel

# ⚡ FAST model
model = WhisperModel("tiny", compute_type="int8")

def speech_to_text_with_timestamps(audio_path):
    segments, _ = model.transcribe(audio_path, beam_size=5)

    text = ""
    timestamps = ""

    for seg in segments:
        clean = seg.text.strip()

        if len(clean) > 3:
            text += clean + " "
            timestamps += f"{round(seg.start,1)}s - {round(seg.end,1)}s: {clean}\n"

    return text, timestamps