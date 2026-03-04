
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from reportlab.lib import colors

def test_pdf_generation():
    filename = "test_table_structure.pdf"
    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        leftMargin=2*cm,
        rightMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )

    # Simulated data for separate rows
    # dimension_value = "Lebar: 10.0 mm, Tebal: 5.0 mm" # REMOVED
    
    sample_area = 50.0
    sample_length = 100.0
    displacement_at_peak = 12.5
    max_force = 500.0
    max_stress_mpa = 10.0
    max_strain = 12.5

    # New structure with separate rows
    table_data = [
        ['Parameter', 'Value', 'Unit'],
        ['Lebar Spesimen', '10.0', 'mm'],
        ['Tebal Spesimen', '5.0', 'mm'],
        ['Luas Penampang Spesimen', f'{sample_area:.3f}', 'mm²'],
        ['Panjang Awal Spesimen', f'{sample_length:.3f}', 'mm'],
        ['Displacement', f'{displacement_at_peak:.3f}', 'mm'],
        ['Maximum Force', f'{max_force:.3f}', 'N'],
        ['Maximum Stress', f'{max_stress_mpa:.2f}', 'MPa'],
        ['Maximum Strain', f'{max_strain:.6f}', '%']
    ]

    test_table = Table(table_data, colWidths=[doc.width*0.5, doc.width*0.3, doc.width*0.2])
    test_table.setStyle(TableStyle([
        # Header row styling
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('TOPPADDING', (0, 0), (-1, 0), 12),
        
        # Data rows styling
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ecf0f1')),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#2c3e50')),
        ('ALIGN', (0, 1), (0, -1), 'LEFT'),
        ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 11),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ('LEFTPADDING', (0, 1), (-1, -1), 10),
        ('RIGHTPADDING', (0, 1), (-1, -1), 10),
        
        # Grid
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#bdc3c7')),
        ('LINEBELOW', (0, 0), (-1, 0), 2, colors.HexColor('#34495e')),
        
        # Alternate row colors for better readability
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#ecf0f1'), colors.HexColor('#d5dbdb')])
    ]))

    story = [test_table]
    doc.build(story)
    print(f"PDF generated: {filename}")

if __name__ == "__main__":
    test_pdf_generation()
