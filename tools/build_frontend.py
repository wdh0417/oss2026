import argparse
import json
import shutil
from pathlib import Path
from urllib.parse import urlparse

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


def build_frontend(api_url: str, output_dir: Path) -> None:
    normalized_url = api_url.rstrip("/")
    if normalized_url:
        parsed_url = urlparse(normalized_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            raise ValueError("API URL must be an absolute HTTP or HTTPS URL.")

    shutil.copytree(FRONTEND_DIR, output_dir)
    config = f"window.CLIPFORGE_API_BASE_URL = {json.dumps(normalized_url)};\n"
    (output_dir / "config.js").write_text(config, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the static ClipForge frontend.")
    parser.add_argument("--api-url", default="", help="Absolute URL of the backend API.")
    parser.add_argument("--output", required=True, type=Path, help="Output directory.")
    args = parser.parse_args()

    try:
        build_frontend(args.api_url, args.output)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
