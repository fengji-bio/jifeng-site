"""Validate editable content and normalize links and local images. No dependencies."""

import json
import re
import ipaddress
from datetime import date
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parent
IMAGE_MIME_TYPES = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".gif": "image/gif", ".avif": "image/avif",
    ".svg": "image/svg+xml", ".ico": "image/vnd.microsoft.icon",
}
IMAGE_TYPES = set(IMAGE_MIME_TYPES)
CATEGORIES = {"Research", "AI", "Product", "Learning", "Life"}
ACHIEVEMENT_SCHEMA = {
    "published": bool, "title": str, "when": str, "issuer": str,
    "summary": str, "category": str, "image": str, "imageAlt": str, "redacted": bool,
}

SCHEMA = {
    "name": str, "monogram": str, "description": str,
    "site": {"url": str, "shareImage": str, "shareAlt": str},
    "profile": {
        "published": bool,
        "focus": str, "topic": str, "format": str, "project": str,
        "interests": [str], "experience": str,
    },
    "keywords": [str], "terminal": {"command": str, "lines": [str]},
    "now": [{"published": bool, "label": str, "title": str, "detail": str, "target": str}],
    "journey": [{"published": bool, "when": str, "title": str, "detail": str}],
    "sections": {"writing": str, "video": str, "projects": str},
    "hero": {"kicker": str, "lines": [str]}, "about": [str],
    "portrait": {
        "heroImage": str, "heroFallback": str, "blueprintImage": str,
        "isPlaceholder": bool, "alt": str, "note": str, "kind": str,
    },
    "links": [{"platform": str, "label": str, "url": str, "handle": str}],
    "writing": {
        "feature": {"published": bool, "title": str, "summary": str, "tag": str, "category": str, "date": str, "url": str, "image": str},
        "items": [{"published": bool, "title": str, "tag": str, "category": str, "url": str}],
    },
    "videos": [{"published": bool, "title": str, "summary": str, "tag": str, "medium": str, "url": str, "image": str}],
    "projects": [{"published": bool, "name": str, "description": str, "url": str, "status": str, "image": str, "imageAlt": str, "story": {"question": str, "approach": str, "next": str}}],
    "contact": {
        "line": str, "email": str, "socialUrl": str, "socialLabel": str,
        "qrImage": str, "qrLabel": str,
    },
}


class ContentError(ValueError):
    """A configuration error that can be shown without a traceback."""


def validate(value, schema, path="content"):
    if isinstance(schema, dict):
        if not isinstance(value, dict):
            raise ContentError(f"{path}：应填写对象 {{…}}。")
        for key, child in schema.items():
            if key not in value:
                raise ContentError(f"{path}.{key}：缺少该字段，请保留空字符串或占位文字。")
            validate(value[key], child, f"{path}.{key}")
    elif isinstance(schema, list):
        if not isinstance(value, list):
            raise ContentError(f"{path}：应填写列表 […]。")
        for index, item in enumerate(value):
            validate(item, schema[0], f"{path}[{index}]")
    elif type(value) is not schema:
        expected = "文字（用双引号包围）" if schema is str else "true 或 false"
        raise ContentError(f"{path}：应填写{expected}。")
    elif isinstance(value, str) and re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", value):
        raise ContentError(f"{path}：文字包含无法显示的控制字符。")


def url_value(value, path="url"):
    value = value.strip()
    if not value:
        return ""
    try:
        parsed = urlsplit(value)
        valid = (
            parsed.scheme in {"http", "https"} and parsed.hostname
            and parsed.username is None and parsed.password is None
            and not re.search(r"[\s\\]", value)
        )
        parsed.port  # Access also rejects invalid or out-of-range port numbers.
    except ValueError:
        valid = False
    if not valid:
        raise ContentError(f"{path}：请填写完整的 http:// 或 https:// 地址，或留空。")
    return value


