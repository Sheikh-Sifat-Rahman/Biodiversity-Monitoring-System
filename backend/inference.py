import asyncio
import io
import logging
import os
import re
from pathlib import Path
from typing import Any
import numpy as np
import torch
from PIL import Image
from transformers import AutoModelForCausalLM, AutoProcessor
from ultralytics import YOLO

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
CLASSIFIER_MODEL_ID = "microsoft/Florence-2-large"
DEFAULT_DETECTOR_MODEL = "yolov8l.pt"

COCO_ANIMAL_CLASSES = {
    "bird",
    "cat",
    "dog",
    "horse",
    "sheep",
    "cow",
    "elephant",
    "bear",
    "zebra",
    "giraffe",
}

GENERIC_TYPE_MAP: dict[str, str] = {
    "bird": "Bird",
    "cat": "Mammal",
    "dog": "Mammal",
    "horse": "Mammal",
    "sheep": "Mammal",
    "cow": "Mammal",
    "elephant": "Mammal",
    "bear": "Mammal",
    "zebra": "Mammal",
    "giraffe": "Mammal",
}

VQA_PROMPTS: dict[str, str] = {
    "bird": "<VQA>What is the exact bird species shown in this image? Answer with only the common species name.",
    "cat": "<VQA>What is the exact cat or feline species shown in this image? Answer with only the common species name.",
    "dog": "<VQA>What is the exact dog or canine species shown in this image? Answer with only the common species name.",
    "horse": "<VQA>What is the exact horse or equid species shown in this image? Answer with only the common species name.",
    "sheep": "<VQA>What is the exact sheep species shown in this image? Answer with only the common species name.",
    "cow": "<VQA>What is the exact cattle or bovine species shown in this image? Answer with only the common species name.",
    "elephant": "<VQA>What is the exact elephant species shown in this image? Answer with only the common species name.",
    "bear": "<VQA>What is the exact bear species shown in this image? Answer with only the common species name.",
    "zebra": "<VQA>What is the exact zebra species shown in this image? Answer with only the common species name.",
    "giraffe": "<VQA>What is the exact giraffe species shown in this image? Answer with only the common species name.",
}

DEFAULT_VQA_PROMPT = (
    "<VQA>What is the exact wildlife species shown in this image? "
    "Answer with only the common species name."
)


def resolve_device() -> str:
    if torch.cuda.is_available():
        device_name = torch.cuda.get_device_name(0)
        vram_gb = round(
            torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2
        )
        logger.info(
            "CUDA GPU detected: %s (%.2f GB VRAM) — routing models to 'cuda'.",
            device_name,
            vram_gb,
        )
        return "cuda"

    logger.warning(
        "CUDA GPU not available — falling back to CPU inference. "
        "Florence-2-large on CPU will be very slow on 16 GB RAM systems."
    )
    return "cpu"


def resolve_torch_dtype(device: str) -> torch.dtype:
    if device == "cuda":
        return torch.float16
    return torch.float32


