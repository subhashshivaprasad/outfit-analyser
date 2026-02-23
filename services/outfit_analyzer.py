import os
import json
import base64
import google.generativeai as genai
from PIL import Image
import io

def get_analyzer():
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or api_key == "your_gemini_api_key_here":
        return None
    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-1.5-flash")


ANALYSIS_PROMPT = """
You are an expert fashion stylist and colour theorist. Analyze the outfit in this image.

Return ONLY a valid JSON object with this exact structure (no extra text, no markdown):
{
  "is_match": true or false,
  "match_score": <integer 0-100, where 100 is a perfect match>,
  "detected_items": ["<item 1>", "<item 2>", ...],
  "color_palette": ["<dominant color 1>", "<dominant color 2>", ...],
  "style_category": "<e.g. Casual, Formal, Streetwear, Bohemian, etc.>",
  "style_analysis": "<2-3 sentences analyzing what works or doesn't work about this outfit>",
  "issues": ["<issue 1 if any>", "<issue 2 if any>"],
  "suggestions": "<2-3 specific, actionable improvement suggestions>",
  "suggested_outfit_prompt": "<A vivid, detailed image generation prompt (50-80 words) describing the IMPROVED outfit on a fashion model, e.g. 'A fashion model wearing a fitted navy blue blazer paired with slim-fit light grey chinos, a crisp white Oxford shirt, and brown leather loafers. Studio lighting, clean white background, full-body shot, editorial photography style.'>"
}

Be honest and constructive. If the outfit is great, say so with a high score (80-100) and is_match: true.
If there are clashing colors or style mismatches, reflect that with a lower score and is_match: false.
"""


async def analyze_outfit(image_bytes: bytes, filename: str) -> dict:
    """Analyze an outfit image using Gemini Vision."""
    model = get_analyzer()

    if model is None:
        # Demo mode - return mock data
        return _demo_analysis()

    try:
        # Convert bytes to PIL Image
        img = Image.open(io.BytesIO(image_bytes))

        # Convert to RGB if needed
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")

        response = model.generate_content([ANALYSIS_PROMPT, img])
        raw = response.text.strip()

        # Strip markdown code blocks if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        result = json.loads(raw)
        return result

    except json.JSONDecodeError:
        # Try to extract JSON from response
        try:
            start = response.text.index("{")
            end = response.text.rindex("}") + 1
            result = json.loads(response.text[start:end])
            return result
        except Exception:
            return _demo_analysis()
    except Exception as e:
        print(f"Analysis error: {e}")
        return _demo_analysis()


def _demo_analysis() -> dict:
    """Returns demo data when no API key is configured."""
    return {
        "is_match": False,
        "match_score": 42,
        "detected_items": ["Striped T-shirt", "Plaid trousers", "White sneakers"],
        "color_palette": ["Red", "White", "Green", "Blue"],
        "style_category": "Casual",
        "style_analysis": "The outfit combines two bold patterns — stripes and plaid — which clash visually. While the sneakers are neutral, they don't elevate the look. The color palette is busy with no unifying anchor.",
        "issues": [
            "Mixing two competing patterns (stripes + plaid)",
            "No clear color anchor or neutral base",
            "Proportions feel misaligned"
        ],
        "suggestions": "Replace the plaid trousers with solid-color dark chinos (navy or charcoal) to let the striped top breathe. Add a white pocket square or simple leather belt for polish. Consider swapping sneakers for clean white low-tops.",
        "suggested_outfit_prompt": "A fashion model wearing a navy blue and white striped Breton top tucked into slim-fit charcoal grey chinos, a brown leather belt, and clean white canvas sneakers. Studio lighting, white background, full-body editorial fashion photograph, sharp focus."
    }
