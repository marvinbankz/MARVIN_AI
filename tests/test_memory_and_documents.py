from marvin_memory import (
    answer_from_memory,
    create_database,
    extract_personal_facts,
    get_fact,
    get_setting,
    save_fact,
    set_setting,
)
from document_reader import read_document
from docx import Document
from pypdf import PdfWriter


def test_learns_and_updates_personal_facts(tmp_path):
    database_path = tmp_path / "memory.db"
    create_database(database_path)

    facts = extract_personal_facts(
        "My name is Alex Johnson and my favourite sport is basketball."
    )
    for key, value in facts:
        save_fact(key, value, database_path)

    assert get_fact("name", database_path) == "Alex Johnson"
    assert answer_from_memory("What's my name?", database_path) == (
        "Your name is Alex Johnson."
    )
    assert answer_from_memory(
        "What is my favorite sport?", database_path
    ) == "Your favourite sport is basketball."

    save_fact("name", "Sam", database_path)
    assert get_fact("name", database_path) == "Sam"


def test_clear_chat_does_not_delete_personal_facts(tmp_path):
    database_path = tmp_path / "memory.db"
    create_database(database_path)
    save_fact("name", "Alex", database_path)

    import sqlite3

    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "INSERT INTO conversations (role, content) VALUES (?, ?)",
            ("user", "Hello")
        )
        connection.execute("DELETE FROM conversations")

    assert get_fact("name", database_path) == "Alex"


def test_settings_persist_and_document_reader_loads_text(tmp_path):
    database_path = tmp_path / "memory.db"
    create_database(database_path)
    set_setting("theme", "light", database_path)
    assert get_setting("theme", "dark", database_path) == "light"

    document_path = tmp_path / "notes.txt"
    document_path.write_text("Important project notes.", encoding="utf-8")
    assert read_document(document_path) == "Important project notes."


def test_reads_docx_tables_and_rejects_image_only_pdf(tmp_path):
    docx_path = tmp_path / "brief.docx"
    document = Document()
    document.add_paragraph("Project brief")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Budget"
    table.cell(0, 1).text = "$100"
    document.save(docx_path)
    assert "Budget | $100" in read_document(docx_path)

    pdf_path = tmp_path / "scan.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with pdf_path.open("wb") as pdf_file:
        writer.write(pdf_file)
    try:
        read_document(pdf_path)
    except ValueError as error:
        assert "OCR" in str(error)
    else:
        raise AssertionError("An image-only PDF should report that OCR is required.")
