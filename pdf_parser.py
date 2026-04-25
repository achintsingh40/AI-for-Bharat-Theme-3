import io
import pdfplumber
import fitz  # PyMuPDF

def extract_text_from_pdf(file):
    text = ""
    image_text = ""
    file_bytes = file.read()

    # ── Step 1: Extract normal text via pdfplumber ─────────────
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"pdfplumber error: {e}")

    # ── Step 2: Use PyMuPDF to extract any additional text ─────
    # PyMuPDF often catches text that pdfplumber misses,
    # including text inside image-heavy or complex PDFs
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        for page_num, page in enumerate(doc):
            # Extract all text blocks from the page
            blocks = page.get_text("blocks")
            for block in blocks:
                block_text = block[4].strip()
                if block_text and block_text not in text:
                    image_text += f"\n{block_text}"

            # Also extract text from any image blocks using PyMuPDF's
            # built-in OCR-free image text detection
            for img in page.get_images(full=True):
                try:
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    # Get any text associated with the image block
                    img_info = page.get_image_info()
                    for info in img_info:
                        if info.get("xref") == xref:
                            # Check if image has any text layer
                            clip = fitz.Rect(info["bbox"])
                            img_text = page.get_text("text", clip=clip).strip()
                            if img_text and img_text not in text:
                                image_text += f"\n[Image text page {page_num+1}]: {img_text}"
                except Exception as e:
                    print(f"Image block error page {page_num+1}: {e}")

        doc.close()
    except Exception as e:
        print(f"PyMuPDF error: {e}")

    # ── Step 3: Combine all extracted text ─────────────────────
    full_text = text
    if image_text.strip():
        full_text += "\n\n--- ADDITIONAL EXTRACTED TEXT ---\n" + image_text

    print(f"Total extracted text length: {len(full_text)} chars")
    return full_text