def github_source_url(value, path="sourceUrl"):
    """An optional source link points to a GitHub repository root."""
    value = url_value(value, path)
    if not value:
        return ""
    parsed = urlsplit(value)
    segments = parsed.path.strip("/").split("/")
    if (
        parsed.hostname != "github.com"
        or parsed.port not in {None, 443 if parsed.scheme == "https" else 80}
        or parsed.query or parsed.fragment
        or not re.fullmatch(r"/[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]+/?", parsed.path)
        or len(segments) != 2 or segments[1] in {".", ".."}
    ):
        raise ContentError(f"{path}：请填写 GitHub 仓库根地址，例如 https://github.com/用户名/仓库名，或留空。")
    return value.rstrip("/")


def validate_gallery(data):
    gallery = data.get("gallery", {"collections": [], "relationship": {"title": "", "description": "", "url": ""}})
    validate(gallery, {"collections": [{"id": str, "title": str, "description": str}], "relationship": {"title": str, "description": str, "url": str}}, "gallery")
    identifiers = set()
    for index, collection in enumerate(gallery["collections"]):
        identifier = collection["id"]
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", identifier) or identifier in identifiers or identifier in {"featured", "all"}:
            raise ContentError(f"gallery.collections[{index}].id：请使用不重复的小写英文、数字与短横线，不能使用 all 或 featured。")
        identifiers.add(identifier)
        if not collection["title"].strip() or len(collection["title"]) > 80 or len(collection["description"]) > 500:
            raise ContentError(f"gallery.collections[{index}]：请填写专题名称（80 字以内）和简短说明（500 字以内）。")
    relationship = gallery["relationship"]
    if len(relationship["title"]) > 80 or len(relationship["description"]) > 500:
        raise ContentError("gallery.relationship：请使用简短标题与介绍。")
    value = url_value(relationship["url"], "gallery.relationship.url")
    if value:
        parsed = urlsplit(value)
        host = (parsed.hostname or "").lower().rstrip(".")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ContentError("gallery.relationship.url：请填写不含账号、口令参数或锚点的正式网站地址。")
        try:
            local = not ipaddress.ip_address(host).is_global
        except ValueError:
            local = not host or '.' not in host or host in {"localhost", "example.com", "example.org", "example.net"} or host.endswith((".localhost", ".local", ".internal", ".test", ".example", ".invalid"))
        if local:
            raise ContentError("gallery.relationship.url：请填写正式公网地址；尚未上线时留空。")
        if not relationship["title"].strip() or not relationship["description"].strip():
            raise ContentError("gallery.relationship：设置网站链接时请保留标题和简短介绍。")
    relationship["url"] = value
    for index, item in enumerate(data["videos"]):
        for key, limit in (("collection", 40), ("takenAt", 10), ("location", 120), ("alt", 300)):
            if key in item:
                validate(item[key], str, f"videos[{index}].{key}")
                if len(item[key]) > limit or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", item[key]):
                    raise ContentError(f"videos[{index}].{key}：内容过长或含有不可显示字符。")
        if item.get("collection", "") and item["collection"] not in identifiers:
            raise ContentError(f"videos[{index}].collection：请选择已有专题，或留空。")
        if "featured" in item:
            validate(item["featured"], bool, f"videos[{index}].featured")
        if item.get("takenAt"):
            try:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", item["takenAt"]):
                    raise ValueError
                date.fromisoformat(item["takenAt"])
            except ValueError:
                raise ContentError(f"videos[{index}].takenAt：请填写有效的 YYYY-MM-DD 日期，或留空。") from None


