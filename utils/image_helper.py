from PIL import Image, ImageOps, ImageDraw, ImageFont
import os
import json
import requests
from io import BytesIO

# ===== BASE DIRECTORY =====

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

# ===== ASSETS =====

ASSETS_FOLDER = os.path.join(BASE_DIR, "assets")
ASSETS_IMAGE_FOLDER = os.path.join(ASSETS_FOLDER, "images")
FONTS_FOLDER = os.path.join(ASSETS_FOLDER, "fonts")

# ===== DATA =====

DATA_FOLDER = os.path.join(BASE_DIR, "data")
URLS_JSON = os.path.join(DATA_FOLDER, "urls.json")

# ===== FILES =====

BLANK_IMAGE = os.path.join(
    ASSETS_IMAGE_FOLDER,
    "blank_auction.jpg"
)

NAME_FONT = os.path.join(
    FONTS_FOLDER,
    "American Brewery Rough.ttf"
)

NATIONALITY_FONT = os.path.join(
    FONTS_FOLDER,
    "Super Jello.ttf"
)

PRICE_FONT = os.path.join(
    FONTS_FOLDER,
    "valve bd.otf"
)

# ===== IMAGE SIZE =====

TARGET_SIZE = (1600, 900)

# ===== PLAYER URL CACHE =====

_player_urls_cache = None
_player_urls_mtime = None


def normalize_player_name(name):
    """
    Normalize capitalization and extra whitespace only.
    Does not perform partial matching or spelling correction.
    """
    return " ".join(str(name or "").split()).casefold()


def load_player_urls():
    """
    Load URLs from data/urls.json.

    Expected format:
    {
        "Virat Kohli": "https://example.com/virat.jpg",
        "Mitchell Marsh": "https://example.com/marsh.jpg"
    }
    """
    global _player_urls_cache, _player_urls_mtime

    try:
        if not os.path.isfile(URLS_JSON):
            print("PLAYER URL FILE NOT FOUND:", URLS_JSON)
            _player_urls_cache = {}
            _player_urls_mtime = None
            return {}

        current_mtime = os.path.getmtime(URLS_JSON)

        # Reload if the JSON file has changed.
        if (
            _player_urls_cache is not None
            and _player_urls_mtime == current_mtime
        ):
            return _player_urls_cache

        with open(URLS_JSON, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            print("PLAYER URL JSON ERROR: Expected a JSON object.")
            _player_urls_cache = {}
            _player_urls_mtime = current_mtime
            return {}

        urls = {}

        for name, url in data.items():
            normalized_name = normalize_player_name(name)

            if not normalized_name or not isinstance(url, str):
                continue

            url = url.strip()

            if url.startswith(("https://", "http://")):
                urls[normalized_name] = url

        _player_urls_cache = urls
        _player_urls_mtime = current_mtime

        print(f"PLAYER URLS LOADED: {len(urls)}")

        return urls

    except (OSError, json.JSONDecodeError) as e:
        print("PLAYER URL JSON LOAD FAILED:", repr(e))
        return {}

    except Exception as e:
        print("PLAYER URL ERROR:", repr(e))
        return {}


def get_player_image_url(player_name):
    """Return the URL for an exact normalized player-name match."""
    urls = load_player_urls()
    return urls.get(normalize_player_name(player_name))


# ===== FONT LOADER =====

def load_font(font_path, size):
    try:
        if os.path.exists(font_path):
            return ImageFont.truetype(font_path, size)

    except Exception as e:
        print("FONT ERROR:", repr(e))

    return ImageFont.load_default()


# ===== IMAGE RESIZER =====

def save_resized_image(image, output_path):
    """Resize and save the normal player image."""

    image = ImageOps.fit(
        image.convert("RGB"),
        TARGET_SIZE,
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.5)
    )

    os.makedirs(DATA_FOLDER, exist_ok=True)

    image.save(
        output_path,
        "JPEG",
        quality=95
    )

    return output_path
        

# ===== DYNAMIC PLACEHOLDER =====

