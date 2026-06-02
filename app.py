from __future__ import annotations

import json
import re
import secrets
import unicodedata
from datetime import datetime
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "surprises.json"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
ALLOWED_AUDIO_EXTENSIONS = {"mp3", "wav", "ogg", "m4a"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024


def load_surprises() -> dict:
    if not DATA_FILE.exists():
        return {}
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def save_surprises(surprises: dict) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(
        json.dumps(surprises, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:40] or secrets.token_hex(4)


def parse_lines(value: str) -> list[str]:
    return [line.strip() for line in value.splitlines() if line.strip()]


def save_uploaded_photos(slug: str) -> list[str]:
    photos = []
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    for file in request.files.getlist("photo_files")[:6]:
        if not file or not file.filename:
            continue

        extension = file.filename.rsplit(".", 1)[-1].lower()
        if extension not in ALLOWED_IMAGE_EXTENSIONS:
            continue

        safe_name = secure_filename(file.filename)
        filename = f"{slug}-{secrets.token_hex(4)}-{safe_name}"
        file.save(UPLOAD_DIR / filename)
        photos.append(url_for("static", filename=f"uploads/{filename}"))

    return photos


def save_uploaded_song(slug: str) -> str:
    song = request.files.get("song_file")
    if not song or not song.filename:
        return ""

    extension = song.filename.rsplit(".", 1)[-1].lower()
    if extension not in ALLOWED_AUDIO_EXTENSIONS:
        return ""

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = secure_filename(song.filename)
    filename = f"{slug}-song-{secrets.token_hex(4)}-{safe_name}"
    song.save(UPLOAD_DIR / filename)
    return url_for("static", filename=f"uploads/{filename}")


def music_embed_url(song_url: str) -> str:
    if "open.spotify.com/track/" in song_url:
        return song_url.replace("open.spotify.com/track/", "open.spotify.com/embed/track/")

    youtube_match = re.search(r"(?:youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_-]+)", song_url)
    if youtube_match:
        return f"https://www.youtube.com/embed/{youtube_match.group(1)}"

    return ""


@app.get("/")
def home():
    return render_template("home.html")


@app.post("/create")
def create():
    surprises = load_surprises()

    couple = request.form.get("couple", "").strip() or "Nosso Amor"
    slug_base = slugify(couple)
    slug = slug_base

    while slug in surprises:
        slug = f"{slug_base}-{secrets.token_hex(2)}"

    special_date = request.form.get("special_date", "").strip()
    if special_date:
        try:
            datetime.strptime(special_date, "%Y-%m-%d")
        except ValueError:
            special_date = ""

    uploaded_photos = save_uploaded_photos(slug)
    linked_photos = parse_lines(request.form.get("photos", ""))
    uploaded_song = save_uploaded_song(slug)
    song_url = request.form.get("song_url", "").strip()

    surprises[slug] = {
        "couple": couple,
        "headline": request.form.get("headline", "").strip()
        or "Uma surpresa feita so para voce",
        "message": request.form.get("message", "").strip()
        or "Eu queria transformar um pedacinho do que sinto em uma pagina so nossa.",
        "special_date": special_date,
        "song_url": song_url,
        "song_file": uploaded_song,
        "song_embed": music_embed_url(song_url),
        "photos": (uploaded_photos + linked_photos)[:6],
        "reasons": parse_lines(request.form.get("reasons", ""))[:8],
        "final_cta": request.form.get("final_cta", "").strip()
        or "Aceita viver mais um capitulo comigo?",
        "theme": request.form.get("theme", "rose"),
        "created_at": datetime.utcnow().isoformat(),
    }

    save_surprises(surprises)
    return redirect(url_for("surprise", slug=slug))


@app.get("/s/<slug>")
def surprise(slug: str):
    surprise_data = load_surprises().get(slug)
    if not surprise_data:
        abort(404)
    return render_template("surprise.html", slug=slug, surprise=surprise_data)


if __name__ == "__main__":
    app.run(debug=True)
