"""Catálogo visual local de amplificadores; não instala modelos DSP no pedal."""
from __future__ import annotations
import json, re, shutil, sys
from pathlib import Path
from datetime import datetime

def catalog_dir() -> Path:
    p = Path.home() / "Documents" / "Snow Rock 'n' Roll" / "Amplificadores"
    p.mkdir(parents=True, exist_ok=True)
    (p / "Imagens").mkdir(exist_ok=True)
    return p

def bundled_catalog_dir() -> Path:
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return root / "AmpCatalog"

def _slug(value: str) -> str:
    return re.sub(r"[^\w-]+", "_", value, flags=re.UNICODE).strip("_")[:55] or "amplificador"

def catalog_file() -> Path:
    return catalog_dir() / "catalogo.json"

def load_catalog() -> list[dict]:
    f = catalog_file()
    bundled = bundled_catalog_dir()
    if not f.exists():
        source = bundled / "catalogo.json"
        if source.is_file():
            try:
                shutil.copy2(source, f)
                src_images = bundled / "Imagens"
                dst_images = catalog_dir() / "Imagens"
                if src_images.is_dir():
                    for img in src_images.iterdir():
                        if img.is_file() and not (dst_images / img.name).exists():
                            shutil.copy2(img, dst_images / img.name)
            except OSError:
                pass
    if not f.exists():
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []

def save_catalog(items: list[dict]) -> None:
    catalog_file().write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

def add_amp(name: str, preamp_type: int, image_path: str | None = None) -> dict:
    items = load_catalog()
    key = _slug(name)
    image_name = ""
    if image_path:
        src = Path(image_path)
        if src.is_file():
            image_name = f"{key}_{datetime.now():%Y%m%d%H%M%S}{src.suffix.lower()}"
            shutil.copy2(src, catalog_dir() / "Imagens" / image_name)
    item = {"id": f"{key}_{len(items)+1}", "name": name.strip(), "preamp_type": int(preamp_type),
            "image": image_name, "created_at": datetime.now().isoformat(timespec="seconds")}
    items.append(item)
    save_catalog(items)
    return item

def delete_amp(item_id: str) -> None:
    items = load_catalog()
    kept = []
    for item in items:
        if item.get("id") == item_id:
            image = item.get("image")
            if image:
                (catalog_dir() / "Imagens" / Path(image).name).unlink(missing_ok=True)
        else:
            kept.append(item)
    save_catalog(kept)

def image_for(item: dict) -> Path | None:
    name = item.get("image")
    if not name:
        return None
    local = catalog_dir() / "Imagens" / Path(name).name
    bundled = bundled_catalog_dir() / "Imagens" / Path(name).name
    if local.is_file():
        return local
    if bundled.is_file():
        return bundled
    return None