"""Fixed, verified resources for the optional offline Thai recognizer."""

import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

from ..config import data_dir
from ..network import read_limited

_MODEL = ("https://huggingface.co/iapp/OpenThai2.2-OCR-Text-20261127/resolve/"
          "81237a7e44cee9588ca31bea0f0abdf0653adcb1/")
_LOCALE = ("https://raw.githubusercontent.com/zixsorus/PoeAncientsPriceHelper/"
           "07480df88b07017804478d1bbe172955ab5f0d98/src/PoeAncientsPriceHelper/locales/th.json")
_FILES = {
    "th.json": (_LOCALE, "39907b863ba4b6bb1754ab194fdfbf3c0dcb898c5f3bb974da77e1b320e6900c"),
    "NOTICE": (_MODEL + "NOTICE", "bf146b77496b7893d28a5900dc7286631c767429240b61ba04aa1d495a86168d"),
    "rec_dict.txt": (_MODEL + "rec_dict.txt", "259ef2636cec0eeae225ae9fd9a63fa9305285650c22d7ec34fe8a82b24c2f1a"),
    "rec.onnx": (_MODEL + "rec.onnx", "82ec89533346faadcb30df96703dad2dd7521de65709e60d83fd9745b8968124"),
    "det.onnx": (_MODEL + "det.onnx", "193bab7a04fca699a6c82e6abb5b81bdb28177f0abd4062552b04908dafb19f8"),
}


class _ModelRedirect(HTTPRedirectHandler):
    """Only Hugging Face can redirect a model request to its download CDN."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        host = target.hostname or ""
        if (req.host == "raw.githubusercontent.com" or target.scheme != "https"
                or target.username is not None or target.port not in (443, None)
                or not (host == "huggingface.co" or host.endswith(".hf.co"))):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def load_assets(progress=None) -> dict[str, bytes]:
    root = Path(data_dir()) / "openthai-2.2"
    root.mkdir(exist_ok=True)
    opener = build_opener(_ModelRedirect())
    assets = {}
    for name, (url, digest) in _FILES.items():
        file = root / name
        limit = 3_000_000 if name.endswith(".onnx") else 65_536
        if file.is_file() and file.stat().st_size <= limit:
            data = file.read_bytes()
            if hashlib.sha256(data).hexdigest() == digest:
                assets[name] = data
                continue
        if progress:
            progress(f"กำลังโหลดข้อมูลภาษาไทย {len(assets) + 1}/{len(_FILES)} …")
        try:
            with opener.open(url, timeout=20) as response:
                data = read_limited(response, limit)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("unexpected file digest")
        except (OSError, ValueError) as exc:
            raise RuntimeError(f"โหลดหรือตรวจสอบ {name} ไม่สำเร็จ ลองอีกครั้งหรือปิด OpenThai ในตั้งค่า") from exc
        with NamedTemporaryFile(dir=root, delete=False) as temp:
            try:
                temp.write(data)
                temp.close()
                os.replace(temp.name, file)
            finally:
                Path(temp.name).unlink(missing_ok=True)
        assets[name] = data
    return assets
