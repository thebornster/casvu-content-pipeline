from PIL import Image, ImageDraw
import requests
from io import BytesIO

def generate_base_image(prompt: str) -> Image.Image:
    """
    Generates a base image. Currently a dummy function that returns a solid color.
    This will be replaced with a call to an AI image generation API.
    """
    # Dummy implementation: returns a solid light grey background
    base_image = Image.new('RGB', (800, 800), color=(240, 240, 240))
    return base_image

def apply_brand_identity(base_image: Image.Image, logo_url: str, brand_color_hex: str) -> Image.Image:
    """
    Applies a brand's logo and color border to a base image.
    """
    try:
        # Download the logo
        response = requests.get(logo_url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        response.raise_for_status()  # Raise an exception for bad status codes
        logo_bytes = BytesIO(response.content)
        
        # Open, convert to RGBA for transparency, and resize the logo
        with Image.open(logo_bytes).convert('RGBA') as logo:
            logo_width, logo_height = logo.size
            aspect_ratio = logo_height / logo_width
            new_width = 200
            new_height = int(new_width * aspect_ratio)
            resized_logo = logo.resize((new_width, new_height))

            # Calculate position for bottom-right corner
            paste_position = (
                base_image.width - new_width,
                base_image.height - new_height
            )
            
            # Paste the logo using its own alpha channel as a mask
            base_image.paste(resized_logo, paste_position, resized_logo)

    except requests.exceptions.RequestException as e:
        print(f"Error downloading logo: {e}")
        # Continue without the logo if it fails to download
    
    # Draw a border using the brand color
    draw = ImageDraw.Draw(base_image)
    border_width = 10
    draw.rectangle(
        [0, 0, base_image.width, base_image.height],
        outline=brand_color_hex,
        width=border_width
    )
    
    return base_image

def create_promo_asset(prompt: str, logo_url: str, brand_color_hex: str) -> str:
    """
    Master function to generate a promotional image with branding.
    
    1. Generates a base image from a prompt.
    2. Applies brand logo and colors.
    3. Saves the final asset to a file.
    
    Returns the file path of the saved image.
    """
    # Step 1: Generate the base image
    base_image = generate_base_image(prompt)
    
    # Step 2: Apply branding
    final_image = apply_brand_identity(base_image, logo_url, brand_color_hex)
    
    # Step 3: Save the final image
    output_path = "final_promo.png"
    final_image.save(output_path)
    
    return output_path
