"""核对媒体登记、P7 原编号与本地图文件，输出 JSON 核账结果。"""
from collections import Counter, defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app")]
from adapters.files.media import DIRECTORY, IMAGE_TYPES, PERSON_ID, PREVIEW_HOST
from adapters.files.media import STORY_SONG_ID, WORLDS, MediaFiles, https_url
from adapters.files.source import Files

LISTEN_KINDS = {"试听": "preview", "MV": "mv", "播放": "play", "现场": "live"}


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def title_key(text):
    return "".join(char for char in normalize(text) if char.isalnum())


def valid_date(text):
    if text == "":
        return True
    if re.fullmatch(r"[0-9]{4}", text):
        return text != "0000"
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        try:
            date.fromisoformat(text)
            return True
        except ValueError:
            pass
    return False


def music_counts(rows):
    counts = dict(versions=len(rows), official_listening=0, no_official_listening=0, inline_preview=0,
                  preview=0, mv=0, play=0, live=0)
    for row in rows:
        listening = [link for link in row["links"] if link["official"] and link["kind"] in LISTEN_KINDS]
        counts["official_listening" if listening else "no_official_listening"] += 1
        for kind in {link["kind"] for link in listening}:
            counts[LISTEN_KINDS[kind]] += 1
        if any(link["kind"] == "试听" and https_url(link["url"]).hostname == PREVIEW_HOST
               for link in listening):
            counts["inline_preview"] += 1
    return counts


def check_media(media, entities):
    errors = []
    people = {row["id"]: row["name"] for row in entities if PERSON_ID.fullmatch(row["id"])}
    story_songs = {row["id"]: row["name"] for row in entities if STORY_SONG_ID.fullmatch(row["id"])}
    seen_people, story_links = set(), set()
    portraits_by_world, music_by_world, all_tracks = {}, {}, []
    image_hashes, all_titles, listen_urls = defaultdict(list), defaultdict(list), defaultdict(list)
    for world in WORLDS:
        portraits, tracks = [], []
        try:
            if not media.portrait_index(world).is_file():
                raise ValueError(f"人物图片/{world}/index.json 缺失")
            portraits = media.portrait_rows(world)
        except ValueError as exc:
            errors.append(str(exc))
        try:
            if not media.music_index(world).is_file():
                raise ValueError(f"歌曲/{world}.json 缺失")
            tracks = media.music_rows(world)
        except ValueError as exc:
            errors.append(str(exc))

        missing_images, variants, images, official_people = [], set(), 0, 0
        for row in portraits:
            key = row["id"]
            seen_people.add(key)
            if people.get(key) != row["name"]:
                errors.append(f"{key} 未登记或姓名不符：{row['name']} / {people.get(key)}")
            if not row["images"]:
                missing_images.append({field: row[field] for field in ("id", "name", "note")})
            official_people += any(item["official"] for item in row["images"])
            for image in row["images"]:
                file = image["file"]
                variants.add(file)
                actual = media.verify_image_type(world, file)
                if actual is None:
                    errors.append(f"{file} 文件缺失、被重定向或类型与扩展名不符")
                    continue
                path, _ = actual
                try:
                    with path.open("rb") as src:
                        sha = hashlib.file_digest(src, "sha256").hexdigest()
                except OSError as exc:
                    errors.append(f"{file} 无法核对摘要：{exc}")
                    continue
                if sha != image["sha256"]:
                    errors.append(f"{file} SHA-256 与登记不符")
                images += 1
                image_hashes[sha].append({"id": key, "file": file, "kind": image["kind"]})
        folder = media.portrait_folder(world)
        extra = sorted(path.name for path in folder.iterdir()
                       if path.suffix.lower() in IMAGE_TYPES and path.name not in variants) if folder.is_dir() else []
        errors.extend(f"{world}/{name} 图片未登记" for name in extra)
        portraits_by_world[world] = dict(records=len(portraits), pictured=len(portraits) - len(missing_images),
                                         official_pictured=official_people, images=images,
                                         missing=missing_images)

        signatures, world_refs, categories = {}, set(), defaultdict(list)
        for row in tracks:
            key = row["id"]
            by_version = tuple(normalize(row[field]) for field in ("title", "artist", "version"))
            if by_version in signatures:
                errors.append(f"{world} 内重复曲目版本：{signatures[by_version]}、{key} {row['title']}")
            signatures[by_version] = key
            if not valid_date(row["date"]):
                errors.append(f"{key} 发行日期无效：{row['date']}")
            titles = {title_key(title) for title in (row["title"], *row["aliases"])}
            for ref in row["songIds"]:
                if ref not in story_songs or title_key(story_songs[ref]) not in titles:
                    errors.append(f"{key} 关联的剧情歌曲未登记，或曲名和别名均不对应：{ref}")
                else:
                    world_refs.add(ref)
            all_titles[title_key(row["title"]) or normalize(row["title"])].append(
                {"world": world, "id": key, "title": row["title"]})
            for link in row["links"]:
                if link["official"] and link["kind"] in LISTEN_KINDS:
                    listen_urls[link["url"]].append({"id": key, "kind": link["kind"]})
            categories[row["category"]].append(row)
        music_by_world[world] = {**music_counts(tracks), "story_song_ids": len(world_refs),
                                "categories": {name: music_counts(rows) for name, rows in sorted(categories.items())}}
        story_links.update(world_refs)
        all_tracks.extend(tracks)

    errors.extend(f"{key} 缺少人物图片登记" for key in sorted(people.keys() - seen_people))
    errors.extend(f"{key} 缺少有效剧情歌曲关联" for key in sorted(story_songs.keys() - story_links))
    shared_portraits = []
    for sha, same in image_hashes.items():
        if len(same) < 2:
            continue
        if len({image["id"] for image in same}) == len(same) and all(image["kind"] == "合照" for image in same):
            shared_portraits.append({"sha256": sha, "images": same})
        else:
            errors.append(f"图片内容重复：{'、'.join(image['file'] for image in same)}")
    cross_world = [rows for rows in all_titles.values() if len({row["world"] for row in rows}) > 1]
    reused_links = [rows for rows in listen_urls.values() if len({row["id"] for row in rows}) > 1]
    return {
        "ok": not errors,
        "errors": errors,
        "portraits": {
            "p7_people": len(people),
            **{field: sum(row[field] for row in portraits_by_world.values())
               for field in ("records", "pictured", "official_pictured", "images")},
            "missing": sum(len(row["missing"]) for row in portraits_by_world.values()),
            "shared_group_photos": shared_portraits,
            "worlds": portraits_by_world,
        },
        "music": {
            "p7_story_songs": len(story_songs),
            "story_song_ids": len(story_links),
            **music_counts(all_tracks),
            "worlds": music_by_world,
            "cross_world_title_groups": cross_world,
            "reused_listening_links": reused_links,
        },
    }


def main():
    try:
        data, _, _, _ = Files(BASE).inputs()
        result = check_media(MediaFiles(BASE.parent / DIRECTORY), data["entities"])
    except (OSError, ValueError, KeyError) as exc:
        print(f"媒体核对失败　{exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(not result["ok"])


if __name__ == "__main__":
    raise SystemExit(main())
