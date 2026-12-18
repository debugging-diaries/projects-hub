from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

def create_report(filename, overall):

    doc = SimpleDocTemplate(filename)
    styles = getSampleStyleSheet()

    elements = []

    elements.append(
        Paragraph(
            "AI Interview Report",
            styles["Heading1"]
        )
    )

    elements.append(
        Paragraph(
            f"Overall Score: {overall}%",
            styles["Normal"]
        )
    )

    doc.build(elements)