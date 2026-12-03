
import json
import re

import torch
from PIL import Image
from transformers import AutoProcessor, AutoModelForImageTextToText

MODEL_ID = "HuggingFaceTB/SmolVLM-256M-Instruct"

processor = None
model = None
device = None


def load_vlm():
    """Load SmolVLM on NVIDIA GPU or CPU."""
    global processor, model, device

    if model is not None:
        return processor, model

    print("Loading Hugging Face Vision Model...")

    try:
        device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        dtype = torch.float16 if device.type == "cuda" else torch.float32

        processor = AutoProcessor.from_pretrained(MODEL_ID)

        model = AutoModelForImageTextToText.from_pretrained(
            MODEL_ID,
            torch_dtype=dtype,
            low_cpu_mem_usage=True
        )

        model.to(device)
        model.eval()

        print("Vision model loaded successfully!")
        return processor, model

    except Exception as error:
        processor = None
        model = None
        device = None
        raise RuntimeError(f"Model loading failed: {error}") from error


def analyze_image(image):
    """Return a structured security-oriented image analysis."""

    global processor, model, device

    try:
        if isinstance(image, Image.Image):
            pil_image = image.convert("RGB")
        else:
            pil_image = Image.open(image).convert("RGB")

        pil_image.thumbnail((768, 768))

        processor, model = load_vlm()

        prompt = (
            "Describe this security camera image carefully. "
            "Identify the visible people, vehicles, and other objects. "
            "Estimate the number of people only if they are clearly visible. "
            "Describe visible actions without guessing intentions. "
            "Return your answer using exactly these sections: "
            "PEOPLE: "
            "VEHICLES: "
            "OTHER OBJECTS: "
            "ACTIVITY: "
            "SUMMARY: "
            "If a category is not visible, write None. "
            "Do not invent details."
        )

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image"},
                    {"type": "text", "text": prompt}
                ]
            }
        ]

        prompt_text = processor.apply_chat_template(
            messages,
            add_generation_prompt=True
        )

        inputs = processor(
            text=prompt_text,
            images=[pil_image],
            return_tensors="pt"
        ).to(device)

        with torch.inference_mode():
            output = model.generate(
                **inputs,
                max_new_tokens=140,
                do_sample=False,
                repetition_penalty=1.15
            )

        input_length = inputs["input_ids"].shape[1]
        generated_tokens = output[:, input_length:]

        result = processor.batch_decode(
            generated_tokens,
            skip_special_tokens=True
        )[0].strip()

        del inputs, output, generated_tokens

        if device.type == "cuda":
            torch.cuda.empty_cache()

        if not result:
            raise ValueError("The model returned an empty description.")

        return result

    except torch.cuda.OutOfMemoryError as error:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        raise RuntimeError(
            "GPU memory is insufficient. Try a smaller image."
        ) from error

    except Exception as error:
        raise RuntimeError(
            f"Image analysis failed: {error}"
        ) from error


def extract_objects(description):
    """Extract basic object categories from the VLM text."""

    text = description.lower()

    people = []

    # Look for explicit people counts
    count_match = re.search(
        r"\b(\d+)\s+(?:people|persons|person|men|man|women|woman)\b",
        text
    )

    if count_match:
        people_count = int(count_match.group(1))
        people = ["person"] * min(people_count, 20)
    elif any(word in text for word in [
        "person", "people", "man", "men", "woman", "women"
    ]):
        people = ["person"]

    vehicles = []
    for word in ["car", "truck", "van", "suv", "motorcycle", "bus"]:
        if word in text and word not in vehicles:
            vehicles.append(word)

    other_objects = []
    for word in [
        "tree", "plants", "package", "bicycle",
        "animal", "dog", "cat"
    ]:
        if word in text and word not in other_objects:
            other_objects.append(word)

    objects = sorted(set(people + vehicles + other_objects))

    return {
        "people_count": len(people),
        "people": people,
        "vehicles": vehicles,
        "other_objects": other_objects,
        "objects": objects,
        "summary": description
    }


def analyze_image_structured(image):
    """Analyze image and return description plus extracted objects."""

    description = analyze_image(image)
    structured = extract_objects(description)

    return {
        "description": description,
        **structured
    }


def get_vlm_status():
    return {
        "model": MODEL_ID,
        "loaded": model is not None,
        "device": str(device) if device else "Not loaded",
        "cuda_available": torch.cuda.is_available(),
        "gpu": (
            torch.cuda.get_device_name(0)
            if torch.cuda.is_available()
            else "CPU"
        )
    }
