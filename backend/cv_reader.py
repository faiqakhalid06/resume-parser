from io import BytesIO

from docx import Document
from pypdf import PdfReader


def read_cv_text(filename: str, data: bytes) -> str:
    """Turn a PDF or Word (.docx) file into plain text. Raises ValueError with a clear message."""
    name = filename.lower()
    try:
        if name.endswith(".pdf"):
            reader = PdfReader(BytesIO(data))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        elif name.endswith(".docx"):
            doc = Document(BytesIO(data))
            parts = [p.text for p in doc.paragraphs]
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        parts.append(cell.text)
            text = "\n".join(parts)
        else:
            raise ValueError("Only PDF and Word (.docx) files are supported")
    except ValueError:
        raise
    except Exception:
        raise ValueError("This file could not be opened. It may be damaged or password-protected")

    # tidy up: remove empty lines and extra spaces
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())
