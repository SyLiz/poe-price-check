"""Local OpenThai 2.2 OCR for item rows. Model data and labels are pinned separately."""

import json
import re
import unicodedata

import numpy as np
from PIL import Image

from .base import OcrLine, OcrResult, OcrWord
from .thai_assets import load_assets
from ..normalizer import normalize
from ..specials import match_special

_STACK = re.compile(r"([1-9][0-9]{0,2}|[Il|])\s*[xX×]\s*(.+)")
_LEVEL = re.compile(r"(.+?)\s*(?:\((?:เลเวล|level)\s*([1-9][0-9]?)\)|(?:เลเวล|level)\s*([1-9][0-9]?))", re.I)
_LEVELLED = {"Uncut Skill Gem", "Uncut Support Gem", "Uncut Spirit Gem", "Thaumaturgic Flux"}
_THAI = re.compile("[ก-๛]")
_TIER = re.compile(r"(.+?)ชั้น[ก-๛]{0,3}")
_MISSING_COUNT = re.compile(r"[xX×]\s*(.+)")


def _key(label: str) -> str:
    # The English normalizer drops combining marks, which distinguish Thai words.
    label = unicodedata.normalize("NFC", label).replace("ํา", "ำ").replace("’", "'")
    return "".join(label.casefold().split())


class ItemNames:
    def __init__(self, entries):
        self.names = {}
        for english, local in entries.items():
            for label in (english, local):
                key = _key(label)
                if key and self.names.setdefault(key, english) != english:
                    self.names[key] = None  # ambiguous, never guess a price
        # The Thai dictionary has no Omens. Keep this English label on mixed panels.
        omen = "Omen of Sanctification"
        self.names.setdefault(_key(omen), omen)
        self.tiered = {m[1] for key in self.names if (m := _TIER.fullmatch(key))}

    def tier_base(self, text: str) -> str | None:
        stack = _STACK.fullmatch(text.strip())
        if not stack:
            return None
        tier = _TIER.fullmatch(_key(stack[2]))
        return tier[1] if tier and tier[1] in self.tiered else None

    def parse(self, text: str):
        match = _STACK.fullmatch(text.strip())
        if not match:
            return None
        count, name = match.groups()
        level = _LEVEL.fullmatch(name)
        english = self.names.get(_key(level[1] if level else name))
        if not english or (english in _LEVELLED) != bool(level):
            return None
        if level:
            english += " Level " + (level[2] or level[3])
        return int(count) if count.isdigit() else 1, english


