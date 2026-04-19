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
    visual_profile: Optional[dict] = None,
) -> dict:
    """
    Generate a marketing visual using Gemini's native image generation.

    Args:
        brand_name: The brand name (for file naming).
        industry: The brand's industry (injected into the prompt for context).
        visual_prompt: A descriptive prompt for the image.
        aspect_ratio: One of "1:1", "16:9", "9:16", "4:3", "3:4".
        save_dir: Optional directory to save the image file. If None, returns base64 only.
        visual_profile: Optional dict with keys "primary_colors", "imagery_style", etc.

    Returns:
        dict with keys: "image_base64", "mime_type", "file_path" (if saved), "prompt_used"
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment.")

    client = genai.Client(api_key=api_key)

    # Convert visual_profile to prompt fragment if available
    brand_rules = ""
    if visual_profile:
        from voice_card.voice_card import VisualProfile
        try:
            vp = VisualProfile.model_validate(visual_profile)
            brand_rules = vp.to_image_prompt_fragment()
        except Exception:
            # Fallback if validation fails
            brand_rules = ""

    # Enhance the prompt with brand context and visual rules
    enhanced_prompt = (
        f"Create a professional, high-quality marketing visual for '{brand_name}', "
        f"a company in the {industry} industry. "
        f"VISUAL DIRECTION: {visual_prompt}. "
        f"BRAND STYLE: {brand_rules if brand_rules else 'Modern, clean, premium feel'}. "
        f"STYLE: No text overlays. Photorealistic quality."
    )

    print(f"🎨 [IMAGE] Generating visual for {brand_name}...")
    print(f"🎨 [IMAGE] Prompt: {enhanced_prompt[:180]}...")

    try:
        # Use Imagen 4.0 for premium marketing visuals
        response = client.models.generate_images(
            model="imagen-4.0-generate-001",
            prompt=enhanced_prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio=aspect_ratio,
            ),
        )
    except Exception as e:
        print(f"❌ [IMAGE] Imagen API Call Failed: {e}")
        raise

    result = {
        "image_base64": None,
        "mime_type": "image/png",
        "file_path": None,
        "prompt_used": enhanced_prompt,
        "caption": None,
    }

    # Parse the Imagen response - it returns a list of image objects
    if not response.generated_images:
        print("⚠️ [IMAGE] No images returned from Imagen.")
        raise RuntimeError("Imagen returned no images.")

    print(f"🎨 [IMAGE] Parsing response (images found: {len(response.generated_images)})")
    
    # Take the first image
    gen_img = response.generated_images[0]
    raw_bytes = gen_img.image.image_bytes
    
    result["image_base64"] = base64.b64encode(raw_bytes).decode("utf-8")

    # Optionally save to disk
    if save_dir:
        try:
            os.makedirs(save_dir, exist_ok=True)
            filename = f"{brand_name.lower().replace(' ', '_')}_{uuid.uuid4().hex[:8]}.png"
            filepath = os.path.join(save_dir, filename)
            with open(filepath, "wb") as f:
                f.write(raw_bytes)
            result["file_path"] = filepath
            print(f"🎨 [IMAGE] Saved to {filepath}")
        except Exception as save_err:
            print(f"⚠️ [IMAGE] Save failed: {save_err}")

    print(f"🎨 [IMAGE] Generation successful for {brand_name}")
    return result


if __name__ == "__main__":
    # Quick standalone test
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

    # Test with mockup visual profile
    mock_vp = {
        "primary_colors": ["#FF0000", "#000000"],
        "imagery_style": "minimalist industrial, gritty red lighting",
        "imagery_avoid": ["nature", "office workers"]
    }

    result = generate_brand_image(
        brand_name="CASVU TEST",
        industry="Marketing Technology",
        visual_prompt="A close-up of a high-tech robotic gear",
        aspect_ratio="16:9",
        visual_profile=mock_vp
    )
    print(f"✅ Image generated. Base64 length: {len(result['image_base64'])}")
    print(f"🎨 Prompt used: {result['prompt_used']}")

