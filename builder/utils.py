import hashlib
import io
import os
import re
from urllib.parse import urlparse

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

HEX_COLOR_RE = re.compile(r'^#[0-9A-Fa-f]{6}$')


def validate_hex_color(value: str) -> str:
    if value and not HEX_COLOR_RE.match(value.strip()):
        raise ValidationError('Enter a valid 6-digit hex color code (e.g. #7C3AED).')
    return value.strip()


def validate_safe_url(value: str) -> str:
    if not value:
        return value
    parsed = urlparse(value.strip())
    if parsed.scheme.lower() not in ('http', 'https'):
        raise ValidationError('URL must start with http:// or https://.')
    return value.strip()


def validate_and_optimize_image(uploaded_file, max_dimension=(1200, 1200), quality=85):
    """
    Validate an uploaded image using Pillow, preserve its aspect ratio,
    optimize file size, and return a Django ContentFile.
    """
    if not uploaded_file:
        return None

    max_bytes = getattr(settings, 'MAX_IMAGE_UPLOAD_BYTES', 3 * 1024 * 1024)
    if uploaded_file.size > max_bytes:
        raise ValidationError(f'Image file size must not exceed {max_bytes // (1024 * 1024)} MB.')

    allowed_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in allowed_extensions:
        raise ValidationError('Only JPG, JPEG, PNG, and WEBP images are allowed.')

    try:
        uploaded_file.seek(0)
        img = Image.open(uploaded_file)
        img.verify()
        uploaded_file.seek(0)
        img = Image.open(uploaded_file)
    except Exception as exc:
        raise ValidationError('Uploaded file is not a valid image.') from exc

    if img.format not in ('JPEG', 'PNG', 'WEBP'):
        raise ValidationError('Unsupported image format. Please upload JPG, PNG, or WEBP.')

    img = ImageOps.exif_transpose(img)
    # Preserve original aspect ratio while capping max dimensions
    img.thumbnail(max_dimension, Image.Resampling.LANCZOS)

    output = io.BytesIO()
    base_name = os.path.splitext(os.path.basename(uploaded_file.name))[0]
    safe_base = re.sub(r'[^a-zA-Z0-9_-]', '_', base_name)[:60] or 'image'

    if img.format == 'PNG':
        if img.mode not in ('RGB', 'RGBA'):
            img = img.convert('RGBA')
        img.save(output, format='PNG', optimize=True)
        out_name = f'{safe_base}.png'
    elif img.format == 'WEBP':
        if img.mode not in ('RGB', 'RGBA'):
            img = img.convert('RGB')
        img.save(output, format='WEBP', quality=quality, method=6)
        out_name = f'{safe_base}.webp'
    else:
        if img.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if 'A' in img.getbands() else None)
            img = background
        elif img.mode != 'RGB':
            img = img.convert('RGB')
        img.save(output, format='JPEG', quality=quality, optimize=True)
        out_name = f'{safe_base}.jpg'

    output.seek(0)
    return ContentFile(output.read(), name=out_name)


def validate_certificate_file(uploaded_file):
    if not uploaded_file:
        return
    max_bytes = getattr(settings, 'MAX_CERTIFICATE_UPLOAD_BYTES', 5 * 1024 * 1024)
    if uploaded_file.size > max_bytes:
        raise ValidationError(f'Certificate file size must not exceed {max_bytes // (1024 * 1024)} MB.')
    allowed_extensions = {'.pdf', '.png', '.jpg', '.jpeg', '.webp'}
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in allowed_extensions:
        raise ValidationError('Allowed certificate formats: PDF, PNG, JPG, JPEG, WEBP.')


def detect_device_category(user_agent: str) -> str:
    ua = (user_agent or '').lower()
    if not ua:
        return 'other'
    if any(tok in ua for tok in ('ipad', 'tablet', 'kindle', 'silk')) or (
        'android' in ua and 'mobile' not in ua
    ):
        return 'tablet'
    if any(tok in ua for tok in ('mobi', 'iphone', 'ipod', 'android', 'blackberry', 'phone')):
        return 'mobile'
    return 'desktop'


def build_anonymous_visitor_id(request) -> str:
    """Create a privacy-preserving salted hash without storing raw IP addresses."""
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    ip = forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR', '')
    ua = request.META.get('HTTP_USER_AGENT', '')
    raw = f'{ip}|{ua}|{settings.SECRET_KEY[:16]}'
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:32]