def create_placeholder(player_name, country, base_price):
    if not os.path.exists(BLANK_IMAGE):
        print(
            "WARNING: blank_auction.jpg not found:",
            BLANK_IMAGE
        )
        return None

    try:
        image = Image.open(BLANK_IMAGE).convert("RGB")

        image = ImageOps.fit(
            image,
            TARGET_SIZE,
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5)
        )

        draw = ImageDraw.Draw(image)

        # ===== PLAYER NAME =====

        draw.rectangle(
            (180, 80, 1420, 280),
            fill="white"
        )

        image_player_name = str(player_name or "Unknown").upper()
        name_size = 160
        name_font = load_font(NAME_FONT, name_size)

        while name_size >= 35:
            name_font = load_font(NAME_FONT, name_size)

            bbox = draw.textbbox(
                (0, 0),
                image_player_name,
                font=name_font
            )

            width = bbox[2] - bbox[0]

            if width <= 1150:
                break

            name_size -= 5

        bbox = draw.textbbox(
            (0, 0),
            image_player_name,
            font=name_font
        )

        width = bbox[2] - bbox[0]
        x = (TARGET_SIZE[0] - width) // 2

        draw.text(
            (x, 115),
            image_player_name,
            font=name_font,
            fill=(55, 35, 220)
        )

        # ===== NATIONALITY =====

        flags = {
            "India": "🇮🇳",
            "Australia": "🇦🇺",
            "England": "🏴",
            "South Africa": "🇿🇦",
            "New Zealand": "🇳🇿",
            "Sri Lanka": "🇱🇰",
            "Bangladesh": "🇧🇩",
            "Afghanistan": "🇦🇫",
            "Pakistan": "🇵🇰",
            "West Indies": "🌴",
            "Zimbabwe": "🇿🇼",
            "Ireland": "🇮🇪",
            "Nepal": "🇳🇵",
            "United States": "🇺🇸"
        }

        country = str(country or "Unknown")
        flag = flags.get(country, "🌎")

        draw.rectangle(
            (200, 300, 1400, 500),
            fill="white"
        )

        nationality_font = load_font(NATIONALITY_FONT, 130)

        country_bbox = draw.textbbox(
            (0, 0),
            country,
            font=nationality_font
        )

        country_width = country_bbox[2] - country_bbox[0]

        # The default PIL font may not render emoji flags.
        flag_font = ImageFont.load_default()

        flag_bbox = draw.textbbox(
            (0, 0),
            flag,
            font=flag_font
        )

        flag_width = flag_bbox[2] - flag_bbox[0]
        gap = 25

        total_width = country_width + gap + flag_width
        x = (TARGET_SIZE[0] - total_width) // 2

        draw.text(
            (x, 340),
            country,
            font=nationality_font,
            fill="black"
        )

        draw.text(
            (x + country_width + gap, 340),
            flag,
            font=flag_font,
            fill="black"
        )

        # ===== BASE PRICE =====

        try:
            price_text = f"₹{float(base_price):.2f} Cr"
        except (TypeError, ValueError):
            price_text = "Base Price N/A"

        draw.rectangle(
            (200, 520, 1400, 750),
            fill="white"
        )

        price_font = load_font(PRICE_FONT, 140)

        bbox = draw.textbbox(
            (0, 0),
            price_text,
            font=price_font
        )

        width = bbox[2] - bbox[0]
        x = (TARGET_SIZE[0] - width) // 2

        draw.text(
            (x, 570),
            price_text,
            font=price_font,
            fill=(220, 30, 30)
        )

        # ===== SAVE PLACEHOLDER =====

        output_path = os.path.join(
            DATA_FOLDER,
            "temp_auction_placeholder.jpg"
        )

        os.makedirs(DATA_FOLDER, exist_ok=True)

        image.save(
            output_path,
            "JPEG",
            quality=95
        )

        return output_path

    except Exception as e:
        print("PLACEHOLDER CREATION FAILED:", repr(e))
        return None
        
    


# ===== DOWNLOAD URL IMAGE =====

