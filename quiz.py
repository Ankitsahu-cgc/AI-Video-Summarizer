import random

def generate_quiz(text):
    sentences = text.split(".")
    sentences = [s.strip() for s in sentences if len(s) > 30]

    if len(sentences) < 2:
        return "⚠️ Not enough content for quiz"

    quiz = ""

    for i in range(min(3, len(sentences))):
        s = sentences[i]
        words = s.split()

        keyword = random.choice(words[2:-1])
        question = s.replace(keyword, "_____")

        options = list(set(words))
        random.shuffle(options)
        options = options[:4]

        if keyword not in options:
            options[0] = keyword

        quiz += f"\nQ{i+1}: {question}\n"
        for j, opt in enumerate(options):
            quiz += f"{chr(65+j)}) {opt}\n"

        quiz += f"Answer: {keyword}\n\n"

    return quiz