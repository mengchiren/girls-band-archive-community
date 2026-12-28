"""媒体接口与核账在临时目录内运行，不改动正式资料。"""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app")]
from adapters.api.web import create_api
from adapters.files.media import DIRECTORY, WORLDS, MediaFiles
from tools.check_media import check_media

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAACklEQVR4nGMAAQAABQABDQottAAAAABJRU5ErkJggg==")
PNG_NAME = "BD-CHAR-0001-01.png"
PORTRAIT = "/media/portraits/BD/" + PNG_NAME
LINK = "https://audio-ssl.itunes.apple.com/example.m4a"


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def track(world, index, story_number, links):
    return {"id": f"{world}-MUSIC-{index:05d}", "world": world, "title": "同名曲",
            "artist": "同名乐队", "version": "", "release": "专辑", "date": "2026-01-01", "aliases": [],
            "category": "原创", "lyrics": "", "composer": "", "arranger": "", "note": "",
            "songIds": [f"{world}-SONG-{story_number:04d}"], "links": links}


class MediaTests(unittest.TestCase):
    def setUp(self):
        sandbox = TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        self.media = MediaFiles(self.root / DIRECTORY)
        self.image = {
            "file": PNG_NAME, "source": "https://example.invalid/character", "url": "https://example.invalid/image.png",
            "credit": "角色档案", "kind": "立绘", "official": True, "note": "第一张",
            "width": 1, "height": 1, "sha256": hashlib.sha256(PNG).hexdigest(),
        }
        self.person = {"id": "BD-CHAR-0001", "name": "人物", "note": "", "images": [self.image]}
        self.no_image = {"id": "KON-CHAR-0001", "name": "配角", "note": "公开材料待确认", "images": []}
        self.bd_song = track("BD", 1, 1, [
            {"kind": "试听", "label": "官方短试听", "url": LINK, "official": True},
            {"kind": "MV", "label": "官方 MV", "url": "https://example.invalid/bd/video", "official": True},
        ])
        self.kon_song = track("KON", 1, 1, [
            {"kind": "发行", "label": "发行页", "url": "https://example.invalid/kon/cd", "official": True},
        ])
        self.entities = [{key: person[key] for key in ("id", "name")} for person in (self.person, self.no_image)]
        self.entities.extend({"id": song["songIds"][0], "name": song["title"]}
                             for song in (self.bd_song, self.kon_song))
        for world in WORLDS:
            write(self.media.portrait_index(world), [])
            write(self.media.music_index(world), [])
        write(self.media.portrait_index("BD"), [self.person])
        write(self.media.portrait_index("KON"), [self.no_image])
        write(self.media.music_index("BD"), [self.bd_song])
        write(self.media.music_index("KON"), [self.kon_song])
        self.file = self.media.portrait_folder("BD") / PNG_NAME
        self.file.write_bytes(PNG)
        self.catalog = SimpleNamespace(index=SimpleNamespace(library=lambda: {"entities": self.entities}))
        self.app = create_api(self.catalog, self.root, {}, self.media)
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)

    def test_endpoints_and_original_metadata(self):
        portraits = self.client.get("/api/portraits").json()
        self.assertEqual(portraits, [{**self.person, "images": [{**self.image, "src": PORTRAIT}]}, self.no_image])
        self.assertEqual(self.client.get("/api/music").json(), [self.bd_song, self.kon_song])
        response = self.client.get(portraits[0]["images"][0]["src"])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, PNG)
        self.assertEqual(response.headers["content-type"], "image/png")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertIn("img-src 'self' data:;", response.headers["content-security-policy"])
        self.assertIn("media-src 'self' https://audio-ssl.itunes.apple.com;", response.headers["content-security-policy"])
        self.assertEqual(self.client.get("/api/music", headers={"host": "other.invalid"}).status_code, 400)

    def test_allowlisted_filename_only(self):
        (self.file.parent / "BD-CHAR-0001-02.png").write_bytes(PNG)
        for route in ("/media/portraits/XX/" + PNG_NAME,
                      "/media/portraits/KON/" + PNG_NAME,
                      "/media/portraits/BD/BD-CHAR-0001-02.png",
                      "/media/portraits/BD/index.json",
                      "/media/portraits/BD/%2e%2e%2fBD%2f" + PNG_NAME,
                      "/media/portraits/BD/%2e%2e%5cBD%5c" + PNG_NAME,
                      "/media/portraits/BD/" + PNG_NAME + "%3A%3A%24DATA"):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 404)
        self.file.write_bytes(b"<svg>Not a PNG</svg>")
        self.assertEqual(self.client.get(PORTRAIT).status_code, 404)
        self.file.unlink()
        self.assertEqual(self.client.get(PORTRAIT).status_code, 404)

    def test_redirected_file_is_rejected(self):
        if os.name == "nt":
            folder = self.media.portrait_folder("BD")
            outside = self.root / "external"
            folder.rename(outside)
            subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(folder), str(outside)],
                           check=True, capture_output=True)
            self.addCleanup(folder.rmdir)
        else:
            outside = self.root / "external.png"
            self.file.rename(outside)
            self.file.symlink_to(outside)
        self.assertEqual(self.client.get(PORTRAIT).status_code, 404)

    def test_no_media_compatible_and_lazy(self):
        with patch.object(self.media, "music", side_effect=AssertionError), \
                patch.object(self.media, "portraits", side_effect=AssertionError):
            self.assertEqual(self.client.get("/api/library").json(), {"entities": self.entities})
        old = MediaFiles(self.root / "old-backup")
        with TestClient(create_api(self.catalog, self.root, {}, old)) as client:
            self.assertEqual(client.get("/api/portraits").json(), [])
            self.assertEqual(client.get("/api/music").json(), [])
            self.assertEqual(client.get(PORTRAIT).status_code, 404)

    def test_reads_edited_metadata_and_rejects_bad_links(self):
        self.assertEqual(self.client.get("/api/music").json()[0]["note"], "")
        self.bd_song["note"] = "新增来源核对说明"
        write(self.media.music_index("BD"), [self.bd_song])
        self.assertEqual(self.client.get("/api/music").json()[0]["note"], "新增来源核对说明")
        self.bd_song["links"][0]["url"] = "javascript:alert(1)"
        write(self.media.music_index("BD"), [self.bd_song])
        self.assertEqual(self.client.get("/api/music").status_code, 422)
        self.assertEqual(self.client.get("/api/portraits").status_code, 200)

    def test_report_counts_cross_world_titles_and_shared_coverage(self):
        report = check_media(self.media, self.entities)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["portraits"]["p7_people"], 2)
        self.assertEqual(report["portraits"]["missing"], 1)
        music = report["music"]
        self.assertEqual(music["story_song_ids"], 2)
        self.assertEqual(music["inline_preview"], 1)
        self.assertEqual(music["mv"], 1)
        self.assertEqual(music["official_listening"], 1)
        self.assertEqual(music["no_official_listening"], 1)
        self.assertEqual(len(music["cross_world_title_groups"]), 1)
        self.assertEqual({row["world"] for row in music["cross_world_title_groups"][0]}, {"BD", "KON"})

    def test_report_rejects_digest_duplicate_and_wrong_story_song(self):
        self.image["sha256"] = "0" * 64
        write(self.media.portrait_index("BD"), [self.person])
        copy = {**self.bd_song, "id": "BD-MUSIC-00002", "songIds": ["BD-SONG-0002"]}
        write(self.media.music_index("BD"), [self.bd_song, copy])
        report = check_media(self.media, self.entities)
        self.assertFalse(report["ok"])
        for message in ("SHA-256", "重复曲目版本", "BD-SONG-0002"):
            self.assertTrue(any(message in error for error in report["errors"]), report["errors"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
