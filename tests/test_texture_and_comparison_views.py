import io
import numpy as np
from PIL import Image
import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from classification.models import FabricImage
from texture_analysis.models import TextureAnalysis


def _swatch(name="tex.jpg", base=(120, 140, 130)):
    arr = np.full((160, 160, 3), base, dtype=np.uint8)
    arr[::6, :, :] = 40
    arr[:, ::6, :] = 60
    buf = io.BytesIO()
    Image.fromarray(arr, mode="RGB").save(buf, format="JPEG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/jpeg")


@pytest.mark.django_db
def test_texture_lab_api_and_comparison_isolation(client, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

    user_a = User.objects.create_user(username="tex_a", password="Password!23")
    user_b = User.objects.create_user(username="tex_b", password="Password!23")

    client.force_login(user_a)
    r_tex = client.post(reverse("texture_analysis:lab"), {"texture_image": _swatch("weave_a.jpg")})
    assert r_tex.status_code == 302
    tex = TextureAnalysis.objects.first()
    assert tex is not None

    api_resp = client.get(reverse("texture_analysis:api_detail", args=[tex.pk]))
    assert api_resp.status_code == 200
    payload = api_resp.json()
    assert "glcm" in payload and "lbp" in payload
    assert payload["source_filename"] == "weave_a.jpg"

    img_a = FabricImage.objects.create(
        uploaded_by=user_a,
        image=_swatch("a.jpg", base=(180, 170, 160)),
        original_filename="a.jpg",
        width=160,
        height=160,
        image_format="JPEG",
    )
    img_b = FabricImage.objects.create(
        uploaded_by=user_a,
        image=_swatch("b.jpg", base=(60, 80, 110)),
        original_filename="b.jpg",
        width=160,
        height=160,
        image_format="JPEG",
    )
    r_cmp = client.post(reverse("comparison:compare"), {"image_a_id": img_a.pk, "image_b_id": img_b.pk})
    assert r_cmp.status_code == 302

    # User B is denied access to User A's texture API record
    client.force_login(user_b)
    assert client.get(reverse("texture_analysis:api_detail", args=[tex.pk])).status_code == 403
