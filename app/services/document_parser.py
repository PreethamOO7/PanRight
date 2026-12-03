
from pathlib import Path

import fitz
from docx import Document
from pptx import Presentation


def parse_pdf(file_path: Path) -> str:
    with fitz.open(file_path) as pdf:
        return "\n\n".join(
            page.get_text("text") for page in pdf
        )


def parse_docx(file_path: Path) -> str:
    document = Document(file_path)

    content = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            content.append(paragraph.text)

    for table in document.tables:
        for row in table.rows:
            content.append(" | ".join(cell.text for cell in row.cells))

    return "\n".join(content)


def parse_pptx(file_path: Path) -> str:
    presentation = Presentation(file_path)

    slides_content = []

    for index, slide in enumerate(presentation.slides, start=1):
        slide_text = []

        for shape in slide.shapes:
            if shape.has_text_frame:
                slide_text.append(shape.text)

            if shape.has_table:
                for row in shape.table.rows:
                    slide_text.append(
                        " | ".join(cell.text for cell in row.cells)
                    )

        slides_content.append(
            f"Slide {index}\n" + "\n".join(slide_text)
        )

    return "\n\n".join(slides_content)


def parse_document(file_path: Path) -> str:
    extension = file_path.suffix.lower()

    if extension == ".pdf":
        return parse_pdf(file_path)

    if extension == ".docx":
        return parse_docx(file_path)

    if extension == ".pptx":
        return parse_pptx(file_path)

    raise ValueError(f"Unsupported file format: {extension}")

def extract_pdf_text(file_path):
    document = fitz.open(file_path)

    pages = []

    for page_number, page in enumerate(document, start=1):
        page_text = page.get_text("text")

        pages.append(
            f"\n\n[[SOURCE_PAGE:{page_number}]]\n{page_text}"
        )

    document.close()

    return "\n".join(pages)