from pathlib import Path

from flask import Flask, render_template, request

from image_service import image_response, render_image
from story_service import generate_panels


def create_app():
    template_folder = Path(__file__).resolve().parent / "templates"
    app = Flask(__name__, template_folder=str(template_folder))

    @app.route("/", methods=["GET", "POST"])
    def home():
        panels = []
        story = ""

        if request.method == "POST":
            story = request.form.get("story", "").strip()
            panels = generate_panels(story)

        return render_template("index.html", panels=panels, story=story)

    @app.route("/panel-image")
    def panel_image():
        scene = request.args.get("scene", "").strip() or "comic book panel"
        dialogue = request.args.get("dialogue", "").strip()
        image_prompt = request.args.get("image_prompt", "").strip()
        image = render_image(scene, dialogue, image_prompt)
        return image_response(image)

    return app
