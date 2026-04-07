import json
import re


def extract_json_value(text):
    text = re.sub(r"```(?:json)?", "", text).strip()
    decoder = json.JSONDecoder()

    for index, char in enumerate(text):
        if char not in "[{":
            continue
        try:
            value, _ = decoder.raw_decode(text[index:])
            return value
        except json.JSONDecodeError:
            continue

    raise ValueError("No valid JSON found in Mistral response")


def extract_json(text):
    value = extract_json_value(text)
    if isinstance(value, list):
        return value

    raise ValueError("No valid JSON array found in Mistral response")


def extract_json_object(text):
    value = extract_json_value(text)
    if isinstance(value, dict):
        return value

    raise ValueError("No valid JSON object found in Mistral response")