def download_player_image(image_url, output_path):
    """Download and prepare a URL image. Return None if it fails."""
    try:
        response = requests.get(
            image_url,
            timeout=10,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        response.raise_for_status()

        # Verify that the response contains a valid image.
        with Image.open(BytesIO(response.content)) as source:
            source.load()
            image = source.convert("RGB")

        return save_resized_image(image, output_path)

    except Exception as e:
        print("PLAYER IMAGE URL FAILED:", repr(e))
        return None


# ===== PREPARE PLAYER IMAGE =====

def prepare_player_image(
    image_url,
    image_name,
    player_name,
    country,
    base_price
):
    """
    Priority:
    1. Exact player-name URL from urls.json.
    2. Explicit image_url argument, if supplied.
    3. Local image file.
    4. Generated placeholder.
    """

    output_path = os.path.join(
        DATA_FOLDER,
        "temp_auction_image.jpg"
    )

    try:
        # ===== 1ST PRIORITY — URL FROM urls.json =====

        json_url = get_player_image_url(player_name)

        if json_url:
            result = download_player_image(
                json_url,
                output_path
            )

            if result:
                
                return result

        # ===== OPTIONAL URL FROM PLAYER DATA =====

        # Kept for compatibility with older player records.
        # Remove this section if urls.json must be the only URL source.
        if image_url:
            image_url = str(image_url).strip()

            if image_url.startswith(("https://", "http://")):
                result = download_player_image(
                    image_url,
                    output_path
                )

                if result:
                    print(
                        f" "
                    )
                    return result

        # ===== 2ND PRIORITY — LOCAL IMAGE =====

        if image_name:
            image_name = os.path.basename(str(image_name).strip())

            if image_name:
                image_path = os.path.join(
                    ASSETS_IMAGE_FOLDER,
                    image_name
                )

                if os.path.isfile(image_path):
                    try:
                        with Image.open(image_path) as source:
                            source.load()
                            image = source.convert("RGB")

                        result = save_resized_image(
                            image,
                            output_path
                        )

                        
                        return result

                    except Exception as e:
                        print("PLAYER LOCAL IMAGE FAILED:", repr(e))

        # ===== 3RD PRIORITY — PLACEHOLDER =====

        

        return create_placeholder(
            player_name,
            country,
            base_price
        )

    except Exception as e:
        print("PLAYER IMAGE ERROR:", repr(e))

        return create_placeholder(
            player_name,
            country,
            base_price
        )


# ===== COMMAND IMAGE URLS =====

LOGO_IMAGE_URL = (
    "https://i.ibb.co/B5tBrxZV/telegram-image-AQADd-BNr-G7w-EMFZ.jpg"
)

RESUMED_IMAGE_URL = (
    "https://i.ibb.co/SGxLCYs/telegram-image-AQADbh-Nr-G7w-EMFZ.jpg"
)

PAUSED_IMAGE_URL = "https://imgdb.io/i/bLDqVd0.jpg"

SETS_IMAGE_URL = (
    "https://i.ibb.co/9k3CMsdp/telegram-image-AQADb-BNr-G7w-EMFZ.jpg"
)

SQUADS_IPL_IMAGE_URL = (
    "https://i.ibb.co/svBQB2KX/telegram-image-AQADax-Nr-G7w-EMFZ.jpg"
)

AUCTION_STATUS_IMAGE_URL = (
    "https://i.ibb.co/yn3gKYWc/telegram-image-AQADah-Nr-G7w-EMFZ.jpg"
)

HELP_CENTER_IMAGE_URL = (
    "https://i.ibb.co/FkQbvGWD/telegram-image-AQADa-RNr-G7w-EMFZ.jpg"
)

NORMAL_AUCTION_IMAGE_URL = (
    "https://i.ibb.co/k2Spmtw1/telegram-image-AQADa-BNr-G7w-EMFZ.jpg"
)

SQUAD_IMAGE_URL = (
    "https://i.ibb.co/Q7ZSJ2FB/telegram-image-AQADIRRr-G7-Bd-MVZ.jpg"
)

SOLD_IMAGE_URL = "https://imgdb.io/i/SMSPVU4.jpg"

UNSOLD_IMAGE_URL = "https://imgdb.io/i/TJm3Lb4.jpg"
