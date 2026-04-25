from transformers import pipeline

# ⚡ lighter + faster model
summarizer = pipeline("summarization", model="sshleifer/distilbart-cnn-12-6")


def clean_text(text):
    return text.replace("\n", " ").strip()


def summarize_text(text):
    text = clean_text(text)

    if len(text) < 100:
        return "⚠️ Not enough meaningful content"

    # chunking
    chunks = [text[i:i+800] for i in range(0, len(text), 800)]
    chunks = chunks[:5]  # ⚡ limit for speed

    summaries = []

    for chunk in chunks:
        result = summarizer(
            chunk,
            max_length=120,
            min_length=40,
            do_sample=False
        )
        summaries.append(result[0]["summary_text"])

    final_summary = " ".join(summaries)

    return "📌 " + final_summary