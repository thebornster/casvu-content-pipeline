"""
CASVU Image Generator — Nano Banana (Gemini Native Image Generation)

Uses the google.genai SDK to generate brand-aligned marketing visuals
directly from the Gemini 2.5 Flash Image model.
"""
import os
import base64
import uuid
from typing import Optional

from google import genai
from google.genai import types


def generate_brand_image(
    brand_name: str,
    industry: str,
    visual_prompt: str,
    aspect_ratio: str = "1:1",
    save_dir: Optional[str] = None,
) -> dict:
    """
    Generate a marketing visual using Gemini's native image generation.

    Args:
        brand_name: The brand name (for file naming).
        industry: The brand's industry (injected into the prompt for context).
        visual_prompt: A descriptive prompt for the image.
        aspect_ratio: One of "1:1", "16:9", "9:16", "4:3", "3:4".
        save_dir: Optional directory to save the image file. If None, returns base64 only.

    Returns:
        dict with keys: "image_base64", "mime_type", "file_path" (if saved), "prompt_used"
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment.")

    client = genai.Client(api_key=api_key)

    # Enhance the prompt with brand context
    enhanced_prompt = (
        f"Create a professional, high-quality marketing visual for '{brand_name}', "
        f"a company in the {industry} industry. "
        f"VISUAL DIRECTION: {visual_prompt}. "
        f"STYLE: Modern, clean, premium feel. No text overlays. "
        f"Suitable for social media marketing. Photorealistic quality."
    )

    print(f"🎨 [IMAGE] Generating visual for {brand_name}...")
    print(f"🎨 [IMAGE] Prompt: {enhanced_prompt[:120]}...")

    response = client.models.generate_content(
        model="gemini-2.0-flash-exp",
        contents=enhanced_prompt,
        config=types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"],
            image_config=types.ImageConfig(
                aspect_ratio=aspect_ratio,
            ),
        ),
    )

    result = {
        "image_base64": None,
        "mime_type": None,
        "file_path": None,
        "prompt_used": enhanced_prompt,
        "caption": None,
    }

    # Parse the response — extract image bytes and any caption text
    for part in response.candidates[0].content.parts:
        if part.inline_data is not None:
            raw_bytes = part.inline_data.data
            mime = part.inline_data.mime_type or "image/png"
            result["image_base64"] = base64.b64encode(raw_bytes).decode("utf-8")
            result["mime_type"] = mime

            # Optionally save to disk
            if save_dir:
                os.makedirs(save_dir, exist_ok=True)
                ext = "png" if "png" in mime else "jpg"
                filename = f"{brand_name.lower().replace(' ', '_')}_{uuid.uuid4().hex[:8]}.{ext}"
                filepath = os.path.join(save_dir, filename)
                with open(filepath, "wb") as f:
                    f.write(raw_bytes)
                result["file_path"] = filepath
                print(f"🎨 [IMAGE] Saved to {filepath}")
        elif part.text:
            result["caption"] = part.text

    if not result["image_base64"]:
        raise RuntimeError("Gemini did not return an image in the response.")

    print(f"🎨 [IMAGE] Generation complete for {brand_name}")
    return result


if __name__ == "__main__":
    # Quick standalone test
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

    result = generate_brand_image(
        brand_name="CASVU",
        industry="Marketing Technology",
        visual_prompt="A futuristic dashboard showing content analytics with glowing data visualizations",
        aspect_ratio="16:9",
    )
    print(f"✅ Image generated. Base64 length: {len(result['image_base64'])}")
    if result["caption"]:
        print(f"📝 Caption: {result['caption']}")
