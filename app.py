import gradio as gr
import os
import time

from downloader import download_youtube
from audio_utils import extract_audio
from speech import speech_to_text_with_timestamps
from summarizer import summarize_text
from quiz import generate_quiz
from pdf_utils import create_pdf


def process(video, youtube_url, quiz_toggle, progress=gr.Progress()):
    try:
        progress(0, desc="🚀 Starting...")

        # ✅ unique session id (fix old output bug)
        session_id = str(int(time.time()))

        # Step 1: Get video
        if youtube_url:
            video_path = download_youtube(youtube_url, session_id)
        elif video:
            video_path = video
        else:
            return "❌ No video provided", "", "", None

        # Step 2: Extract audio
        progress(0.2, desc="🎧 Extracting audio...")
        audio_path = extract_audio(video_path, session_id)

        # Step 3: Transcription
        progress(0.4, desc="🧠 Transcribing...")
        text, timestamps = speech_to_text_with_timestamps(audio_path)

        if not text.strip():
            return "❌ No speech detected", "", "", None

        # ✅ NO truncation (fix accuracy)
        progress(0.6, desc="📄 Summarizing...")
        summary = summarize_text(text)

        # Step 4: Quiz
        quiz = ""
        if quiz_toggle:
            progress(0.75, desc="📝 Generating quiz...")
            quiz = generate_quiz(text)

        # Step 5: PDF
        progress(0.9, desc="📄 Creating PDF...")
        pdf = create_pdf(summary, quiz, session_id)

        progress(1.0, desc="✅ Done")

        return summary, quiz, timestamps, pdf

    except Exception as e:
        return f"Error: {str(e)}", "", "", None


with gr.Blocks(theme=gr.themes.Soft()) as app:

    gr.Markdown("# 🚀 AI Video Summarizer (FAST & IMPROVED)")
    gr.Markdown("⚡ Faster • 🧠 More Accurate • 🔥 Fixed Bugs")

    with gr.Row():
        video = gr.Video(label="Upload Video")
        youtube = gr.Textbox(label="YouTube URL")

    quiz_toggle = gr.Checkbox(label="Generate Quiz", value=True)
    btn = gr.Button("⚡ Process", variant="primary")

    with gr.Tabs():
        with gr.Tab("📄 Summary"):
            summary_out = gr.Textbox(lines=12)

        with gr.Tab("🧠 Quiz"):
            quiz_out = gr.Markdown()

        with gr.Tab("⏱️ Timestamps"):
            time_out = gr.Textbox(lines=12)

    pdf_out = gr.File(label="Download PDF")

    btn.click(
        process,
        inputs=[video, youtube, quiz_toggle],
        outputs=[summary_out, quiz_out, time_out, pdf_out]
    )

app.launch()