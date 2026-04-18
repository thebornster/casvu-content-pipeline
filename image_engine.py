from PIL import Image, ImageDraw, ImageFont
import requests
from io import BytesIO

def _hex_to_rgb(hex_color: str) -> tuple:
    """Converts a hex color string to an (R, G, B) tuple."""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def _get_font(size: int) -> ImageFont.FreeTypeFont:
    """Loads a font at a given size, with a fallback."""
    try:
        # Attempt to load a common system font
        return ImageFont.truetype("C:\\Windows\\Fonts\\arial.ttf", size)
    except IOError:
        # Fallback to default font if the specified font is not found
        print(f"Warning: Arial font not found. Falling back to default font for size {size}.")
        return ImageFont.load_default()

def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> str:
    """Wraps text to fit within a maximum width."""
    lines = []
    words = text.split()
    if not words:
        return ""
        
    current_line = words[0]
    for word in words[1:]:
        # Check width with the new word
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

def create_promo_asset(company_name: str, headline: str, description: str, logo_url: str, primary_color_hex: str, secondary_color_hex: str) -> str:
    """
    Generates an advanced promotional graphic with text, branding, and a gradient background.
    """
    # --- 1. Setup and Configuration ---
    WIDTH, HEIGHT = 1080, 1350
    PADDING = 80
    BORDER_WIDTH = 15
    
    primary_color_rgb = _hex_to_rgb(primary_color_hex)
    secondary_color_rgb = _hex_to_rgb(secondary_color_hex)

    # --- 2. Generate Gradient Base Image ---
    base_image = Image.new('RGB', (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(base_image)
    for y in range(HEIGHT):
        # Calculate gradient ratio
        ratio = y / HEIGHT
        r = int(primary_color_rgb[0] * (1 - ratio) + secondary_color_rgb[0] * ratio)
        g = int(primary_color_rgb[1] * (1 - ratio) + secondary_color_rgb[1] * ratio)
        b = int(primary_color_rgb[2] * (1 - ratio) + secondary_color_rgb[2] * ratio)
        draw.line([(0, y), (WIDTH, y)], fill=(r, g, b))

    # --- 3. Text Layout ---
    # Load fonts
    font_headline = _get_font(80)
    font_description = _get_font(40)
    font_brand = _get_font(30)

    # Wrap text
    max_text_width = WIDTH - (2 * PADDING)
    wrapped_headline = _wrap_text(headline, font_headline, max_text_width)
    wrapped_description = _wrap_text(description, font_description, max_text_width)

    # Draw headline
    headline_bbox = draw.multiline_textbbox((PADDING, PADDING), wrapped_headline, font=font_headline)
    draw.multiline_text(xy=(PADDING, PADDING), text=wrapped_headline, font=font_headline, fill='white')

    # Draw description below headline
    description_y = headline_bbox[3] + 40  # Position description 40px below headline
    draw.multiline_text(xy=(PADDING, description_y), text=wrapped_description, font=font_description, fill=(230, 230, 230))

    # --- 4. Branding Stack (Logo and Company Name) ---
    try:
        response = requests.get(logo_url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        response.raise_for_status()
        logo_bytes = BytesIO(response.content)
        
        with Image.open(logo_bytes).convert('RGBA') as logo:
            logo.thumbnail((250, 250)) # Resize logo to a max width/height of 250px
            
            # Position company name text first
            company_name_bbox = draw.textbbox((0, 0), company_name, font=font_brand)
            company_name_width = company_name_bbox[2] - company_name_bbox[0]
            company_name_x = WIDTH - PADDING - company_name_width
            company_name_y = HEIGHT - PADDING - logo.height - (company_name_bbox[3] - company_name_bbox[1]) - 15
            draw.text((company_name_x, company_name_y), company_name, font=font_brand, fill='white')

            # Position logo below company name
            logo_x = WIDTH - PADDING - logo.width
            logo_y = HEIGHT - PADDING - logo.height
            base_image.paste(logo, (logo_x, logo_y), logo)

    except Exception as e:
        print(f"Error applying logo: {e}. Skipping logo.")
        # Draw company name in corner even if logo fails
        draw.text((WIDTH - PADDING - 150, HEIGHT - PADDING - 40), company_name, font=font_brand, fill='white', anchor="ra")

    # --- 5. Final Touches (Border) ---
    draw.rectangle(
        [0, 0, WIDTH, HEIGHT],
        outline=primary_color_hex,
        width=BORDER_WIDTH
    )

    # --- 6. Save and Return ---
    output_path = "final_promo.png"
    base_image.save(output_path)
    return output_path
