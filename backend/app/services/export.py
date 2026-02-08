"""
Export service -- renders an ExpenseReport to Excel (.xlsx) and PDF formats.
"""

import io
from app.models.pydantic_schemas import ExpenseReport


def export_report_to_excel(report: ExpenseReport) -> bytes:
    """Render an expense report as an Excel workbook and return raw bytes."""
    import xlsxwriter

    buf = io.BytesIO()
    wb = xlsxwriter.Workbook(buf, {"in_memory": True})
    ws = wb.add_worksheet("Expense Report")

    # Formats
    title_fmt = wb.add_format({"bold": True, "font_size": 14})
    header_fmt = wb.add_format({"bold": True, "bottom": 1, "font_size": 11, "bg_color": "#f8f9fa"})
    money_fmt = wb.add_format({"num_format": "$#,##0.00", "font_size": 10})
    pct_fmt = wb.add_format({"num_format": "0.0%", "font_size": 10})
    total_fmt = wb.add_format({"bold": True, "num_format": "$#,##0.00", "top": 2, "font_size": 12})
    section_fmt = wb.add_format({"bold": True, "font_size": 11, "top": 1})

    ws.set_column("A:A", 30)
    ws.set_column("B:B", 15)
    ws.set_column("C:C", 10)
    ws.set_column("D:D", 12)

    row = 0
    ws.write(row, 0, report.title, title_fmt)
    row += 2

    # Summary
    ws.write(row, 0, "Total Spent", section_fmt)
    ws.write(row, 1, report.total_spend, total_fmt)
    row += 1
    ws.write(row, 0, "Total Income")
    ws.write(row, 1, report.total_income, money_fmt)
    row += 1
    ws.write(row, 0, "Transactions")
    ws.write(row, 1, report.transaction_count)
    row += 2

    # Category breakdown
    ws.write(row, 0, "Category", header_fmt)
    ws.write(row, 1, "Amount", header_fmt)
    ws.write(row, 2, "Count", header_fmt)
    ws.write(row, 3, "% of Total", header_fmt)
    row += 1

    for cat in report.categories:
        ws.write(row, 0, cat.category)
        ws.write(row, 1, cat.total, money_fmt)
        ws.write(row, 2, cat.count)
        ws.write(row, 3, cat.percentage / 100, pct_fmt)
        row += 1

    row += 1

    # Top transactions
    ws.write(row, 0, "Top Transactions", section_fmt)
    row += 1
    ws.write(row, 0, "Description", header_fmt)
    ws.write(row, 1, "Amount", header_fmt)
    ws.write(row, 2, "Category", header_fmt)
    ws.write(row, 3, "Date", header_fmt)
    row += 1

    for txn in report.top_transactions:
        ws.write(row, 0, txn.description)
        ws.write(row, 1, txn.amount, money_fmt)
        ws.write(row, 2, txn.category or "Other")
        ws.write(row, 3, str(txn.date))
        row += 1

    wb.close()
    return buf.getvalue()


def export_report_to_pdf(report: ExpenseReport) -> bytes:
    """Render an expense report as a PDF and return raw bytes."""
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

    # Summary
    fmt = lambda n: f"${n:,.2f}"
    summary_data = [
        ["Total Spent", fmt(report.total_spend)],
        ["Total Income", fmt(report.total_income)],
        ["Transactions", str(report.transaction_count)],
    ]
    summary_table = Table(summary_data, colWidths=[150, 150])
    summary_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 11),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 20))

    # Category breakdown
    elements.append(Paragraph("<b>Spending by Category</b>", styles["Heading3"]))
    cat_data = [["Category", "Amount", "Count", "% of Total"]]
    for cat in report.categories:
        cat_data.append([cat.category, fmt(cat.total), str(cat.count), f"{cat.percentage}%"])

    cat_table = Table(cat_data, colWidths=[160, 100, 60, 80])
    cat_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    elements.append(cat_table)
    elements.append(Spacer(1, 20))

    # Top transactions
    elements.append(Paragraph("<b>Top Transactions</b>", styles["Heading3"]))
    txn_data = [["Description", "Amount", "Category", "Date"]]
    for txn in report.top_transactions:
        txn_data.append([
            txn.description[:40],
            fmt(abs(txn.amount)),
            txn.category or "Other",
            str(txn.date),
        ])

    txn_table = Table(txn_data, colWidths=[180, 90, 100, 80])
    txn_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    elements.append(txn_table)

    doc.build(elements)
    return buf.getvalue()
