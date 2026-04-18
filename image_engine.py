from PIL import Image, ImageDraw, ImageFont
import requests
from io import BytesIO
from urllib.parse import quote as url_quote

def _hex_to_rgb(hex_color: str) -> tuple:
    """Converts a hex color string to an (R, G, B) tuple."""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def _get_font(style: str, size: int) -> ImageFont.FreeTypeFont:
    """Loads a font at a given size, trying multiple paths with a fallback."""
    font_paths = {
        'headline': ["C:\\Windows\\Fonts\\impact.ttf", "C:\\Windows\\Fonts\\segoeuib.ttf"],
        'description': ["C:\\Windows\\Fonts\\calibri.ttf", "C:\\Windows\\Fonts\\arial.ttf"],
        'brand': ["C:\\Windows\\Fonts\\calibri.ttf", "C:\\Windows\\Fonts\\arial.ttf"]
    }
    
    for path in font_paths.get(style, []):
        try:
            return ImageFont.truetype(path, size)
        except IOError:
            continue
            
    print(f"Warning: Specified fonts for '{style}' not found. Falling back to default font.")
    return ImageFont.load_default()

def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> str:
    """Wraps text to fit within a maximum width."""
    lines = []
    words = text.split()
    if not words:
        return ""
        
    current_line = words[0]
    for word in words[1:]:
        test_line = f"{current_line} {word}"
        bbox = font.getbbox(test_line)
        line_width = bbox[2] - bbox[0]
        
        if line_width <= max_width:
            current_line = test_line
        else:
            lines.append(current_line)
            current_line = word
            
    lines.append(current_line)
    return "\n".join(lines)

def create_promo_asset(company_profile: dict) -> str:
    """
    Generates an advanced promotional graphic from a JSON/dict profile.
    """
    # --- 1. Setup and Configuration ---
    WIDTH, HEIGHT = 1080, 1350
    PADDING = 60
    
    # --- 2. Generate Background Image (Pollinations AI) ---
    prompt_text = f"{company_profile.get('industry', '')} {company_profile.get('campaign_purpose', '')} advertising background, highly cinematic, no text"
    encoded_prompt = url_quote(prompt_text)
    pollinations_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={WIDTH}&height={HEIGHT}&nologo=true"
    
    try:
        response = requests.get(pollinations_url)
        response.raise_for_status()
        base_image = Image.open(BytesIO(response.content))
    except requests.exceptions.RequestException as e:
        print(f"Error fetching from Pollinations AI: {e}. Falling back to solid color.")
        primary_color_rgb = _hex_to_rgb(company_profile.get('primary_color', '#333333'))
        base_image = Image.new('RGBA', (WIDTH, HEIGHT), color=primary_color_rgb)

    # Enforce RGBA Mode
    base_image = base_image.convert('RGBA')

    # --- 3. Create and Apply Readability Overlay ---
    overlay = Image.new('RGBA', base_image.size, (0, 0, 0, 0))
    draw_overlay = ImageDraw.Draw(overlay)
    
    overlay_start_y = int(HEIGHT * 0.4)
    draw_overlay.rectangle(
        [(0, overlay_start_y), (WIDTH, HEIGHT)],
        fill=(0, 0, 0, 150) # Semi-transparent black
    )
    base_image = Image.alpha_composite(base_image, overlay)
    draw = ImageDraw.Draw(base_image)

    # --- 4. Load Fonts ---
    font_headline = _get_font('headline', 80)
    font_description = _get_font('description', 40)
    font_brand = _get_font('brand', 30)

    # --- 5. Dynamic Text Layout ---
    max_text_width = WIDTH - (2 * PADDING)
    wrapped_headline = _wrap_text(company_profile.get('headline', ''), font_headline, max_text_width)
    wrapped_description = _wrap_text(company_profile.get('description', ''), font_description, max_text_width)

    # Calculate total text block height to center it
    headline_bbox = draw.multiline_textbbox((0, 0), wrapped_headline, font=font_headline)
    description_bbox = draw.multiline_textbbox((0, 0), wrapped_description, font=font_description)
    headline_height = headline_bbox[3] - headline_bbox[1]
    description_height = description_bbox[3] - description_bbox[1]
    text_spacing = 30
    total_text_height = headline_height + text_spacing + description_height
    
    # Center the block in the lower-middle
    text_block_center_y = overlay_start_y + (HEIGHT - overlay_start_y) / 2
    headline_y = text_block_center_y - (total_text_height / 2)
    description_y = headline_y + headline_height + text_spacing

    # Draw centered text
    draw.multiline_text((WIDTH / 2, headline_y), wrapped_headline, font=font_headline, fill='white', anchor='ma', align='center')
    draw.multiline_text((WIDTH / 2, description_y), wrapped_description, font=font_description, fill=(230, 230, 230), anchor='ma', align='center')

    # --- 6. Branding Stack ---
    try:
        logo_url = company_profile.get('logo_url', '')
        response = requests.get(logo_url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        response.raise_for_status()
        
        with Image.open(BytesIO(response.content)).convert('RGBA') as logo:
            logo.thumbnail((150, 150))
            
            # Position logo at the bottom center
            logo_y = HEIGHT - PADDING - logo.height
            logo_x = (WIDTH - logo.width) // 2
            base_image.paste(logo, (logo_x, logo_y), logo)
            
            # Position company name above the logo
            company_name_y = logo_y - 15 # 15px spacing
            draw.text((WIDTH / 2, company_name_y), company_profile.get('company_name', ''), font=font_brand, fill='white', anchor='mb')

    except Exception as e:
        print(f"Error applying logo: {e}. Drawing company name only.")
        draw.text((WIDTH / 2, HEIGHT - PADDING), company_profile.get('company_name', ''), font=font_brand, fill='white', anchor='mb')

    # --- 7. Save and Return ---
    final_image = base_image.convert('RGB') # Convert back to RGB for saving as PNG/JPG
    output_path = "final_promo.png"
    final_image.save(output_path)
    return output_path
