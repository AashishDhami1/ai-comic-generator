import base64
import hashlib
import json
from io import BytesIO
import time
import urllib.parse

import requests

from .config import (
    DEFAULT_SD_MODEL,
    DEFAULT_VAE_MODEL,
    EASY_DIFFUSION_MODELS_URL,
    EASY_DIFFUSION_URL,
    IMAGE_HEIGHT,
    IMAGE_POLL_INTERVAL_SECONDS,
    IMAGE_STEPS,
    IMAGE_TIMEOUT_SECONDS,
    IMAGE_WIDTH,
)
from .text_utils import escape_xml

_easy_diffusion_models = None
_image_cache = {}


def get_easy_diffusion_models():
    global _easy_diffusion_models

    if _easy_diffusion_models is not None:
        return _easy_diffusion_models

    try:
        response = requests.get(EASY_DIFFUSION_MODELS_URL, timeout=30)
        response.raise_for_status()
        options = response.json().get("options", {})

        sd_model = (options.get("stable-diffusion") or [DEFAULT_SD_MODEL])[0]
        vae_model = (options.get("vae") or [DEFAULT_VAE_MODEL])[0]
        _easy_diffusion_models = (sd_model, vae_model)
    except Exception as error:
        print(f"Could not fetch Easy Diffusion models: {error}")
        _easy_diffusion_models = (DEFAULT_SD_MODEL, DEFAULT_VAE_MODEL)

    return _easy_diffusion_models


def build_image_prompt(scene, dialogue="", image_prompt=""):
    visual_description = image_prompt.strip() if image_prompt and image_prompt.strip() else scene.strip()

    prompt_parts = [
        "story illustration",
        "anime-inspired character art",
        "clear subject and action",
        "readable faces and body pose",
        "cinematic framing",
        "detailed setting",
        "high contrast illustration",
        "no text",
        "no speech bubbles",
        "no comic page layout",
        "no panel borders",
        "not photorealistic",
        f"draw this scene: {visual_description}",
    ]

    if dialogue and dialogue.strip():
        prompt_parts.append(f'show this emotion clearly on the character faces: "{dialogue.strip()}"')

    return ", ".join(prompt_parts)


def generate_image(scene, dialogue="", image_prompt=""):
    scene_param = urllib.parse.quote(scene.strip())
    dialogue_param = urllib.parse.quote((dialogue or "").strip())
    image_prompt_param = urllib.parse.quote((image_prompt or "").strip())
    return f"/panel-image?scene={scene_param}&dialogue={dialogue_param}&image_prompt={image_prompt_param}"


