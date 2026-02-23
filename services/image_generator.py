from __future__ import annotations
from typing import Optional
import os
import base64
import httpx
import google.generativeai as genai
from PIL import Image
import io


NANO_BANANA_BASE_URL = "https://api.nanobananaapi.ai/v1beta"
NANO_BANANA_MODEL = "imagen-nano-banana"


async def generate_outfit_image(prompt: str) -> dict:
    """
    Generate an outfit image using Nano Banana API.
    Falls back to Gemini image generation if Nano Banana key is unavailable.
    Returns: { "image_b64": "<base64 string>", "source": "nano_banana" | "gemini" | "demo" }
    """
    nano_key = os.getenv("NANO_BANANA_API_KEY", "")
    gemini_key = os.getenv("GEMINI_API_KEY", "")

    # Try Nano Banana first
    if nano_key and nano_key != "your_nano_banana_api_key_here":
        result = await _generate_with_nano_banana(prompt, nano_key)
        if result:
            return {"image_b64": result, "source": "nano_banana"}

    # Fallback to Gemini image generation
    if gemini_key and gemini_key != "your_gemini_api_key_here":
        result = await _generate_with_gemini(prompt, gemini_key)
        if result:
            return {"image_b64": result, "source": "gemini"}

    # Demo mode - return a placeholder
    return {"image_b64": _demo_image_b64(), "source": "demo"}


async def _generate_with_nano_banana(prompt: str, api_key: str) -> Optional[str]:
    """Call Nano Banana API to generate an image. Returns base64 string or None."""
    try:
        enhanced_prompt = (
            f"{prompt} High fashion editorial photography. "
            "Clean studio background. Professional lighting. Ultra-detailed."
        )

        payload = {
            "contents": [
                {
                    "parts": [{"text": enhanced_prompt}]
                }
            ],
            "generationConfig": {
                "responseModalities": ["image"],
                "numberOfImages": 1
            }
        }

        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            # Try the standard generate_content endpoint
            url = f"{NANO_BANANA_BASE_URL}/models/{NANO_BANANA_MODEL}:generateContent"
            response = await client.post(url, json=payload, headers=headers)

            if response.status_code == 200:
                data = response.json()
                # Extract image from response
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    for part in parts:
                        if "inlineData" in part:
                            return part["inlineData"]["data"]

            # Try alternate endpoint format
            url2 = f"{NANO_BANANA_BASE_URL}/models/{NANO_BANANA_MODEL}:generateImage"
            payload2 = {
                "prompt": {"text": enhanced_prompt},
                "parameters": {"sampleCount": 1}
            }
            response2 = await client.post(url2, json=payload2, headers=headers)

            if response2.status_code == 200:
                data2 = response2.json()
                predictions = data2.get("predictions", [])
                if predictions:
                    return predictions[0].get("bytesBase64Encoded", None)

    except Exception as e:
        print(f"Nano Banana generation error: {e}")

    return None


async def _generate_with_gemini(prompt: str, api_key: str) -> Optional[str]:
    """Fallback: use Gemini experimental image generation."""
    try:
        genai.configure(api_key=api_key)

        enhanced_prompt = (
            f"{prompt} High fashion editorial photography. "
            "Clean studio background. Professional lighting. Ultra-detailed. Full body shot."
        )

        # Try gemini-2.0-flash-exp image generation
        model = genai.GenerativeModel("gemini-2.0-flash-exp-image-generation")
        response = model.generate_content(
            enhanced_prompt,
            generation_config=genai.GenerationConfig(
                response_modalities=["image"]
            )
        )

        for part in response.candidates[0].content.parts:
            if hasattr(part, "inline_data") and part.inline_data:
                return base64.b64encode(part.inline_data.data).decode("utf-8")

    except Exception as e:
        print(f"Gemini image generation error: {e}")

    return None


def _demo_image_b64() -> str:
    """Generate a simple placeholder gradient image as base64."""
    img = Image.new("RGB", (512, 768), color=(30, 20, 50))

    # Draw a simple gradient fashion silhouette placeholder
    from PIL import ImageDraw, ImageFont
    draw = ImageDraw.Draw(img)

    # Gradient background
    for y in range(768):
        r = int(30 + (y / 768) * 20)
        g = int(20 + (y / 768) * 15)
        b = int(50 + (y / 768) * 40)
        draw.line([(0, y), (512, y)], fill=(r, g, b))

    # Draw placeholder text
    draw.rectangle([106, 100, 406, 650], outline=(180, 150, 255), width=2)
    draw.text(
        (256, 350),
        "✨ Outfit Preview\n\nAdd API keys\nto generate\nreal images",
        fill=(200, 180, 255),
        anchor="mm",
        align="center"
    )
    draw.text(
        (256, 680),
        "Configure NANO_BANANA_API_KEY\nor GEMINI_API_KEY in .env",
        fill=(140, 120, 180),
        anchor="mm",
        align="center"
    )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")
