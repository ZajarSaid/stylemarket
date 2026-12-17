from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageOps
from rest_framework.exceptions import ValidationError


def clean_photo(upload):
    if upload.size > 5 * 1024 * 1024:
        raise ValidationError({"file": ["Choose a photo under 5 MB."]})
    try:
        with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > 16_000_000 or getattr(image, "is_animated", False):
                raise ValueError
            image.thumbnail((1600, 1600))
            pixels = ImageOps.exif_transpose(image).convert("RGBA")
            output = Image.new("RGB", pixels.size, "white")
            output.paste(pixels, mask=pixels.getchannel("A"))
            buffer = BytesIO()
            output.save(buffer, "JPEG", quality=88, optimize=True)
    except (Image.DecompressionBombError, OSError, ValueError, SyntaxError) as exc:
        raise ValidationError({"file": ["Use a still JPEG, PNG or WebP up to 16 megapixels."]}) from exc
    return ContentFile(buffer.getvalue(), name="photo.jpg")
