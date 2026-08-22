from flask import Flask, render_template, request, send_file
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics

import os
import textwrap
from PIL import Image

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

PAGE_WIDTH, PAGE_HEIGHT = A4


def draw_header(c, title):
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(PAGE_WIDTH / 2, PAGE_HEIGHT - 50, title)

    c.line(
        40,
        PAGE_HEIGHT - 65,
        PAGE_WIDTH - 40,
        PAGE_HEIGHT - 65
    )


def add_program_page(c, experiment_no, title, program_path):

    draw_header(
        c,
        f"Experiment {experiment_no} - Program"
    )

    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, PAGE_HEIGHT - 100, title)

    c.setFont("Courier", 8.5)

    try:
        with open(
            program_path,
            "r",
            encoding="utf-8",
            errors="ignore"
        ) as file:

            code = file.readlines()

        y = PAGE_HEIGHT - 130

        for line in code:

            line = line.rstrip()

            wrapped = textwrap.wrap(
                line,
                width=90,
                replace_whitespace=False
            )

            if not wrapped:
                wrapped = [""]

            for part in wrapped:

                if y < 45:
                    c.showPage()

                    draw_header(
                        c,
                        f"Experiment {experiment_no} - Program (Continued)"
                    )

                    c.setFont("Courier", 8.5)

                    y = PAGE_HEIGHT - 90

                c.drawString(45, y, part)
                y -= 11

    except Exception as e:

        c.setFont("Helvetica", 10)
        c.drawString(
            50,
            PAGE_HEIGHT - 140,
            f"Unable to read program: {e}"
        )

    c.showPage()


def add_output_page(c, experiment_no, title, output_path):

    draw_header(
        c,
        f"Experiment {experiment_no} - Output"
    )

    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, PAGE_HEIGHT - 100, title)

    try:

        img = Image.open(output_path)

        img_width, img_height = img.size

        max_width = PAGE_WIDTH - 80
        max_height = PAGE_HEIGHT - 170

        scale = min(
            max_width / img_width,
            max_height / img_height
        )

        new_width = img_width * scale
        new_height = img_height * scale

        x = (PAGE_WIDTH - new_width) / 2
        y = (PAGE_HEIGHT - new_height) / 2 - 20

        c.drawImage(
            ImageReader(img),
            x,
            y,
            width=new_width,
            height=new_height,
            preserveAspectRatio=True,
            mask="auto"
        )

    except Exception as e:

        c.setFont("Helvetica", 10)

        c.drawString(
            50,
            PAGE_HEIGHT - 140,
            f"Unable to load output image: {e}"
        )

    c.showPage()


def create_pdf(experiments):

    pdf_path = os.path.join(
        UPLOAD_FOLDER,
        "Lab_Record.pdf"
    )

    c = canvas.Canvas(
        pdf_path,
        pagesize=A4
    )

    # Cover Page
    c.setFont("Helvetica-Bold", 25)

    c.drawCentredString(
        PAGE_WIDTH / 2,
        PAGE_HEIGHT / 2 + 50,
        "LAB RECORD"
    )

    c.setFont("Helvetica", 14)

    c.drawCentredString(
        PAGE_WIDTH / 2,
        PAGE_HEIGHT / 2 + 20,
        "Program & Output PDF Generator"
    )

    c.showPage()

    # Experiments
    for index, experiment in enumerate(experiments, start=1):

        add_program_page(
            c,
            index,
            experiment["title"],
            experiment["program"]
        )

        add_output_page(
            c,
            index,
            experiment["title"],
            experiment["output"]
        )

    c.save()

    return pdf_path


@app.route("/")
def home():

    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():

    titles = request.form.getlist("title")

    program_files = request.files.getlist("program")
    output_files = request.files.getlist("output")

    experiments = []

    for i in range(len(titles)):

        if (
            i >= len(program_files)
            or i >= len(output_files)
        ):
            continue

        program = program_files[i]
        output = output_files[i]

        if not program.filename or not output.filename:
            continue

        program_path = os.path.join(
            UPLOAD_FOLDER,
            f"program_{i}.txt"
        )

        output_path = os.path.join(
            UPLOAD_FOLDER,
            f"output_{i}.png"
        )

        program.save(program_path)
        output.save(output_path)

        experiments.append({
            "title": titles[i],
            "program": program_path,
            "output": output_path
        })

    if not experiments:

        return "Please upload at least one Program and Output."

    pdf_path = create_pdf(experiments)

    return send_file(
        pdf_path,
        as_attachment=True,
        download_name="Lab_Record.pdf"
    )


if __name__ == "__main__":
    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )