"""Validation set for pre-tender extraction: a fictional notice worded differently from the phrase rules.

The notice states the facts below in everyday wording (not the wording the rules were written for). Facts the
notice does not state are listed as "not_stated" so missed and invented answers are both measured.
Expected values are the facts written in the notice. They are checked by evaluate_pretender.py and tests.

This is test data for a fictional tender. It is not a real notice and proves nothing about real notices.
"""

import io

import pymupdf
from PIL import Image, ImageDraw, ImageFont

PARAPHRASED_LINES = [
    "Invitation for tenders: proposed construction of a residential complex, Blocks A and B, at Sample Site.",
    "The reference assigned to this invitation is SMP/2026/014, issued by Sample Development Authority.",
    "The total amount of the work as put to tender is Rs. 12.5 Cr including GST.",
    "Interested bidders must deposit a bid security of Rs. 25 lakh in the form of a bank guarantee.",
    "The fee for buying the tender documents is Rs. 25,000/- and must be paid online.",
    "A performance guarantee of 5 per cent of the contract value must be furnished by the contractor.",
    "Bids close on 18th November 2026 at 3 pm.",
    "The works shall be completed within 18 months of the date of issue of the work order.",
    "The defect liability period is 12 months from the date of completion.",
    "The area of built-up construction is 12000 square metres.",
    "Each tower has 14 floors including the basement, and there are 2 towers.",
    "The average annual turnover of the bidder must be at least Rs. 10 crore during the last three years.",
    "Liquidated damages are levied at 0.5 per cent per week, up to a maximum of 10 per cent.",
    "Price escalation is not payable under this contract.",
    "Mobilisation advance will not be given.",
    "Bidders may inspect the site before bidding, but a site visit is not compulsory.",
    "Running bills will be paid after deducting the retention money.",
    "Inviting officer: Executive Engineer, Civil Works Division.",
]

# Expected values: a substring that must appear in the answer, or "not_stated".
EXPECTED: dict[str, str] = {
    "PT-A01": "residential complex",
    "PT-A02": "SMP/2026/014",
    "PT-A03": "Sample Development Authority",
    "PT-B01": "12.5 Cr",
    "PT-B02": "including GST",
    "PT-B03": "25,000",
    "PT-B04": "25 lakh",
    "PT-B06": "5 per cent",
    "PT-B07": "will not be given",
    "PT-B08": "not payable",
    "PT-B09": "running bills",
    "PT-B10": "0.5 per cent",
    "PT-C04": "12000 square metres",
    "PT-C05": "14 floors",
    "PT-C09": "not compulsory",
    "PT-D05": "18th November 2026",
    "PT-D08": "18 months",
    "PT-D09": "12 months",
    "PT-E01": "10 crore",
    "PT-G01": "Executive Engineer",
    # Not stated in this notice:
    "PT-A07": "not_stated",
    "PT-B05": "not_stated",
    "PT-C03": "not_stated",
    "PT-D10": "not_stated",
    "PT-E03": "not_stated",
    "PT-F05": "not_stated",
}


def scanned_pdf(lines: list[str]) -> bytes:
    """A PDF whose page is only an image of the text, as a scanner would produce."""
    font_path = r"C:\Windows\Fonts\arial.ttf"
    font = ImageFont.truetype(font_path, 34)
    image = Image.new("RGB", (1700, 60 + 62 * len(lines)), "white")
    draw = ImageDraw.Draw(image)
    for index, line in enumerate(lines):
        draw.text((60, 40 + index * 62), line, fill="black", font=font)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    document = pymupdf.open()
    page = document.new_page(width=595, height=842)
    page.insert_image(page.rect, stream=buffer.getvalue())
    return document.tobytes()
