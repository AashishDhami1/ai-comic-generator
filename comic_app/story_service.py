import json
import re

import requests

from .image_service import fallback_image, generate_image
from .json_utils import extract_json_object
from .ollama_client import request_ollama_response


def build_story_prompt(story):
    return f"""
You are a storyboard writer for a local comic generator.

Turn the user's story into EXACTLY 4 comic panels for image generation.
Use the user's actual characters, animals, objects, location, and twist.
Do not reuse generic school-kid examples.

If the story is short, expand it into this 4-beat structure:
1. setup
2. unusual event
3. reaction
4. payoff

Rules:
- Return ONLY valid raw JSON
- No markdown fences
- Keep the same main character appearance across all 4 panels
- Describe only visible traits
- Each "scene" must be short, visual, and specific to the story
- Each "dialogue" must be under 12 words
- Each "image_prompt" must describe only visible things that should be drawn
- Every panel must contain a clear subject, action, facial expression, and setting
- If an animal or fantasy object is important, mention it clearly in the relevant panels
- "art_direction" must only describe drawing style, never page layout, panel borders, or comic strip formatting

Return this exact schema:
{{
  "visual_bible": {{
    "main_character": "",
    "main_character_appearance": "",
    "supporting_characters": [],
    "setting": "",
    "art_direction": ""
  }},
  "panels": [
    {{"scene": "", "dialogue": "", "image_prompt": ""}},
    {{"scene": "", "dialogue": "", "image_prompt": ""}},
    {{"scene": "", "dialogue": "", "image_prompt": ""}},
    {{"scene": "", "dialogue": "", "image_prompt": ""}}
  ]
}}

Story:
{story.strip()}
"""


def request_story_package_from_ollama(story):
    prompt = build_story_prompt(story)
    response_text = request_ollama_response(prompt)
    return extract_json_object(response_text)


def build_consistent_image_prompt(scene, dialogue, raw_image_prompt, story_bible):
    parts = []

    main_character_appearance = story_bible.get("main_character_appearance", "").strip()
    supporting_characters = story_bible.get("supporting_characters", [])
    setting = story_bible.get("setting", "").strip()
    art_direction = story_bible.get("art_direction", "").strip()

    if main_character_appearance:
        parts.append(f"same main character in every panel: {main_character_appearance}")

    if isinstance(supporting_characters, list):
        visible_supporting = [str(item).strip() for item in supporting_characters if str(item).strip()]
        if visible_supporting:
            parts.append("supporting characters: " + "; ".join(visible_supporting[:3]))

    if setting:
        parts.append(f"setting reference: {setting}")

    if art_direction:
        cleaned_art_direction = re.sub(
            r"\b(panel|panels|comic strip|page layout|layout|border|borders|speech bubble|bubbles)\b",
            "",
            art_direction,
            flags=re.IGNORECASE,
        ).strip(" ,.-")
        if cleaned_art_direction:
            parts.append(f"visual style: {cleaned_art_direction}")

    if raw_image_prompt and raw_image_prompt.strip():
        parts.append(raw_image_prompt.strip())
    else:
        parts.append(scene.strip())

    if dialogue and dialogue.strip():
        parts.append(f"visible emotion from line: {dialogue.strip()}")

    return ", ".join(parts)


def build_panel_error(scene, dialogue, image, error):
    return [
        {
            "scene": scene,
            "dialogue": dialogue,
            "image": image,
            "error": error,
        }
    ]


def generate_panels(story):
    if not story or len(story.strip()) < 10:
        return [
            {
                "scene": "Empty story!",
                "dialogue": "Please type a story first!",
                "image_prompt": "A worried manga character holding a blank sign and looking at the reader",
                "image": generate_image(
                    "cartoon character holding blank sign",
                    "Please type a story!",
                    "A worried manga character holding a blank sign and looking at the reader",
                ),
                "error": None,
            }
        ]

    try:
        story_package = request_story_package_from_ollama(story)
        story_bible = story_package.get("visual_bible", {})
        data = story_package.get("panels", [])

        if not isinstance(data, list) or len(data) != 4:
            raise ValueError("Generated panels payload must contain exactly 4 panels")

        panels = []
        for item in data:
            scene = item.get("scene", "A cartoon character stands in a scene").strip()
            dialogue = item.get("dialogue", "...").strip()
            raw_image_prompt = item.get("image_prompt", scene).strip()

            if not scene or not raw_image_prompt:
                raise ValueError("Generated panel is missing scene details")

            image_prompt = build_consistent_image_prompt(
                scene,
                dialogue,
                raw_image_prompt,
                story_bible,
            )
            image_url = generate_image(scene, dialogue, image_prompt)

            panels.append(
                {
                    "scene": scene,
                    "dialogue": dialogue,
                    "image_prompt": image_prompt,
                    "raw_image_prompt": raw_image_prompt,
                    "image": image_url,
                    "error": None,
                }
            )

        return panels

    except requests.exceptions.ConnectionError:
        return build_panel_error(
            "Connection Error",
            "Is Ollama running?",
            fallback_image(
                "Ollama connection error",
                "Story generation connection failed",
                "Start Ollama with: ollama serve",
            ),
            "Cannot connect to Ollama. Open a terminal and run: ollama serve",
        )

    except requests.exceptions.Timeout:
        return build_panel_error(
            "Timeout!",
            "That took too long...",
            fallback_image(
                "Ollama timeout",
                "Story generation timed out",
                "Try again, shorten the story, or use a lighter local model",
            ),
            "Ollama took too long. Try again, use a shorter story, or use a lighter local model.",
        )

    except (json.JSONDecodeError, ValueError) as error:
        return build_panel_error(
            "Parse Error",
            "AI gave unexpected output",
            fallback_image(
                "Could not parse Mistral response",
                "Story generation output was invalid",
                "Check the Flask terminal for the raw Ollama response",
            ),
            f"Could not read Mistral's response: {error}",
        )

    except Exception as error:
        return build_panel_error(
            "Unknown Error",
            "Something went wrong!",
            fallback_image(
                "Unknown app error",
                "Story generation failed",
                "Check the Flask terminal for details",
            ),
            str(error),
        )
