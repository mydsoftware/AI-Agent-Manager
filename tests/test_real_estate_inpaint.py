import io
from PIL import Image, ImageDraw
import pytest
from real_estate_studio.inpaint_service import RealEstateInpaintService
from real_estate_studio.photo_editor import PhotoEditValidationError
from real_estate_studio.inpaint_workflow import build_inpaint_workflow

class FakeComfy:
    def __init__(self): self.uploads=[]; self.workflow=None
    def upload_image(self, raw, filename, image_type="input"):
        self.uploads.append((raw,filename)); return filename
    def queue_prompt(self, workflow): self.workflow=workflow; return "prompt-1"
    def wait_for_image(self, prompt_id):
        b=io.BytesIO(); Image.new("RGB",(64,64),(120,130,140)).save(b,"PNG"); return b.getvalue(),"out.png"

def png(image):
    b=io.BytesIO(); image.save(b,"PNG"); return b.getvalue()

def source_and_mask(size=(64,64)):
    source=Image.new("RGB",size,(90,100,110))
    mask=Image.new("RGBA",size,(0,0,0,0))
    draw=ImageDraw.Draw(mask); draw.rectangle((12,12,30,30),fill=(255,0,0,220))
    return png(source),png(mask)

def test_inpaint_builds_mask_workflow_and_returns_disclosure(tmp_path):
    client=FakeComfy(); service=RealEstateInpaintService(client,tmp_path)
    image,mask=source_and_mask()
    result=service.inpaint({"image_bytes":image,"mask_bytes":mask,"prompt":"remove the chair"})
    assert result["image_mode"]=="ai_inpaint"
    assert result["review_required"] is True
    assert len(client.uploads)==2
    assert client.workflow["12"]["class_type"]=="VAEEncodeForInpaint"
    assert (tmp_path/result["filename"]).exists()
    assert result["filename"].endswith(".png")
    final_image = Image.open(tmp_path/result["filename"]).convert("RGB")
    assert final_image.getpixel((2, 2)) == (90, 100, 110)
    assert final_image.getpixel((20, 20)) == (120, 130, 140)
    uploaded_mask=Image.open(io.BytesIO(client.uploads[1][0])).convert("RGBA")
    assert uploaded_mask.getpixel((20,20))[3] == 0
    assert uploaded_mask.getpixel((2,2))[3] == 255

def test_inpaint_rejects_empty_mask_and_mismatched_dimensions(tmp_path):
    service=RealEstateInpaintService(FakeComfy(),tmp_path)
    image=png(Image.new("RGB",(64,64)))
    empty=png(Image.new("RGBA",(64,64),(0,0,0,0)))
    with pytest.raises(PhotoEditValidationError):
        service.inpaint({"image_bytes":image,"mask_bytes":empty,"prompt":"remove"})
    _,mask=source_and_mask((32,32))
    with pytest.raises(PhotoEditValidationError):
        service.inpaint({"image_bytes":image,"mask_bytes":mask,"prompt":"remove"})

def test_inpaint_workflow_uses_uploaded_image_and_mask():
    workflow=build_inpaint_workflow("room.png","mask.png","remove the table",denoise=.7,seed=5)
    assert workflow["10"]["inputs"]["image"]=="room.png"
    assert workflow["11"]["inputs"]["image"]=="mask.png"
    assert workflow["3"]["inputs"]["seed"]==5
    assert workflow["3"]["inputs"]["denoise"]==.7

def test_inpaint_rejects_prompt_and_strength_outside_limits(tmp_path):
    service=RealEstateInpaintService(FakeComfy(),tmp_path)
    image,mask=source_and_mask()
    with pytest.raises(PhotoEditValidationError):
        service.inpaint({"image_bytes":image,"mask_bytes":mask,"prompt":" "})
    with pytest.raises(PhotoEditValidationError):
        service.inpaint({"image_bytes":image,"mask_bytes":mask,"prompt":"remove","strength":1.5})
