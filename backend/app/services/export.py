"""
Export service – renders a PLReport to Excel (.xlsx) and PDF formats.
"""

import io
from app.models.pydantic_schemas import PLReport


def export_pl_to_excel(report: PLReport) -> bytes:
    """Render a P&L report as an Excel workbook and return raw bytes."""
    import xlsxwriter

    buf = io.BytesIO()
    wb = xlsxwriter.Workbook(buf, {"in_memory": True})
    ws = wb.add_worksheet("P&L")

    # Formats
    title_fmt = wb.add_format({"bold": True, "font_size": 14})
    header_fmt = wb.add_format({"bold": True, "bottom": 1, "font_size": 11})
    section_fmt = wb.add_format({"bold": True, "font_size": 11, "top": 1})
    money_fmt = wb.add_format({"num_format": "#,##0.00", "font_size": 10})
    total_fmt = wb.add_format({"bold": True, "num_format": "#,##0.00", "top": 1, "font_size": 10})
    net_fmt = wb.add_format({"bold": True, "num_format": "#,##0.00", "top": 2, "bottom": 2, "font_size": 12})

    ws.set_column("A:A", 12)
    ws.set_column("B:B", 40)
    ws.set_column("C:C", 18)

    row = 0
    ws.write(row, 0, report.title, title_fmt)
    row += 2

    ws.write(row, 0, "Account", header_fmt)
    ws.write(row, 1, "Description", header_fmt)
    ws.write(row, 2, "Amount", header_fmt)
    row += 1

    for section in report.sections:
        ws.write(row, 0, section.section_name, section_fmt)
        row += 1
        for item in section.line_items:
            ws.write(row, 0, item.account_code)
            ws.write(row, 1, item.account_name)
            ws.write(row, 2, item.amount, money_fmt)
            row += 1
        ws.write(row, 1, f"Total {section.section_name}", total_fmt)
        ws.write(row, 2, section.total, total_fmt)
        row += 2

    ws.write(row, 1, "NET INCOME", net_fmt)
    ws.write(row, 2, report.net_income, net_fmt)

    wb.close()
    return buf.getvalue()


def export_pl_to_pdf(report: PLReport) -> bytes:
    """Render a P&L report as a PDF and return raw bytes."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(report.title, styles["Title"]))
    elements.append(Spacer(1, 16))

    for section in report.sections:
        # Section header
        elements.append(Paragraph(f"<b>{section.section_name}</b>", styles["Heading3"]))

        data = [["Account", "Description", "Amount"]]
        for item in section.line_items:
            data.append([item.account_code, item.account_name, f"${item.amount:,.2f}"])
        data.append(["", f"Total {section.section_name}", f"${section.total:,.2f}"])

        table = Table(data, colWidths=[80, 300, 100])
        table.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("LINEABOVE", (0, -1), (-1, -1), 0.5, colors.black),
                    ("ALIGN", (2, 0), (2, -1), "RIGHT"),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ]
            )
        )
        elements.append(table)
        elements.append(Spacer(1, 12))

    # Net income
    net_data = [["", "NET INCOME", f"${report.net_income:,.2f}"]]
    net_table = Table(net_data, colWidths=[80, 300, 100])
    net_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 12),
                ("LINEABOVE", (0, 0), (-1, 0), 1.5, colors.black),
                ("LINEBELOW", (0, 0), (-1, 0), 1.5, colors.black),
                ("ALIGN", (2, 0), (2, 0), "RIGHT"),
            ]
        )
    )
    elements.append(net_table)

    doc.build(elements)
    return buf.getvalue()
