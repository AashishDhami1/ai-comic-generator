from io import BytesIO

from .image_service import get_image_bytes


def draw_speech_bubble(pdf, text, x, top_y, max_width, colors, simple_split):
    if not text:
        return

    font_name = "Helvetica-Bold"
    font_size = 11
    padding_x = 10
    padding_y = 8
    line_gap = 14

    lines = simple_split(text, font_name, font_size, max_width - padding_x * 2)
    if not lines:
        return

    bubble_width = min(
        max_width,
        max(120, max(pdf.stringWidth(line, font_name, font_size) for line in lines) + padding_x * 2),
    )
    bubble_height = padding_y * 2 + line_gap * len(lines)
    bubble_y = top_y - bubble_height

    pdf.setFillColor(colors.white)
    pdf.setStrokeColor(colors.black)
    pdf.roundRect(x, bubble_y, bubble_width, bubble_height, 16, stroke=1, fill=1)

    tail_x = x + 28
    tail_y = bubble_y
    pdf.line(tail_x, tail_y, tail_x + 12, tail_y - 12)
    pdf.line(tail_x + 12, tail_y - 12, tail_x + 24, tail_y)

    pdf.setFillColor(colors.black)
    pdf.setFont(font_name, font_size)
    text_y = bubble_y + bubble_height - padding_y - font_size
    for line in lines:
        line_width = pdf.stringWidth(line, font_name, font_size)
        text_x = x + (bubble_width - line_width) / 2
        pdf.drawString(text_x, text_y, line)
        text_y -= line_gap


def build_comic_pdf(panels):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.utils import ImageReader, simpleSplit
        from reportlab.pdfgen import canvas
    except ImportError as error:
        raise RuntimeError(
            "PDF export requires reportlab. Install it with: python -m pip install reportlab"
        ) from error

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    page_width, page_height = A4

    outer_x = 28
    outer_y = 34
    outer_w = page_width - 56
    outer_h = page_height - 68

    pdf.setFillColorRGB(0.98, 0.97, 0.94)
    pdf.rect(0, 0, page_width, page_height, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.setStrokeColor(colors.black)
    pdf.rect(outer_x, outer_y, outer_w, outer_h, stroke=1, fill=1)

    inner_x = outer_x + 16
    inner_y = outer_y + 18
    inner_w = outer_w - 32
    inner_h = outer_h - 36
    gap = 12

    layouts = [
        {"x": inner_x, "y": inner_y + inner_h - 180, "w": inner_w, "h": 160},
        {"x": inner_x, "y": inner_y + 10, "w": int(inner_w * 0.62) - gap // 2, "h": 250},
        {"x": inner_x + int(inner_w * 0.62) + gap // 2, "y": inner_y + 140, "w": int(inner_w * 0.38) - gap // 2, "h": 120},
        {"x": inner_x + int(inner_w * 0.62) + gap // 2, "y": inner_y + 10, "w": int(inner_w * 0.38) - gap // 2, "h": 120},
    ]

    for index, panel in enumerate(panels[:4]):
        layout = layouts[index]
        x = layout["x"]
        y = layout["y"]
        w = layout["w"]
        h = layout["h"]

        pdf.setFillColor(colors.white)
        pdf.setStrokeColor(colors.black)
        pdf.rect(x, y, w, h, stroke=1, fill=1)

        label_h = 18
        pdf.setFillColor(colors.black)
        pdf.rect(x, y + h - label_h, 70, label_h, stroke=0, fill=1)
        pdf.setFillColor(colors.white)
        pdf.setFont("Helvetica-BoldOblique", 11)
        pdf.drawString(x + 10, y + h - 13, f"PANEL {index + 1}")

        image_margin = 8
        image_x = x + image_margin
        image_y = y + 26
        image_w = w - image_margin * 2
        image_h = h - 34

        try:
            image_buffer = get_image_bytes(
                panel.get("scene", ""),
                panel.get("dialogue", ""),
                panel.get("image_prompt", ""),
            )
            pdf.drawImage(
                ImageReader(image_buffer),
                image_x,
                image_y,
                width=image_w,
                height=image_h,
                preserveAspectRatio=True,
                anchor="c",
            )
        except Exception as error:
            pdf.setFillColor(colors.HexColor("#f6f0d8"))
            pdf.rect(image_x, image_y, image_w, image_h, stroke=0, fill=1)
            pdf.setFillColor(colors.black)
            pdf.setFont("Helvetica-Bold", 16)
            pdf.drawCentredString(x + w / 2, y + h / 2 + 10, "Image generation failed")
            pdf.setFont("Helvetica", 10)
            pdf.drawCentredString(x + w / 2, y + h / 2 - 8, str(error)[:90])

        draw_speech_bubble(
            pdf,
            panel.get("dialogue", ""),
            image_x + 10,
            y + h - 34,
            min(220, image_w * 0.7),
            colors,
            simpleSplit,
        )

    pdf.showPage()
    pdf.save()
    buffer.seek(0)
    return buffer
