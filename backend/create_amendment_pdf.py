from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

def create_pdf():
    c = canvas.Canvas("sample_amendment.pdf", pagesize=letter)
    c.setFont("Helvetica", 12)
    
    text_object = c.beginText(50, 750)
    
    lines = [
        "Ministry of Labour & Employment",
        "NOTIFICATION",
        "New Delhi, the 1st October, 2026",
        "",
        "G.S.R. 412(E).-In exercise of the powers conferred by section 112 of the",
        "Factories Act, 1948, the Central Government hereby makes the following",
        "rules further to amend the Factories Rules, namely:-",
        "",
        "1. (1) These rules may be called the Factories (Amendment) Rules, 2026.",
        "   (2) They shall come into force on the 1st day of November, 2026.",
        "",
        "2. In the Factories Rules, in rule 78, for the words 'fifty hours',",
        "   the words 'one hundred and twenty-five hours' shall be substituted.",
        "",
        "Furthermore, the employer shall mandatorily deploy automated digital",
        "logging for overtime attendance tracking to ensure compliance with this limit."
    ]
    
    for line in lines:
        text_object.textLine(line)
        
    c.drawText(text_object)
    c.save()

if __name__ == "__main__":
    create_pdf()
