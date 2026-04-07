from pathlib import Path

from flask import Flask, render_template, request, send_file

from .form_utils import collect_panels_from_form
from .image_service import generate_image, image_response, render_image
from .pdf_service import build_comic_pdf
from .story_service import generate_panels


def create_app():
    template_folder = Path(__file__).resolve().parent.parent / "templates"
    app = Flask(__name__, template_folder=str(template_folder))

    @app.route("/", methods=["GET", "POST"])
    def home():
        panels = []
        story = ""
        export_error = None

        if request.method == "POST":
            story = request.form.get("story", "").strip()
            panels = generate_panels(story)

        return render_template("index.html", panels=panels, story=story, export_error=export_error)

    @app.route("/panel-image")
    def panel_image():
        scene = request.args.get("scene", "").strip() or "comic book panel"
        dialogue = request.args.get("dialogue", "").strip()
        image_prompt = request.args.get("image_prompt", "").strip()
        image = render_image(scene, dialogue, image_prompt)
        return image_response(image)

    @app.route("/download-pdf", methods=["POST"])
    def download_pdf():
        story = request.form.get("story", "").strip()
        panels = collect_panels_from_form(request.form)

        if not panels:
            return render_template(
                "index.html",
                panels=[],
                story=story,
                export_error="Generate a comic first, then download the PDF.",
            )

        try:
            pdf_buffer = build_comic_pdf(panels)
        except Exception as error:
            panel_views = []
            for panel in panels:
                scene = panel.get("scene", "")
                dialogue = panel.get("dialogue", "")
                image_prompt = panel.get("image_prompt", "")
                panel_views.append(
                    {
                        "scene": scene,
                        "dialogue": dialogue,
                        "image_prompt": image_prompt,
                        "image": generate_image(scene, dialogue, image_prompt),
                        "error": None,
                    }
                )

            return render_template(
                "index.html",
                panels=panel_views,
                story=story,
                export_error=str(error),
            )

        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name="comic-page.pdf",
            mimetype="application/pdf",
        )

    return app
