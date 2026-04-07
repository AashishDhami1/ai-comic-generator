def collect_panels_from_form(form):
    panels = []

    for index in range(4):
        scene = form.get(f"scene_{index}", "").strip()
        dialogue = form.get(f"dialogue_{index}", "").strip()
        image_prompt = form.get(f"image_prompt_{index}", "").strip()

        if not any((scene, dialogue, image_prompt)):
            continue

        panels.append(
            {
                "scene": scene,
                "dialogue": dialogue,
                "image_prompt": image_prompt,
            }
        )

    return panels
