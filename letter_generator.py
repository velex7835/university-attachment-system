import os
import io
import qrcode
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

class LetterCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(LetterCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations()
            super(LetterCanvas, self).showPage()
        super(LetterCanvas, self).save()

    def draw_page_decorations(self):
        self.saveState()
        # Letter Outer Border & Security Accent
        self.setStrokeColor(colors.HexColor('#0F172A'))
        self.setLineWidth(3)
        self.rect(0.3 * inch, 0.3 * inch, 7.9 * inch, 10.4 * inch)
        
        self.setStrokeColor(colors.HexColor('#2563EB'))
        self.setLineWidth(1)
        self.rect(0.38 * inch, 0.38 * inch, 7.74 * inch, 10.24 * inch)

        # Footer
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor('#64748B'))
        self.drawCentredString(4.25 * inch, 0.55 * inch, "CAPSTONE NATIONAL UNIVERSITY • OFFICE OF INDUSTRIAL ATTACHMENT & FIELD PLACEMENTS")
        self.drawCentredString(4.25 * inch, 0.42 * inch, "Official Institutional Recommendation Document • Cryptographically Verified")
        self.restoreState()


def generate_letter_qr(verification_url):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=8,
        border=2,
    )
    qr.add_data(verification_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#1E3A8A", back_color="#FFFFFF")
    img_buffer = io.BytesIO()
    img.save(img_buffer, format='PNG')
    img_buffer.seek(0)
    return img_buffer


def create_attachment_intro_letter_pdf(student_data, placement_data, verification_base_url="http://127.0.0.1:5001"):
    pdf_buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        pdf_buffer,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch
    )

    styles = getSampleStyleSheet()

    header_style = ParagraphStyle(
        'HeaderTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        alignment=1,
        textColor=colors.HexColor('#1E3A8A') # Royal Blue
    )

    sub_header_style = ParagraphStyle(
        'HeaderSub',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        alignment=1,
        textColor=colors.HexColor('#2563EB')
    )

    ref_style = ParagraphStyle(
        'RefStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        textColor=colors.HexColor('#475569')
    )

    subject_style = ParagraphStyle(
        'SubjStyle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        alignment=0,
        textColor=colors.HexColor('#0F172A')
    )

    body_style = ParagraphStyle(
        'BodyStyle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10.5,
        leading=16,
        textColor=colors.HexColor('#334155')
    )

    meta_label = ParagraphStyle('MetaLabel', fontName='Helvetica-Bold', fontSize=9.5, textColor=colors.HexColor('#334155'))
    meta_val = ParagraphStyle('MetaVal', fontName='Helvetica', fontSize=9.5, textColor=colors.HexColor('#0F172A'))

    story = []

    # Header & Crest
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph("CAPSTONE NATIONAL UNIVERSITY", header_style))
    story.append(Spacer(1, 3))
    story.append(Paragraph("DIRECTORATE OF INDUSTRIAL ATTACHMENTS & CAREER PLACEMENTS", sub_header_style))
    story.append(Paragraph("P.O. Box 90200 - 00100 Nairobi, Kenya | Email: attachments@university.ac.ke", ParagraphStyle('SubSub', fontName='Helvetica', fontSize=8.5, alignment=1, textColor=colors.HexColor('#64748B'))))
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#2563EB'), spaceBefore=5, spaceAfter=12))

    # Reference Row
    ref_table_data = [
        [
            Paragraph(f"<b>Our Ref:</b> {placement_data['letter_ref_no']}", ref_style),
            Paragraph(f"<b>Date:</b> {placement_data['start_date']}", ParagraphStyle('RightDate', parent=ref_style, alignment=2))
        ]
    ]
    ref_table = Table(ref_table_data, colWidths=[3.6*inch, 3.6*inch])
    ref_table.setStyle(TableStyle([('PADDING', (0,0), (-1,-1), 0)]))
    story.append(ref_table)
    story.append(Spacer(1, 14))

    # Address block
    address_text = (
        f"<b>To:</b> The Human Resources / Field Manager<br/>"
        f"<b>Company / Organization:</b> {placement_data['company_name']}<br/>"
        f"<b>Location / Address:</b> {placement_data['company_address']}, {placement_data['city']}, Kenya<br/>"
        f"<b>Attention:</b> {placement_data['supervisor_name']} ({placement_data['supervisor_title'] or 'Field Supervisor'})"
    )
    story.append(Paragraph(address_text, body_style))
    story.append(Spacer(1, 14))

    # Subject Line
    story.append(Paragraph(f"<u>SUBJECT: RECOMMENDATION FOR INDUSTRIAL ATTACHMENT PLACEMENT</u>", subject_style))
    story.append(Spacer(1, 10))

    # Body Paragraphs
    p1 = (
        f"We write to formally introduce and recommend <b>{student_data['full_name']}</b> "
        f"(Registration Number: <b>{student_data['student_id_num']}</b>), who is a bonafide undergraduate student "
        f"at Capstone National University pursuing a degree in <b>{student_data['degree_program']}</b>."
    )
    story.append(Paragraph(p1, body_style))
    story.append(Spacer(1, 10))

    p2 = (
        f"As part of the academic degree requirements in Kenya, students are required to undergo a mandatory period of "
        f"practical field attachment to gain real-world industry experience, technical exposure, and professional ethics. "
        f"The student has been granted clearance to undertake their attachment at <b>{placement_data['company_name']}</b> "
        f"for the period starting <b>{placement_data['start_date']}</b> to <b>{placement_data['end_date']}</b>."
    )
    story.append(Paragraph(p2, body_style))
    story.append(Spacer(1, 12))

    # Placement Summary Metadata Table
    summary_data = [
        [Paragraph("Student Name:", meta_label), Paragraph(student_data['full_name'], meta_val), Paragraph("Registration No:", meta_label), Paragraph(student_data['student_id_num'], meta_val)],
        [Paragraph("Degree Program:", meta_label), Paragraph(student_data['degree_program'], meta_val), Paragraph("Department:", meta_label), Paragraph(student_data['department'] or 'Computing & IT', meta_val)],
        [Paragraph("Host Company:", meta_label), Paragraph(placement_data['company_name'], meta_val), Paragraph("Sector / City:", meta_label), Paragraph(f"{placement_data['industry_sector']} ({placement_data['city']})", meta_val)],
        [Paragraph("Field Supervisor:", meta_label), Paragraph(f"{placement_data['supervisor_name']} ({placement_data['supervisor_email']})", meta_val), Paragraph("Attachment Dates:", meta_label), Paragraph(f"{placement_data['start_date']} to {placement_data['end_date']}", meta_val)]
    ]
    summary_table = Table(summary_data, colWidths=[1.3*inch, 2.3*inch, 1.3*inch, 2.3*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#E2E8F0')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 14))

    p3 = (
        "We kindly request your organization to accord the student the necessary technical mentorship, guidance, "
        "and supervisory support during this attachment period. At the end of the attachment, your designated supervisor "
        "will receive a secure online assessment link to grade the student's performance."
    )
    story.append(Paragraph(p3, body_style))
    story.append(Spacer(1, 14))

    # QR Code & Verification Block
    verify_url = f"{verification_base_url}/verify_letter/{placement_data['letter_ref_no']}"
    qr_img_buffer = generate_letter_qr(verify_url)
    qr_image = Image(qr_img_buffer, width=1.1*inch, height=1.1*inch)

    qr_text = (
        "<b>DOCUMENT AUTHENTICITY NOTICE</b><br/>"
        "This recommendation letter is issued officially by Capstone National University. "
        "Host organization managers can verify the validity of this letter by scanning the QR Code on the left or visiting:<br/>"
        f"<font color='#2563EB'><u>{verify_url}</u></font><br/>"
        f"Verification Ref Code: <b>{placement_data['letter_ref_no']}</b>"
    )

    qr_table_data = [[qr_image, Paragraph(qr_text, ParagraphStyle('QRText', fontName='Helvetica', fontSize=8.5, leading=12, textColor=colors.HexColor('#334155')))]]
    qr_table = Table(qr_table_data, colWidths=[1.3*inch, 5.9*inch])
    qr_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#EFF6FF')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#BFDBFE')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(qr_table)
    story.append(Spacer(1, 16))

    # Signature Block
    sig_text = (
        "Yours faithfully,<br/><br/>"
        "_____________________________________<br/>"
        "<b>Dr. Kennedy O. Ochieng</b><br/>"
        "Director, Industrial Attachments & University Placements<br/>"
        "Capstone National University, Kenya"
    )
    story.append(Paragraph(sig_text, body_style))

    doc.build(story, canvasmaker=LetterCanvas)
    pdf_buffer.seek(0)
    return pdf_buffer.getvalue()