def asset_path(value, path="image"):
    value = value.strip().replace("\\", "/")
    if not value:
        return ""
    try:
        relative = PurePosixPath(value)
        if relative.is_absolute() or relative.parts[0] != "assets" or ".." in relative.parts:
            raise ValueError
        resolved = (ROOT / relative).resolve()
        if not resolved.is_relative_to(ROOT / "assets") or not resolved.is_file():
            raise ValueError
        if resolved.suffix.lower() not in IMAGE_TYPES:
            raise ValueError
    except (OSError, ValueError, IndexError):
        raise ContentError(f"{path}：图片必须存在于 assets/ 内，并使用 PNG、JPG、WebP、GIF、AVIF、SVG 或 ICO 格式。") from None
    return resolved.relative_to(ROOT).as_posix()


def image_url(value):
    return quote(asset_path(value), safe="/-._~")


def configured_images(data, include_drafts=False):
    """Only images referenced by the public site enter its resource allowlist."""
    portrait = data["portrait"]
    return [
        ("portrait.heroImage", portrait["heroImage"]),
        ("portrait.heroFallback", portrait["heroFallback"]),
        ("portrait.blueprintImage", portrait["blueprintImage"]),
        ("portrait.originalImage", portrait.get("originalImage", "")),
        ("site.shareImage", data["site"]["shareImage"]),
        *([("writing.feature.image", data["writing"]["feature"]["image"])] if include_drafts or data["writing"]["feature"]["published"] else []),
        *((f"videos[{i}].image", item["image"]) for i, item in enumerate(data["videos"]) if include_drafts or item["published"]),
        *((f"projects[{i}].image", item["image"]) for i, item in enumerate(data["projects"]) if include_drafts or item["published"]),
        *((f"achievements[{i}].image", item["image"]) for i, item in enumerate(data.get("achievements", [])) if include_drafts or item["published"]),
        ("contact.qrImage", data["contact"]["qrImage"]),
    ]


def load_strings():
    path = ROOT / "data/strings.json"
    try:
        strings = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise ContentError(f"data/strings.json 第 {error.lineno} 行、第 {error.colno} 列：{error.msg}") from None
    except UnicodeDecodeError:
        raise ContentError("data/strings.json：请将文件保存为 UTF-8 编码。") from None
    for lang in ("zh", "en"):
        if lang not in strings or not isinstance(strings[lang], dict):
            raise ContentError(f"data/strings.json：缺少 {lang} 文案。")
        for section in ("ui", "build", "gallery", "js", "meta", "privacy"):
            if not isinstance(strings[lang].get(section), dict):
                raise ContentError(f"data/strings.json：{lang} 缺少 {section} 小节。")
    return strings


def check_parity(reference, translated, path="content"):
    """英文版必须与中文版同构：译文漏字段会让整段内容悄悄消失，宁可构建失败。"""
    if isinstance(reference, dict):
        if not isinstance(translated, dict):
            raise ContentError(f"{path}：英文版应为对象 {{…}}，请与 data/content.json 保持一致。")
        missing = [key for key in reference if key not in translated]
        extra = [key for key in translated if key not in reference]
        if missing:
            raise ContentError(f"{path}：英文版缺少字段 {'、'.join(missing)}，请与 data/content.json 保持一致。")
        if extra:
            raise ContentError(f"{path}：英文版多出字段 {'、'.join(extra)}，请与 data/content.json 保持一致。")
        for key in reference:
            check_parity(reference[key], translated[key], f"{path}.{key}")
    elif isinstance(reference, list):
        if not isinstance(translated, list):
            raise ContentError(f"{path}：英文版应为列表 […] ，请与 data/content.json 保持一致。")
        if len(reference) != len(translated):
            raise ContentError(f"{path}：中文版有 {len(reference)} 条，英文版有 {len(translated)} 条，请保持一致。")
        for index, value in enumerate(reference):
            check_parity(value, translated[index], f"{path}[{index}]")


