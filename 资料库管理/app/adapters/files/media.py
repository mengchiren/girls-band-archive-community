"""读取资料库旁的媒体登记，按登记打开本地人物图。"""
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


DIRECTORY = "06_歌曲与人物图片"
WORLDS = ("BD", "KON", "GBC", "BTR")
PREVIEW_HOST = "audio-ssl.itunes.apple.com"
MUSIC_CATEGORIES = frozenset(("原创", "翻唱", "原声", "角色歌", "其他"))
LINK_KINDS = frozenset(("试听", "播放", "MV", "现场", "发行", "资料"))
PORTRAIT_KINDS = frozenset(("立绘", "头像", "合照", "剧照", "漫画"))
IMAGE_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
}
PERSON_ID = re.compile(r"(?:BD|KON|GBC|BTR)-CHAR-[0-9]{4}")
STORY_SONG_ID = re.compile(r"(?:BD|KON|GBC|BTR)-SONG-[0-9]{4}")
MUSIC_ID = re.compile(r"(?:BD|KON|GBC|BTR)-MUSIC-[0-9]{5}")
IMAGE_FILE = re.compile(r"(?:BD|KON|GBC|BTR)-CHAR-[0-9]{4}-[0-9]{2,}\.(?:png|jpe?g|gif|webp)")
SHA256 = re.compile(r"[0-9a-f]{64}")


def https_url(value):
    if not isinstance(value, str) or any(ord(char) <= 32 or char == "\\" for char in value):
        return None
    try:
        url = urlsplit(value)
        if url.scheme == "https" and url.hostname and url.username is None and url.port is None:
            return url
    except ValueError:
        pass
    return None


def matches_id(value, pattern, world):
    return isinstance(value, str) and pattern.fullmatch(value) and value.startswith(world + "-")


def require_fields(row, fields, at):
    for field, expected in fields.items():
        if field not in row or type(row[field]) is not expected:
            raise ValueError(f"{at} 的 {field} 应为 {expected.__name__}")


def unique_keys(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("JSON 对象含重复字段")
    return row


def image_kind(header):
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return "image/webp"
    return None


class MediaFiles:
    def __init__(self, root: Path):
        self.root = root.absolute()

    def portrait_folder(self, world):
        return self.root / "人物图片" / world

    def portrait_index(self, world):
        return self.portrait_folder(world) / "index.json"

    def music_index(self, world):
        return self.root / "歌曲" / f"{world}.json"

    def read_rows(self, path):
        try:
            with path.open(encoding="utf-8-sig") as src:
                rows = json.load(src, object_pairs_hook=unique_keys)
        except FileNotFoundError:
            return []
        except (OSError, ValueError) as exc:
            raise ValueError(f"{path.relative_to(self.root)} 无法读取：{exc}") from exc
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{path.relative_to(self.root)} 应是对象数组")
        return rows

    def portrait_rows(self, world):
        rows = self.read_rows(self.portrait_index(world))
        ids, files = set(), set()
        for i, row in enumerate(rows, 1):
            at = f"人物图片/{world} 第 {i} 项"
            require_fields(row, {"id": str, "name": str, "note": str, "images": list}, at)
            key = row["id"]
            if not matches_id(key, PERSON_ID, world) or key in ids or not row["name"].strip():
                raise ValueError(f"{at} 人物编号重复、归属有误或姓名为空：{key}")
            if not row["images"] and not row["note"].strip():
                raise ValueError(f"{key} 缺图说明为空")
            ids.add(key)
            for image in row["images"]:
                if not isinstance(image, dict):
                    raise ValueError(f"{key} 图片登记应为对象")
                require_fields(image, {"file": str, "source": str, "url": str, "credit": str,
                                       "kind": str, "official": bool, "note": str,
                                       "width": int, "height": int, "sha256": str}, key)
                file = image["file"]
                if not IMAGE_FILE.fullmatch(file) or not file.startswith(key + "-") or file in files:
                    raise ValueError(f"{key} 图片文件名重复或归属有误：{file}")
                if (image["kind"] not in PORTRAIT_KINDS or not image["credit"].strip()
                        or not https_url(image["source"]) or not https_url(image["url"])
                        or image["width"] <= 0 or image["height"] <= 0
                        or not SHA256.fullmatch(image["sha256"])):
                    raise ValueError(f"{key} 图片分类、尺寸、出处或摘要无效：{file}")
                files.add(file)
        return rows

    def portraits(self):
        return [
            {**row, "images": [{**image, "src": f"/media/portraits/{world}/{image['file']}"}
                               for image in row["images"]]}
            for world in WORLDS for row in self.portrait_rows(world)
        ]

    def portrait_file(self, world, file):
        if world not in WORLDS or not matches_id(file, IMAGE_FILE, world):
            return None
        paths = {image["file"] for row in self.portrait_rows(world) for image in row["images"]}
        if file not in paths:
            return None
        return self.verify_image_type(world, file)

    def verify_image_type(self, world, file):
        path = self.portrait_folder(world) / file
        try:
            if path.resolve(strict=True) != path or not path.is_file():
                return None
            with path.open("rb") as src:
                mime = image_kind(src.read(12))
            if mime and mime == IMAGE_TYPES.get(path.suffix):
                return path, mime
        except (OSError, RuntimeError, ValueError):
            return None
        return None

    def music_rows(self, world):
        rows = self.read_rows(self.music_index(world))
        ids = set()
        for i, row in enumerate(rows, 1):
            at = f"歌曲/{world} 第 {i} 项"
            require_fields(row, {"id": str, "world": str, "title": str, "artist": str,
                                 "category": str, "aliases": list, "version": str, "release": str,
                                 "date": str, "lyrics": str, "composer": str, "arranger": str,
                                 "note": str, "songIds": list, "links": list}, at)
            key = row["id"]
            if not matches_id(key, MUSIC_ID, world) or row["world"] != world or key in ids:
                raise ValueError(f"{at} 曲目编号重复或归属有误：{key}")
            if not row["title"].strip() or row["category"] not in MUSIC_CATEGORIES:
                raise ValueError(f"{key} 曲名或分类无效")
            for field in ("aliases", "songIds"):
                values = row[field]
                if any(not isinstance(value, str) or not value.strip() for value in values):
                    raise ValueError(f"{key} {field} 应为非空字符串数组")
                if len(set(values)) != len(values):
                    raise ValueError(f"{key} {field} 有重复项")
            if any(not matches_id(ref, STORY_SONG_ID, world) for ref in row["songIds"]):
                raise ValueError(f"{key} 引用的剧情歌曲编号格式或归属有误")
            links = set()
            for link in row["links"]:
                if not isinstance(link, dict):
                    raise ValueError(f"{key} 的入口应为对象")
                require_fields(link, {"kind": str, "label": str, "url": str, "official": bool}, key)
                link_key = (link["kind"], link["url"])
                if (link["kind"] not in LINK_KINDS or not link["label"].strip()
                        or not https_url(link["url"]) or link_key in links):
                    raise ValueError(f"{key} 入口类别、标题、URL 无效或重复：{link['url']}")
                links.add(link_key)
            ids.add(key)
        return rows

    def music(self):
        return [row for world in WORLDS for row in self.music_rows(world)]
