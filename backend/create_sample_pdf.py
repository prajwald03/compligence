from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

def create_pdf():
    c = canvas.Canvas("sample_employee_handbook.pdf", pagesize=letter)
    c.setFont("Helvetica", 12)
    
    text_object = c.beginText(50, 750)
    
    lines = [
        "ACME Corp Employee Handbook",
        "",
        "Section 1: General Conduct",
        "Employees are expected to act professionally.",
        "",
        "Section 2: Working Hours and Overtime",
        "The standard working hours are 40 hours per week.",
        "Overtime is permitted up to a maximum of 50 hours per quarter.",
        "Employees must log their overtime in the manual ledger provided at the reception.",
        "",
        "Section 3: Environmental Policy",
        "We are committed to reducing paper waste."
    ]
    
    for line in lines:
        text_object.textLine(line)
        
    c.drawText(text_object)
    c.save()

if __name__ == "__main__":
    create_pdf()
