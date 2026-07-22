import os

MAX_CHARS = 30000


def parse_file(file_url: str) -> str:
    ext = os.path.splitext(file_url)[1].lower()

    if ext == ".pdf":
        return _parse_pdf(file_url)
    elif ext in (".xlsx", ".xls"):
        return _parse_excel(file_url)
    elif ext == ".docx":
        return _parse_docx(file_url)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _parse_pdf(file_url: str) -> str:
    import pdfplumber
    text_parts = []
    with pdfplumber.open(file_url) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if row:
                        text_parts.append(" | ".join(str(cell or "") for cell in row))
    return _truncate("\n".join(text_parts))


def _parse_excel(file_url: str) -> str:
    import openpyxl
    text_parts = []
    wb = openpyxl.load_workbook(file_url, data_only=True)
    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        text_parts.append(f"--- Sheet: {sheet_name} ---")
        for row in sheet.iter_rows(values_only=True):
            row_text = " | ".join(str(cell or "") for cell in row)
            if row_text.strip(" |"):
                text_parts.append(row_text)
    return _truncate("\n".join(text_parts))


def _parse_docx(file_url: str) -> str:
    import docx
    doc = docx.Document(file_url)
    text_parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text for cell in row.cells)
            if row_text.strip():
                text_parts.append(row_text)
    return _truncate("\n".join(text_parts))


def _truncate(text: str) -> str:
    if len(text) > MAX_CHARS:
        return text[:MAX_CHARS] + "\n[...truncated]"
    return text
