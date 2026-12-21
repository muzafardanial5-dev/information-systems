import urllib.parse
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CARS_DIR = BASE_DIR / "static" / "images" / "cars"
PARTS_DIR = BASE_DIR / "static" / "images" / "parts"

CAR_FAMILIES = [
    ("toyota_camry", "Toyota Camry car exterior"),
    ("toyota_corolla", "Toyota Corolla car exterior"),
    ("toyota_rav4", "Toyota RAV4 SUV exterior"),
    ("toyota_prado", "Toyota Land Cruiser Prado SUV"),
    ("toyota_lc", "Toyota Land Cruiser SUV"),
    ("toyota_highlander", "Toyota Highlander SUV"),
    ("lexus_rx", "Lexus RX SUV exterior"),
    ("lexus_gx", "Lexus GX SUV exterior"),
    ("lexus_es_is", "Lexus ES sedan exterior"),
    ("hyundai_accent", "Hyundai Accent sedan"),
    ("hyundai_elantra", "Hyundai Elantra sedan"),
    ("hyundai_sonata", "Hyundai Sonata sedan"),
    ("hyundai_tucson", "Hyundai Tucson SUV"),
    ("hyundai_santa_fe", "Hyundai Santa Fe SUV"),
    ("hyundai_creta", "Hyundai Creta SUV"),
    ("kia_rio", "Kia Rio sedan"),
    ("kia_cerato_k5", "Kia K5 sedan"),
    ("kia_sportage", "Kia Sportage SUV"),
    ("kia_sorento", "Kia Sorento SUV"),
    ("chevrolet_cobalt", "Chevrolet Cobalt sedan"),
    ("chevrolet_nexia_lacetti", "Chevrolet Lacetti sedan"),
    ("chevrolet_cruze_malibu", "Chevrolet Malibu sedan"),
    ("chevrolet_onix_tracker", "Chevrolet Tracker SUV"),
    ("vw_polo_golf", "Volkswagen Golf hatchback"),
    ("vw_passat", "Volkswagen Passat sedan"),
    ("vw_tiguan", "Volkswagen Tiguan SUV"),
    ("audi_100_s4_c4", "Audi 100 C4 sedan"),
    ("audi_a4_a6", "Audi A6 sedan"),
    ("bmw_3_5_x5", "BMW 5 series sedan"),
    ("mitsubishi_lancer_outlander", "Mitsubishi Outlander SUV"),
    ("mitsubishi_pajero", "Mitsubishi Pajero SUV"),
    ("nissan_qashqai_xtrail", "Nissan X-Trail SUV"),
    ("subaru_forester_outback", "Subaru Forester SUV"),
    ("byd_chazor_song_han", "BYD Han sedan"),
    ("chery_tiggo_7_8", "Chery Tiggo 8 SUV"),
]

PART_SLUGS = [
    "engine",
    "transmission",
    "suspension",
    "brakes",
    "steering",
    "electrics",
    "fuel_system",
    "cooling",
    "ac_hvac",
    "intake_exhaust",
    "body_safety",
    "electronics",
]


def _write_fallback_svg(path: Path, title: str, subtitle: str, accent: str) -> None:
    safe_t = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    safe_s = subtitle.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="260" viewBox="0 0 640 260">'
        '<rect width="640" height="260" rx="14" fill="#0b101b"/>'
        f'<rect x="1" y="1" width="638" height="258" rx="13" fill="none" stroke="{accent}" stroke-width="2"/>'
        f'<text x="26" y="118" fill="#e6edf7" font-family="system-ui, sans-serif" font-size="20" font-weight="700">{safe_t}</text>'
        f'<text x="26" y="148" fill="#8fa2bf" font-family="monospace" font-size="13">{safe_s}</text>'
        "</svg>"
    )
    path.with_suffix(".svg").write_text(svg, encoding="utf-8")


def _try_download(url: str, dest: Path, timeout: int = 6) -> bool:
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (AutoDiagAssetFetcher/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            data = resp.read()
            if "image/" in ctype and len(data) > 2000:
                dest.write_bytes(data)
                return True
    except Exception:
        return False
    return False

def main() -> None:
    CARS_DIR.mkdir(parents=True, exist_ok=True)
    PARTS_DIR.mkdir(parents=True, exist_ok=True)

    for stem, query in CAR_FAMILIES:
        out_jpg = CARS_DIR / f"{stem}.jpg"
        if out_jpg.exists():
            continue
        q = urllib.parse.quote_plus(query)
        # При необходимости замените URL на ваш проверенный источник изображений
        ok = _try_download(f"https://loremflickr.com/640/260/{q}", out_jpg)
        if not ok:
            _write_fallback_svg(CARS_DIR / stem, stem.replace("_", " ").upper(), query, "#22d3ee")

    for slug in PART_SLUGS:
        out_jpg = PARTS_DIR / f"{slug}.jpg"
        if out_jpg.exists():
            continue
        ok = _try_download(f"https://loremflickr.com/640/240/{slug},car,part", out_jpg)
        if not ok:
            _write_fallback_svg(PARTS_DIR / slug, f"PART: {slug.upper()}", "ALMATY CATALOG", "#10b981")

    print("Готово. Файлы сохранены в static/images/cars и static/images/parts")

if __name__ == "__main__":
    main()