def load_content(lang="zh"):
    filename = "content.en.json" if lang == "en" else "content.json"
    try:
        data = json.loads((ROOT / "data" / filename).read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise ContentError(f"data/{filename} 第 {error.lineno} 行、第 {error.colno} 列：{error.msg}") from None
    except UnicodeDecodeError:
        raise ContentError(f"data/{filename}：请将文件保存为 UTF-8 编码。") from None
    validate(data, SCHEMA)
    for key in ("name", "monogram", "description"):
        if not data[key].strip():
            raise ContentError(f"{key}：请填写文字，不能留空。")
    for path, items in (
        ("hero.lines", data["hero"]["lines"]), ("about", data["about"]),
        ("keywords", data["keywords"]), ("profile.interests", data["profile"]["interests"]),
    ):
        if not items:
            raise ContentError(f"{path}：请至少保留一个条目，暂时没有资料可使用占位。")
    if len(data["profile"]["interests"]) > 3:
        raise ContentError("profile.interests：蓝图排版最多显示三个方向。")
    site = data["site"]
    site["url"] = url_value(site["url"], "site.url")
    if site["url"]:
        parsed_site = urlsplit(site["url"])
        if parsed_site.query or parsed_site.fragment:
            raise ContentError("site.url：请填写正式网站的根地址，不含查询参数或锚点。")
        site["url"] = site["url"].rstrip("/") + "/"
    validate_gallery(data)
    if data["portrait"]["kind"] not in {"portrait", "illustration", "photo", "cutout"}:
        raise ContentError("portrait.kind：可填写 photo（原色照片）、portrait（粒子肖像）、cutout（透明人物图）或 illustration（插画）。")
    if "originalAlt" in data["portrait"]:
        validate(data["portrait"]["originalAlt"], str, "portrait.originalAlt")
        if not data["portrait"]["originalAlt"].strip():
            raise ContentError("portrait.originalAlt：请简要描述完整原图，或移除该可选字段。")
    if "originalImage" in data["portrait"]:
        validate(data["portrait"]["originalImage"], str, "portrait.originalImage")
        if not data["portrait"]["originalImage"].strip():
            raise ContentError("portrait.originalImage：请提供完整原图路径，或移除该可选字段。")
    if "details" in data["profile"]:
        validate(data["profile"]["details"], [{"label": str, "value": str}], "profile.details")
    if "lab" in data:
        validate(data["lab"], {"intro": str, "directions": [{"title": str, "description": str}]}, "lab")
        for index, direction in enumerate(data["lab"]["directions"]):
            if "status" in direction:
                validate(direction["status"], str, f"lab.directions[{index}].status")
    if "services" in data:
        services = data["services"]
        validate(services, {"published": bool, "title": str, "intro": str, "items": [{"published": bool, "title": str, "summary": str, "deliverable": str}]}, "services")
        if services["published"]:
            visible_services = [item for item in services["items"] if item["published"]]
            if not visible_services:
                raise ContentError("services.items：请先填写并公开至少一项服务，再显示服务模块。")
            public_fields = [("title", services["title"]), ("intro", services["intro"])]
            for index, item in enumerate(visible_services):
                public_fields.extend((f"items[{index}].{field}", item[field]) for field in ("title", "summary", "deliverable"))
            for field, value in public_fields:
                if not value.strip() or re.fullmatch(r"\[.*\]|待填写|待补充|待确认|TODO|TBD", value.strip(), re.IGNORECASE | re.DOTALL):
                    raise ContentError(f"services.{field}：请填写明确内容后再公开。")
    if "achievements" in data:
        validate(data["achievements"], [ACHIEVEMENT_SCHEMA], "achievements")
        for index, item in enumerate(data["achievements"]):
            for field in ("title", "summary"):
                value = item[field].strip()
                if item["published"] and (
                    not value or re.fullmatch(r"\[.*\]|待填写|待补充|待确认|TODO|TBD", value, re.IGNORECASE | re.DOTALL)
                ):
                    raise ContentError(f"achievements[{index}].{field}：公开记录需要真实标题和摘要，请填写后再公开。")
            if item["image"].strip():
                # Draft images enter source archives too, so they must also be redacted copies.
                if not item["redacted"]:
                    raise ContentError(f"achievements[{index}].image：仅可使用已经打码的公开副本；确认处理后将 redacted 设为 true，原件请放在网站目录之外。")
                asset_path(item["image"], f"achievements[{index}].image")
                if not item["imageAlt"].strip():
                    raise ContentError(f"achievements[{index}].imageAlt：请说明公开图片展示的内容。")
    if not data["portrait"]["alt"].strip():
        raise ContentError("portrait.alt：请简要描述图片。")
    platforms = json.loads((ROOT / "templates/icons.json").read_text(encoding="utf-8"))
    seen = set()
    for index, item in enumerate(data["links"]):
        if item["platform"] not in platforms or item["platform"] in seen:
            raise ContentError(f"links[{index}].platform：请选择不重复的图标名称：{', '.join(platforms)}。")
        seen.add(item["platform"])
    for group, items in (
        ("links", data["links"]), ("writing.items", data["writing"]["items"]),
        ("videos", data["videos"]), ("projects", data["projects"]),
    ):
        for index, item in enumerate(items):
            item["url"] = url_value(item["url"], f"{group}[{index}].url")
    feature = data["writing"]["feature"]
    feature["url"] = url_value(feature["url"], "writing.feature.url")
    for index, item in enumerate([feature, *data["writing"]["items"]]):
        if item["category"] not in CATEGORIES:
            raise ContentError(f"writing 第 {index + 1} 条的 category：请选择 Research、AI、Product、Learning 或 Life。")
        if item["published"] and (not item["title"].strip() or not item["url"]):
            raise ContentError(f"writing 第 {index + 1} 条：公开文章需要标题和可阅读的完整地址；草稿请设 published 为 false。")
    for index, item in enumerate(data["videos"]):
        if item["published"] and (not item["title"].strip() or not (item["url"] or item["image"].strip())):
            raise ContentError(f"videos[{index}]：公开片段需要标题，以及图片或访问地址。")
    for index, item in enumerate(data["projects"]):
        if "sourceUrl" in item:
            validate(item["sourceUrl"], str, f"projects[{index}].sourceUrl")
            item["sourceUrl"] = github_source_url(item["sourceUrl"], f"projects[{index}].sourceUrl")
        if item["published"] and (not item["name"].strip() or not (item["url"] or item.get("sourceUrl") or any(value.strip() for value in item["story"].values()))):
            raise ContentError(f"projects[{index}]：公开项目需要名称，以及访问地址、GitHub 源码地址或项目故事。")
        if item["published"] and item["image"].strip() and not item["imageAlt"].strip():
            raise ContentError(f"projects[{index}].imageAlt：请说明项目截图展示的内容。")
    for index, item in enumerate(data["now"]):
        if item["target"] not in {"", "writing", "shoot", "build", "growth"}:
            raise ContentError(f"now[{index}].target：可填写 writing、shoot、build、growth，或留空。")
        if item["published"] and not item["title"].strip():
            raise ContentError(f"now[{index}].title：公开动态需要标题。")
    for index, item in enumerate(data["journey"]):
        if item["published"] and (not item["when"].strip() or not item["title"].strip()):
            raise ContentError(f"journey[{index}]：公开经历需要时间和标题。")
    contact = data["contact"]
    contact["socialUrl"] = url_value(contact["socialUrl"], "contact.socialUrl")
    contact["email"] = contact["email"].strip()
    if contact["email"] and not re.fullmatch(r"[A-Za-z0-9.!$'*+/=_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", contact["email"]):
        raise ContentError("contact.email：请填写不含 mailto: 前缀的邮箱地址，或留空。")
    for path, value in configured_images(data):
        asset_path(value, path)
    for key in ("heroImage", "blueprintImage"):
        if not data["portrait"][key].strip():
            raise ContentError(f"portrait.{key}：请保留模板图片，或填写自己的 assets/ 图片路径。")
    return data
