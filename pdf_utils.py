from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

def create_pdf(summary, quiz, session_id):
    file_path = f"output_{session_id}.pdf"

    doc = SimpleDocTemplate(file_path)
    styles = getSampleStyleSheet()

    content = []

    content.append(Paragraph("<b>Summary</b><br/>", styles["Normal"]))
    content.append(Paragraph(summary, styles["Normal"]))
    content.append(Spacer(1, 12))

    content.append(Paragraph("<b>Quiz</b><br/>", styles["Normal"]))
    content.append(Paragraph(quiz, styles["Normal"]))

    doc.build(content)

    return file_path