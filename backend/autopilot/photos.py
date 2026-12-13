"""Normalize bounded JPEG camera captures into one-page PDFs for batch intake."""
import pymupdf
from backend.services.document_service import DocumentValidationError

MAX_PIXELS=12_000_000


def jpeg_dimensions(data):
    # Inspect the SOF dimensions before handing untrusted bytes to an image decoder.
    if not data.startswith(b'\xff\xd8'): raise DocumentValidationError('Invalid JPEG photo.')
    i=2
    sof={0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf}
    while i<len(data):
        if data[i]!=255: break
        while i<len(data) and data[i]==255:i+=1
        if i>=len(data):break
        marker=data[i];i+=1
        if marker in (0xd9,0xda):break
        if marker==1 or 0xd0<=marker<=0xd7:continue
        if i+2>len(data):break
        size=int.from_bytes(data[i:i+2],'big')
        if size<2 or i+size>len(data):break
        if marker in sof and size>=8:
            h=int.from_bytes(data[i+3:i+5],'big');w=int.from_bytes(data[i+5:i+7],'big')
            if not (0<w<=6000 and 0<h<=6000 and w*h<=MAX_PIXELS):
                raise DocumentValidationError('Photo dimensions exceed the demo limit.')
            return w,h
        i+=size
    raise DocumentValidationError('Invalid or unsupported JPEG photo.')


def photo_pdf(data):
    w,h=jpeg_dimensions(data)
    try:
        with pymupdf.open() as doc:
            # Keep aspect ratio; no cropping or OCR. Browser normalizes orientation.
            scale=842/max(w,h)
            page=doc.new_page(width=w*scale,height=h*scale)
            page.insert_image(page.rect,stream=data)
            return doc.tobytes(garbage=4,deflate=True)
    except (RuntimeError, ValueError) as e:
        raise DocumentValidationError('Photo could not be opened.') from e
