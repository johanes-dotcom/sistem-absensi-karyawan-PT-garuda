"""
PDF Export Module for Attendance System
Generates professional PDF reports with table format
"""

import os
from datetime import datetime
from pathlib import Path

# Try to import reportlab, install if not available
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    print("Warning: reportlab not installed. Installing...")
    os.system("pip install reportlab")
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        REPORTLAB_AVAILABLE = True
    except:
        REPORTLAB_AVAILABLE = False


class PDFExporter:
    """Generate PDF reports for attendance data"""
    
    def __init__(self, output_folder="attendance_data/reports"):
        self.output_folder = output_folder
        Path(output_folder).mkdir(parents=True, exist_ok=True)
    
    def export_attendance_pdf(self, records, date, output_filename=None):
        """
        Export attendance records to PDF
        records: list of attendance records
        date: date string (YYYY-MM-DD)
        output_filename: custom output filename (optional)
        """
        if not REPORTLAB_AVAILABLE:
            return {"success": False, "message": "reportlab not available"}
        
        if not records:
            return {"success": False, "message": "No records to export"}
        
        # Generate filename
        if output_filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"laporan_absensi_{date}_{timestamp}.pdf"
        
        output_path = os.path.join(self.output_folder, output_filename)
        
        try:
            # Create PDF document (landscape for better table visibility)
            doc = SimpleDocTemplate(
                output_path,
                pagesize=landscape(A4),
                rightMargin=30,
                leftMargin=30,
                topMargin=30,
                bottomMargin=30
            )
            
            # Build content
            story = []
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=18,
                textColor=colors.HexColor('#1E3A5F'),
                alignment=TA_CENTER,
                spaceAfter=10
            )
            
            subtitle_style = ParagraphStyle(
                'CustomSubtitle',
                parent=styles['Normal'],
                fontSize=12,
                textColor=colors.gray,
                alignment=TA_CENTER,
                spaceAfter=20
            )
            
            header_style = ParagraphStyle(
                'Header',
                parent=styles['Heading3'],
                fontSize=14,
                textColor=colors.HexColor('#1E3A5F'),
                alignment=TA_LEFT,
                spaceAfter=5
            )
            
            # Title
            title = Paragraph("LAPORAN ABSENSI BIOMETRIK", title_style)
            story.append(title)
            
            # Subtitle with date
            date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d %B %Y")
            subtitle = Paragraph(f"Tanggal: {date_formatted}", subtitle_style)
            story.append(subtitle)
            
            # Summary info
            masuk_count = sum(1 for r in records if len(r) > 4 and r[4] == 'masuk')
            pulang_count = sum(1 for r in records if len(r) > 4 and r[4] == 'pulang')
            total_count = len(records)
            
            summary_text = f"""
            <b>Ringkasan:</b> Total {total_count} records | 
            Absen Masuk: {masuk_count} | 
            Absen Pulang: {pulang_count}
            """
            summary = Paragraph(summary_text, styles['Normal'])
            story.append(summary)
            story.append(Spacer(1, 20))
            
            # Table data
            table_data = [['No', 'Nama', 'ID Karyawan', 'Jenis Absensi', 'Jam', 'Waktu']]
            
            for idx, record in enumerate(records, 1):
                if len(record) >= 6:
                    name = record[2] if len(record) > 2 else '-'
                    emp_id = record[3] if len(record) > 3 else '-'
                    attendance_type = record[4] if len(record) > 4 else '-'
                    time_val = record[5] if len(record) > 5 else '-'
                    
                    # Format attendance type
                    type_display = "MASUK" if attendance_type == 'masuk' else "PULANG"
                    type_color = colors.green if attendance_type == 'masuk' else colors.orange
                    
                    table_data.append([
                        str(idx),
                        name,
                        emp_id,
                        type_display,
                        time_val,
                        date
                    ])
            
            # Create table
            table = Table(table_data, colWidths=[0.5*inch, 2*inch, 1.2*inch, 1.2*inch, 0.8*inch, 1*inch])
            
            # Table style
            table_style = TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A5F')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.gray),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ])
            
            table.setStyle(table_style)
            story.append(table)
            
            # Footer
            story.append(Spacer(1, 30))
            footer_text = f"""
            <b>Dicetak pada:</b> {datetime.now().strftime('%d %B %Y pukul %H:%M:%S')}<br/>
            <b>Sistem Absensi Biometrik</b>
            """
            footer = Paragraph(footer_text, styles['Normal'])
            story.append(footer)
            
            # Build PDF
            doc.build(story)
            
            return {
                "success": True, 
                "filename": output_filename,
                "path": output_path,
                "total_records": len(records),
                "masuk": masuk_count,
                "pulang": pulang_count
            }
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    def get_all_reports(self):
        """Get list of all generated PDF reports"""
        try:
            files = os.listdir(self.output_folder)
            pdf_files = [f for f in files if f.endswith('.pdf')]
            return sorted(pdf_files, reverse=True)
        except:
            return []


# Global instance
_pdf_exporter = None

def get_pdf_exporter():
    """Get PDF exporter instance"""
    global _pdf_exporter
    if _pdf_exporter is None:
        _pdf_exporter = PDFExporter()
    return _pdf_exporter