def _regions(heat):
    """Group adjacent active 4-pixel tiles in the detector's line probability map."""
    h, w = heat.shape
    mask = heat.reshape(h // 4, 4, w // 4, 4).max(axis=(1, 3)) > .35
    active = set(zip(*np.nonzero(mask)))
    while active:
        y, x = active.pop()
        group = [(int(y), int(x))]
        for y, x in group:
            for tile in ((y, x - 1), (y, x + 1), (y - 1, x), (y + 1, x)):
                if tile in active:
                    active.remove(tile)
                    group.append(tile)
        ys, xs = zip(*group)
        l, r = min(xs) * 4, (max(xs) + 1) * 4
        t, b = min(ys) * 4, (max(ys) + 1) * 4
        if r - l < max(35, 1.7 * (b - t)):
            continue
        yy, xx = np.where(heat[t:b, l:r] > .35)
        yield l + xx.min(), t + yy.min(), l + xx.max() + 1, t + yy.max() + 1


def _decode(scores, alphabet):
    ids = scores.argmax(axis=1)
    # CTC blank = 0. Retain repeated characters separated by a blank.
    keep = (ids != 0) & (ids != np.r_[0, ids[:-1]])
    if not keep.any():
        return "", 0.
    text = "".join(alphabet[i] for i in ids[keep])
    return text.strip(), float(scores.max(axis=1)[keep].mean())


class OpenThaiEngine:
    def __init__(self, progress=None):
        import onnxruntime as ort

        ort.disable_telemetry_events()
        assets = load_assets(progress)
        self.names = ItemNames(json.loads(assets["th.json"])["entries"])
        self.alphabet = ["", *assets["rec_dict.txt"].decode("utf-8").splitlines(), " "]
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.detector, self.reader = (
            ort.InferenceSession(assets[name], options, providers=["CPUExecutionProvider"])
            for name in ("det.onnx", "rec.onnx")
        )
        self.windows = None

    def _boxes(self, image):
        w, h = image.size
        scale = min(1920 / max(w, h), 1.5)
        rw, rh = [max(32, round(n * scale / 32) * 32) for n in (w, h)]
        resized = image.resize((rw, rh), Image.Resampling.BILINEAR)
        pixels = np.asarray(resized, np.float32)[:, :, ::-1] / 255
        pixels -= np.float32([.485, .456, .406])
        pixels /= np.float32([.229, .224, .225])
        batch = pixels.transpose(2, 0, 1)[None]
        heat = self.detector.run(None, {self.detector.get_inputs()[0].name: batch})[0][0, 0]
        for l, t, r, b in _regions(heat):
            yield round(l * w / rw), round(t * h / rh), round(r * w / rw), round(b * h / rh)

    def _read(self, image, box, mode):
        x, y, right, bottom = box
        # Small 1x prefixes can sit outside the detector box. Leave less room on
        # the right to avoid neighbouring icons. Retry with a softer, wider glyph.
        height = bottom - y
        soft = mode == "soft"
        left_pad = round(height * {"wide": 1.5, "tight": .6, "soft": .85}[mode])
        right_pad = round(height * (.85 if soft else .7))
        vertical = round(height * (.7 if soft else .6))
        line = image.crop((max(0, x - left_pad), max(0, y - vertical),
                           min(image.width, right + right_pad), min(image.height, bottom + vertical))).convert("L")
        width = round(48 * line.width / line.height * (1.15 if soft else 1))
        if not 16 <= width <= 3200:
            return "", 0.
        resample = Image.Resampling.BILINEAR if soft else Image.Resampling.LANCZOS
        gray = np.asarray(line.resize((width, 48), resample), np.float32)
        low, high = np.percentile(gray, [3, 90])
        gray = (gray - (low + high) / 2) * (2.2 if soft else 4.) / max(10, high - low)
        pixels = np.clip(gray, -1, 1).astype(np.float32)
        batch = np.repeat(pixels[None, None], 3, axis=1)
        scores = self.reader.run(None, {"x": batch})[0][0]
        return _decode(scores, self.alphabet)

    def recognize(self, capture):
        image = Image.frombytes("RGB", (capture.width, capture.height), capture.pixels, "raw", "BGRX")
        lines = []
        thai = False
        for box in sorted(self._boxes(image), key=lambda b: b[1])[:120]:
            x, y, right, bottom = box
            pending = tier_base = None
            mode = "wide"
            for _ in range(2):
                text, confidence = self._read(image, box, mode)
                has_thai = bool(_THAI.search(text))
                if has_thai and _STACK.fullmatch(text):
                    thai = True
                word = OcrWord(text, x, y, right - x, bottom - y)
                if confidence >= .90 and match_special(text):
                    # Reward categories can have no quantity or market entry.
                    thai |= has_thai
                    pending = OcrLine(text, (word,))
                    break
                parsed = self.names.parse(text) if confidence >= .90 else None
                if parsed:
                    qty, english = parsed
                    # Do not drop a visible tier and quote the base orb on retry.
                    if tier_base is None or self.names.tier_base(text) == tier_base:
                        pending = OcrLine(f"{qty}x {english}", (word,), exact_key=normalize(english))
                    break
                tier_base = self.names.tier_base(text) if confidence >= .90 else None
                if tier_base:
                    pending = OcrLine(text, (word,), hint="ระดับไม่ชัด")
                missing = _MISSING_COUNT.fullmatch(text)
                # Reframe a missing digit instead of assuming that x means 1x.
                mode = "tight" if missing else "soft"
                if has_thai and missing and _key(missing[1]) in self.names.names:
                    thai = True
                if not (has_thai or re.search(r"[xX×]", text[:5])):
                    break
            if pending is not None:
                lines.append(pending)
        # Keep existing English coverage (rumours, names without counts, etc.).
        if not thai:
            if self.windows is None:
                from . import create_default_engine
                try:
                    self.windows = create_default_engine()
                except RuntimeError:
                    if not lines:
                        raise
            if self.windows is not None:
                return self.windows.recognize(capture)
        return OcrResult(tuple(lines))
