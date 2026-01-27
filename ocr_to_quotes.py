import os
import json
import pytesseract
from PIL import Image
from pdf2image import convert_from_path
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

INPUT_DIR = "input"
OUTPUT_FILE = "quotes_output.json"

# ---------- OCR ----------

def ocr_image(image_path):
    img = Image.open(image_path)
    text = pytesseract.image_to_string(img, lang="kan+eng")
    return text.strip()

def ocr_pdf(pdf_path):
    pages = convert_from_path(pdf_path, dpi=300)
    full_text = ""
    for page in pages:
        text = pytesseract.image_to_string(page, lang="kan+eng")
        full_text += "\n" + text
    return full_text.strip()

def extract_raw_text():
    raw_text = ""
    for file in os.listdir(INPUT_DIR):
        path = os.path.join(INPUT_DIR, file)
        if file.lower().endswith((".png", ".jpg", ".jpeg")):
            raw_text += "\n" + ocr_image(path)
        elif file.lower().endswith(".pdf"):
            raw_text += "\n" + ocr_pdf(path)
    return raw_text

# ---------- AI QUOTE EXTRACTION ----------

def extract_quotes_with_ai(raw_text):
    prompt = f"""
You are a quote extraction assistant.

From the following OCR text:
- Extract only meaningful quotes
- Remove page numbers and noise
- Identify author if present (else use 'Unknown')
- Detect language (eng or kan)
- Keep formatting minimal
- Do NOT hallucinate quotes

Return valid JSON ONLY in this format:

[
  {{
    "text": "...",
    "author": "...",
    "language": "eng|kan"
  }}
]

TEXT:
{raw_text}
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2
    )

    content = response.choices[0].message.content
    return json.loads(content)

# ---------- MAIN ----------

def main():
    print("🔍 Running OCR...")
    raw_text = extract_raw_text()

    print("🧠 Extracting quotes using AI...")
    quotes = extract_quotes_with_ai(raw_text)

    print(f"✅ Extracted {len(quotes)} quotes")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(quotes, f, ensure_ascii=False, indent=2)

    print(f"📄 Saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
