from pathlib import Path


MAX_DOCUMENT_CHARACTERS = 30000


def read_document(path):
    document_path = Path(path)
    extension = document_path.suffix.casefold()

    if extension in {".txt", ".md", ".csv"}:
        try:
            text = document_path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            text = document_path.read_text(encoding="cp1252")
    elif extension == ".pdf":
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError

        try:
            reader = PdfReader(str(document_path))
            text = "\n".join(
                page.extract_text() or "" for page in reader.pages
            )
        except (OSError, PdfReadError) as error:
            raise ValueError(f"Could not read PDF: {error}") from error
    elif extension == ".docx":
        from docx import Document
        from docx.opc.exceptions import PackageNotFoundError

        try:
            document = Document(str(document_path))
        except (OSError, PackageNotFoundError) as error:
            raise ValueError(f"Could not read DOCX: {error}") from error
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        table_rows = [
            " | ".join(cell.text for cell in row.cells)
            for table in document.tables
            for row in table.rows
        ]
        text = "\n".join(paragraphs + table_rows)
    else:
        raise ValueError(
            "Supported document types are TXT, Markdown, CSV, PDF, and DOCX."
        )

    text = text.strip()
    if not text:
        raise ValueError(
            "No readable text was found. Scanned PDFs need OCR and are not "
            "supported yet."
        )

    if len(text) > MAX_DOCUMENT_CHARACTERS:
        return (
            text[:MAX_DOCUMENT_CHARACTERS]
            + "\n\n[Document truncated: only the first 30,000 characters were included.]"
        )
    return text