def _clean_species_name(raw_text: str, generic_label: str) -> str:
    cleaned = raw_text.strip()

    for prefix in ("Answer:", "Species:", "The species is", "This is a", "This is an"):
        if cleaned.lower().startswith(prefix.lower()):
            cleaned = cleaned[len(prefix):].strip()

    cleaned = re.sub(r"</?[^>]+>", " ", cleaned)
    cleaned = re.sub(r"\bloc_\d+\b", " ", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip("\"'.,;:!?")
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned_lower = cleaned.lower()

    if not cleaned or len(cleaned) > 120:
        return generic_label.capitalize()

    prompt_fragments = {
        "what is the exact",
        "what is exact",
        "shown in this image",
        "answer with only",
    }
    if any(fragment in cleaned_lower for fragment in prompt_fragments):
        return generic_label.capitalize()

    if cleaned_lower in {"unknown", "unclear", "n/a", "none", "animal", "bird", "mammal"}:
        return generic_label.capitalize()

    return cleaned


def _extract_vqa_answer(
    processor: AutoProcessor,
    generated_text: str,
    image_size: tuple[int, int],
) -> str:
    try:
        parsed = processor.post_process_generation(
            generated_text,
            task="<VQA>",
            image_size=image_size,
        )
        if isinstance(parsed, dict):
            if "<VQA>" in parsed:
                return str(parsed["<VQA>"])
            if "answer" in parsed:
                return str(parsed["answer"])
            for value in parsed.values():
                if isinstance(value, str) and value.strip():
                    return value
    except Exception as exc:
        logger.debug("Florence VQA post-process fallback triggered: %s", exc)

    stripped = generated_text.replace("<VQA>", "").replace("</s>", "").strip()
    if stripped:
        return stripped

    return generated_text


def _fallback_classification(generic_label: str, reason: str | None = None) -> dict[str, Any]:
    if reason:
        logger.warning(
            "Falling back to generic label '%s' after classifier error: %s",
            generic_label,
            reason,
        )

    return {
        "specific_species": generic_label.capitalize(),
        "classification_confidence": 0.45,
        "classifier_model": CLASSIFIER_MODEL_ID,
        "raw_classifier_output": "",
    }


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class InferenceEngine:
    _instance: "InferenceEngine | None" = None

    def __new__(cls) -> "InferenceEngine":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return

        self.device = resolve_device()
        self.torch_dtype = resolve_torch_dtype(self.device)
        self.detector_model_name = os.getenv(
            "WILDLIFE_DETECTOR_MODEL",
            DEFAULT_DETECTOR_MODEL,
        )
        self.detector_model_path = BASE_DIR / self.detector_model_name
        self.classifier_enabled = _env_flag(
            "WILDLIFE_ENABLE_CLASSIFIER",
            default=self.device == "cuda",
        )

        logger.info(
            "Loading Stage 1 detector: %s on '%s'...",
            self.detector_model_path,
            self.device,
        )
        self.detector = YOLO(str(self.detector_model_path))
        self.detector.to(self.device)

        self.classifier_processor = None
        self.classifier_model = None

        if self.classifier_enabled:
            logger.info(
                "Loading Stage 2 classifier: %s on '%s' (dtype=%s)...",
                CLASSIFIER_MODEL_ID,
                self.device,
                self.torch_dtype,
            )
            self.classifier_processor = AutoProcessor.from_pretrained(
                CLASSIFIER_MODEL_ID,
                trust_remote_code=True,
            )
            self.classifier_model = AutoModelForCausalLM.from_pretrained(
                CLASSIFIER_MODEL_ID,
                torch_dtype=self.torch_dtype,
                trust_remote_code=True,
                low_cpu_mem_usage=True,
            )
            self.classifier_model.to(self.device)
            self.classifier_model.eval()
        else:
            logger.warning(
                "Stage 2 classifier disabled. Set WILDLIFE_ENABLE_CLASSIFIER=true "
                "to enable Florence species classification."
            )

        if self.device == "cuda":
            torch.cuda.empty_cache()

        self._initialized = True
        if self.classifier_enabled:
            logger.info(
                "Dual-stage pipeline ready — Stage 1: YOLO detection, "
                "Stage 2: Florence-2-large species classification."
            )
        else:
            logger.info(
                "Generic wildlife pipeline ready — YOLO detection with classifier fallback labels."
            )

    @property
    def device_info(self) -> dict[str, Any]:
        info: dict[str, Any] = {
            "device": self.device,
            "cuda_available": torch.cuda.is_available(),
            "detector_model": self.detector_model_name,
            "classifier_model": CLASSIFIER_MODEL_ID,
            "classifier_enabled": self.classifier_enabled,
            "pipeline": (
                "yolo-florence2-two-stage"
                if self.classifier_enabled
                else "yolo-generic-wildlife"
            ),
            "torch_dtype": str(self.torch_dtype),
        }
        if torch.cuda.is_available():
            info["gpu_name"] = torch.cuda.get_device_name(0)
            info["gpu_memory_gb"] = round(
                torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2
            )
        return info

    def _crop_detection_region(
        self,
        image: Image.Image,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
    ) -> Image.Image:
        image_width, image_height = image.size
        left = max(0, int(x1))
        top = max(0, int(y1))
        right = min(image_width, int(x2))
        bottom = min(image_height, int(y2))

        if right <= left or bottom <= top:
            return image.copy()

        return image.crop((left, top, right, bottom))

    def classify_specific_species(
        self,
        cropped_img: Image.Image,
        generic_label: str,
    ) -> dict[str, Any]:
        """
        Stage 2: Pass a cropped detection region through Florence-2-large VQA
        to resolve the exact wildlife species name.
        """
        prompt = VQA_PROMPTS.get(generic_label, DEFAULT_VQA_PROMPT)
        crop_width, crop_height = cropped_img.size

        if not self.classifier_enabled:
            return _fallback_classification(generic_label)

        if self.classifier_processor is None or self.classifier_model is None:
            return _fallback_classification(generic_label, "classifier not loaded")

        if crop_width < 16 or crop_height < 16:
            return {
                "specific_species": generic_label.capitalize(),
                "classification_confidence": 0.0,
                "classifier_model": CLASSIFIER_MODEL_ID,
            }

        inputs = self.classifier_processor(
            text=prompt,
            images=cropped_img,
            return_tensors="pt",
        )

        model_inputs: dict[str, Any] = {}
        for key, value in inputs.items():
            if isinstance(value, torch.Tensor):
                tensor = value.to(self.device)
                if key == "pixel_values" and self.device == "cuda":
                    tensor = tensor.to(self.torch_dtype)
                model_inputs[key] = tensor
            else:
                model_inputs[key] = value

        with torch.inference_mode():
            generated_ids = self.classifier_model.generate(
                input_ids=model_inputs["input_ids"],
                pixel_values=model_inputs["pixel_values"],
                max_new_tokens=64,
                num_beams=3,
                do_sample=False,
                use_cache=True,
            )

        generated_text = self.classifier_processor.batch_decode(
            generated_ids,
            skip_special_tokens=False,
        )[0]

        raw_answer = _extract_vqa_answer(
            self.classifier_processor,
            generated_text,
            (crop_width, crop_height),
        )
        specific_species = _clean_species_name(raw_answer, generic_label)

        classification_confidence = 0.82
        if specific_species.lower() == generic_label.lower():
            classification_confidence = 0.45
        elif len(specific_species.split()) >= 2:
            classification_confidence = 0.88

        if self.device == "cuda":
            torch.cuda.empty_cache()

        return {
            "specific_species": specific_species,
            "classification_confidence": round(classification_confidence, 4),
            "classifier_model": CLASSIFIER_MODEL_ID,
            "raw_classifier_output": raw_answer,
        }

    def predict_image(
        self,
        image_bytes: bytes,
        animals_only: bool = False,
    ) -> list[dict[str, Any]]:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        image_array = np.array(image)
        image_width, image_height = image.size

        results = self.detector.predict(
            source=image_array,
            verbose=False,
            conf=0.25,
            device=self.device,
        )

        detections: list[dict[str, Any]] = []

        for result in results:
            if result.boxes is None:
                continue

            for box in result.boxes:
                class_id = int(box.cls[0])
                generic_label = self.detector.names[class_id]
                detection_confidence = float(box.conf[0])

                if animals_only and generic_label not in COCO_ANIMAL_CLASSES:
                    continue

                x1, y1, x2, y2 = box.xyxy[0].tolist()
                cropped_region = self._crop_detection_region(image, x1, y1, x2, y2)
                try:
                    classification = self.classify_specific_species(
                        cropped_region,
                        generic_label,
                    )
                except Exception as exc:
                    classification = _fallback_classification(generic_label, str(exc))

                specific_species = classification["specific_species"]
                classification_confidence = classification["classification_confidence"]
                combined_confidence = round(
                    (detection_confidence * 0.55) + (classification_confidence * 0.45),
                    4,
                )

                detections.append(
                    {
                        "box": [
                            round(x1 / image_width, 4),
                            round(y1 / image_height, 4),
                            round(x2 / image_width, 4),
                            round(y2 / image_height, 4),
                        ],
                        "generic_label": generic_label,
                        "generic_type": GENERIC_TYPE_MAP.get(generic_label, "Unknown"),
                        "specific_species": specific_species,
                        "confidence": combined_confidence,
                        "detection_confidence": round(detection_confidence, 4),
                        "classification_confidence": classification_confidence,
                        "classifier_model": classification["classifier_model"],
                    }
                )

        return detections

    async def predict_and_enrich(
        self,
        image_bytes: bytes,
        animals_only: bool = False,
    ) -> list[dict[str, Any]]:
        return await asyncio.to_thread(
            self.predict_image,
            image_bytes,
            animals_only,
        )


def get_inference_engine() -> InferenceEngine:
    return InferenceEngine()