def render_image(scene, dialogue="", image_prompt=""):
    cache_key = hashlib.sha256(f"{scene}\n{dialogue}\n{image_prompt}".encode("utf-8")).hexdigest()

    cached_image = _image_cache.get(cache_key)
    if cached_image:
        return cached_image

    sd_model, _ = get_easy_diffusion_models()
    prompt = build_image_prompt(scene, dialogue, image_prompt)
    seed_source = image_prompt or scene
    seed = int(hashlib.md5((seed_source + dialogue).encode("utf-8")).hexdigest()[:8], 16)
    session_id = f"comic-{seed}"

    payload = {
        "seed": seed,
        "used_random_seed": False,
        "prompt": prompt,
        "negative_prompt": (
            "blurry, low quality, distorted face, extra limbs, bad anatomy, "
            "watermark, realistic photo, full color, bright cartoon colors, "
            "3d render, printed words, speech bubble, comic page, panel borders, "
            "black bars, abstract stripes, repeated lines, empty scene, messy layout, "
            "cropped body, extreme close-up, unreadable scene"
        ),
        "num_outputs": 1,
        "num_inference_steps": IMAGE_STEPS,
        "guidance_scale": 8.0,
        "width": IMAGE_WIDTH,
        "height": IMAGE_HEIGHT,
        "vram_usage_level": "low",
        "sampler_name": "euler_a",
        "use_stable_diffusion_model": sd_model,
        "clip_skip": False,
        "use_vae_model": "",
        "stream_progress_updates": True,
        "stream_image_progress": False,
        "show_only_filtered_image": False,
        "block_nsfw": False,
        "output_format": "png",
        "output_quality": 75,
        "output_lossless": False,
        "metadata_output_format": "none",
        "original_prompt": prompt,
        "active_tags": [],
        "inactive_tags": [],
        "session_id": session_id,
    }

    try:
        response = requests.post(
            f"{EASY_DIFFUSION_URL}/render",
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
        render_data = response.json()

        stream_path = render_data.get("stream")
        if not stream_path:
            print("Easy Diffusion render response missing stream path.")
            print(json.dumps(render_data)[:1200])
            return fallback_image(scene)

        image_data = wait_for_render_result(stream_path)
        if image_data:
            _image_cache[cache_key] = image_data
            return image_data

    except Exception as error:
        print(f"Easy Diffusion image generation failed: {error}")

    return fallback_image(scene)


def wait_for_render_result(stream_path):
    stream_url = f"{EASY_DIFFUSION_URL}{stream_path}"
    deadline = time.time() + IMAGE_TIMEOUT_SECONDS

    while time.time() < deadline:
        try:
            response = requests.get(stream_url, timeout=45)

            if response.status_code == 425:
                time.sleep(IMAGE_POLL_INTERVAL_SECONDS)
                continue

            response.raise_for_status()
            response_text = response.text.strip()

            if not response_text:
                time.sleep(IMAGE_POLL_INTERVAL_SECONDS)
                continue

            for payload in parse_stream_payloads(response_text):
                status = payload.get("status")

                if status == "succeeded":
                    image = extract_image_from_json(payload)
                    if image:
                        return image
                    print("Easy Diffusion succeeded but returned no usable image.")
                    print(json.dumps(payload)[:1200])
                    return None

                if status == "failed":
                    print("Easy Diffusion render failed.")
                    print(json.dumps(payload)[:1200])
                    return None

        except Exception as error:
            print(f"Easy Diffusion stream read failed: {error}")

        time.sleep(IMAGE_POLL_INTERVAL_SECONDS)

    print("Easy Diffusion stream timed out.")
    return None


def parse_stream_payloads(text):
    decoder = json.JSONDecoder()
    index = 0

    while index < len(text):
        while index < len(text) and text[index].isspace():
            index += 1

        if index >= len(text):
            break

        try:
            payload, next_index = decoder.raw_decode(text, index)
        except json.JSONDecodeError:
            break

        if isinstance(payload, dict):
            yield payload

        index = next_index


def extract_image_from_json(payload):
    image = find_image_value(payload)
    if not image:
        return None

    kind, value = image
    if kind == "data":
        return normalize_data_image(value)
    if kind == "path":
        return normalize_path_image(value)
    return None


def find_image_value(payload):
    if isinstance(payload, str) and payload:
        if payload.startswith("data:image/"):
            return ("data", payload)
        if looks_like_image_path(payload):
            return ("path", payload)
        return None

    if isinstance(payload, list):
        for item in payload:
            image = find_image_value(item)
            if image:
                return image
        return None

    if not isinstance(payload, dict):
        return None

    for key in ("data", "image", "base64", "path", "url", "path_abs"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            if value.startswith("data:image/"):
                return ("data", value)
            if looks_like_image_path(value):
                return ("path", value)

    for value in payload.values():
        image = find_image_value(value)
        if image:
            return image

    return None


def normalize_data_image(image):
    if image.startswith("data:image/"):
        return image
    return f"data:image/png;base64,{image}"


def normalize_path_image(path):
    if path.startswith("http://") or path.startswith("https://"):
        return path

    normalized_path = path.replace("\\", "/")
    if normalized_path.startswith("/"):
        return f"{EASY_DIFFUSION_URL}{normalized_path}"

    return f"{EASY_DIFFUSION_URL}/{normalized_path}"


def looks_like_image_path(value):
    lower = value.lower()
    return (
        lower.startswith("http://")
        or lower.startswith("https://")
        or lower.startswith("/")
        or lower.endswith(".png")
        or lower.endswith(".jpg")
        or lower.endswith(".jpeg")
        or lower.endswith(".webp")
    )


def fallback_image(
    scene,
    message="Image generation failed",
    subtitle="Check the Flask terminal for Easy Diffusion details",
):
    safe_scene = escape_xml(scene[:90])
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="512" height="384" viewBox="0 0 512 384">
<rect width="512" height="384" fill="#f6f0d8"/>
<rect x="16" y="16" width="480" height="352" rx="18" fill="#fffdf6" stroke="#111111" stroke-width="4"/>
<text x="256" y="155" text-anchor="middle" font-family="Arial, sans-serif" font-size="24" font-weight="700" fill="#111111">{message}</text>
<text x="256" y="195" text-anchor="middle" font-family="Arial, sans-serif" font-size="15" fill="#444444">{subtitle}</text>
<text x="256" y="245" text-anchor="middle" font-family="Arial, sans-serif" font-size="14" fill="#666666">Scene: {safe_scene}</text>
</svg>"""
    encoded = requests.utils.quote(svg)
    return f"data:image/svg+xml;utf8,{encoded}"


def image_response(image):
    if image.startswith("data:image/"):
        header, encoded_data = image.split(",", 1)
        mime_type = header[5:].split(";")[0]

        if ";base64" in header:
            return requests.models.Response if False else None

    return _build_image_response(image)


def _build_image_response(image):
    from flask import Response

    if image.startswith("data:image/"):
        header, encoded_data = image.split(",", 1)
        mime_type = header[5:].split(";")[0]

        if ";base64" in header:
            return Response(base64.b64decode(encoded_data), mimetype=mime_type)

        return Response(urllib.parse.unquote_to_bytes(encoded_data), mimetype=mime_type)

    try:
        upstream = requests.get(image, timeout=60)
        upstream.raise_for_status()
        content_type = upstream.headers.get("Content-Type", "image/png")
        return Response(upstream.content, mimetype=content_type)
    except Exception as error:
        print(f"Could not proxy image response: {error}")
        fallback = fallback_image("Image response error")
        return _build_image_response(fallback)


def get_image_bytes(scene, dialogue, image_prompt):
    image = render_image(scene, dialogue, image_prompt)

    if image.startswith("data:image/"):
        header, encoded_data = image.split(",", 1)
        if ";base64" in header:
            return BytesIO(base64.b64decode(encoded_data))
        return BytesIO(urllib.parse.unquote_to_bytes(encoded_data))

    response = requests.get(image, timeout=60)
    response.raise_for_status()
    return BytesIO(response.content)
