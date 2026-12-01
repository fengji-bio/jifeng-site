"""Render the Ji Feng content into the retained XYF HTML template."""

import hashlib
import html
import json
import os
import re
import sys
import tempfile
from datetime import date
from urllib.parse import urljoin

from content import (ROOT, IMAGE_MIME_TYPES, ContentError, asset_path, check_parity,
                     configured_images, image_url, load_content, load_strings, url_value)
from gallery import render_gallery

PUBLIC_FILES = (
    "index.html", "privacy/index.html", "en/index.html", "en/privacy/index.html", "LICENSE",
    "404.html", "robots.txt", "sitemap.xml",
    "css/fonts.css", "css/tokens.css", "css/base.css", "css/sections.css", "css/work-split.css",
    "css/post.css", "css/personal.css", "css/identity.css", "css/gallery.css", "js/gallery.js", "js/particles.js", "js/portrait-depth.js", "js/contact.js", "js/build.js", "js/main.js",
    "assets/favicon.svg",
    "assets/fonts/playfair-display-400.woff2", "assets/fonts/playfair-display-500.woff2", "assets/fonts/playfair-display-600.woff2", "assets/fonts/playfair-display-700.woff2",
    "assets/fonts/inter-200.woff2", "assets/fonts/inter-300.woff2", "assets/fonts/inter-400.woff2", "assets/fonts/inter-500.woff2", "assets/fonts/inter-600.woff2",
    "assets/fonts/noto-serif-sc-500.woff2", "assets/fonts/noto-serif-sc-600.woff2", "assets/fonts/noto-serif-sc-700.woff2",
    "assets/fonts/noto-sans-sc-300.woff2", "assets/fonts/noto-sans-sc-400.woff2", "assets/fonts/noto-sans-sc-500.woff2", "assets/fonts/noto-sans-sc-700.woff2",
)
LOCALES = {
    "zh": {
        "html_lang": "zh-CN", "privacy_href": "privacy/",
        "lang_href": "en/", "lang_hreflang": "en",
        "privacy_base": "../", "privacy_home": "../",
        "privacy_lang_href": "../en/privacy/", "privacy_lang_hreflang": "en",
        "index": "index.html", "privacy": "privacy/index.html", "favicon": "assets/favicon.svg",
        "base": "",
    },
    "en": {
        "html_lang": "en", "privacy_href": "../privacy/",
        "lang_href": "../", "lang_hreflang": "zh-CN",
        "privacy_base": "../../", "privacy_home": "../",
        "privacy_lang_href": "../../privacy/", "privacy_lang_hreflang": "zh-CN",
        "index": "en/index.html", "privacy": "en/privacy/index.html", "favicon": "", "base": "../",
    },
}
TOKENS = re.compile(r"\{\{([A-Z0-9_]+)\}\}")


def text(value):
    return html.escape(str(value), quote=True)


def link(value):
    return text(url_value(value or ""))


def image(value):
    return text(image_url(value or ""))


def fill(template, **values):
    for key, value in values.items():
        template = template.replace("{" + key + "}", str(value))
    return template


def js_json(value):
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")


def compile_template(filename, replacements):
    template = (ROOT / "templates" / filename).read_text(encoding="utf-8")
    missing = set(TOKENS.findall(template)) - replacements.keys()
    if missing:
        raise ContentError(f"templates/{filename}：未定义模板字段 {', '.join(sorted(missing))}。")
    # Substitute only the source template; user text such as {{NAME}} stays literal.
    return TOKENS.sub(lambda match: replacements[match.group(1)], template)


def write_atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, prefix="." + path.name + ".", suffix=".tmp", delete=False) as stream:
            temp_path = stream.name
            stream.write(value)
        os.replace(temp_path, path)
    finally:
        if temp_path and os.path.isfile(temp_path):
            os.unlink(temp_path)


def public_files(data):
    paths = set(PUBLIC_FILES)
    paths.update(asset_path(value, path) for path, value in configured_images(data) if value.strip())
    for relative in sorted(paths):
        resolved = (ROOT / relative).resolve()
        if not resolved.is_relative_to(ROOT) or not resolved.is_file():
            raise ContentError(f"公开资源缺失：{relative}")
    return {relative: ROOT / relative for relative in sorted(paths)}


def entry(content, css, body, reveal=False):
    href = link(content.get("url"))
    attributes = ' data-reveal' if reveal else ""
    if "category" in content:
        attributes += ' data-note-category="' + text(content["category"]) + '"'
    if href:
        return '<a class="' + css + '" href="' + href + '" target="_blank" rel="noopener"' + attributes + ">" + body + "</a>"
    return '<article class="' + css + '"' + attributes + ">" + body + "</article>"


def published(items):
    return [item for item in items if item["published"]]


def public_copy(value, fallback=""):
    """An unfilled editor prompt is never visitor-facing copy."""
    value = value.strip()
    return fallback if not value or re.fullmatch(r"\[.*\]", value, re.DOTALL) else value


def metadata(data, strings=None, lang="zh"):
    copy = ((strings or {}).get(lang) or {}).get("meta") or {}
    alternate = ((strings or {}).get("en" if lang == "zh" else "zh") or {}).get("meta") or {}
    title = data["name"] + copy.get("title_suffix", " — Personal Website")
    tags = [
        '<meta property="og:type" content="website" />',
        '<meta property="og:locale" content="' + text(copy.get("og_locale", "zh_CN")) + '" />',
        '<meta property="og:locale:alternate" content="' + text(alternate.get("og_locale", "en_US")) + '" />',
        '<meta name="color-scheme" content="light" />',
        '<meta property="og:title" content="' + text(title) + '" />',
        '<meta property="og:description" content="' + text(data["description"]) + '" />',
        '<meta property="og:site_name" content="' + text(data["name"]) + '" />',
        '<meta name="theme-color" content="#F4EFE6" />',
        '<meta name="twitter:title" content="' + text(title) + '" />',
        '<meta name="twitter:description" content="' + text(data["description"]) + '" />',
    ]
    site = data["site"]
    if site["url"]:
        page_url = site["url"] if lang == "zh" else urljoin(site["url"], "en/")
        tags.extend(['<link rel="canonical" href="' + text(page_url) + '" />',
                     '<meta property="og:url" content="' + text(page_url) + '" />'])
        person = {"@context": "https://schema.org", "@type": "ProfilePage", "url": page_url,
                  "mainEntity": {"@type": "Person", "name": data["name"], "url": page_url,
                                 "alternateName": data["monogram"]}}
        social = [item["url"] for item in data["links"] if item["url"]]
        if social:
            person["mainEntity"]["sameAs"] = social
        tags.append('<script type="application/ld+json">' + js_json(person) + '</script>')
    else:
        tags.append('<meta name="robots" content="noindex,follow" />')
    if site["url"] and site["shareImage"]:
        share = text(urljoin(site["url"] if lang == "zh" else urljoin(site["url"], "en/"), image_url(site["shareImage"])))
        tags.extend(['<meta property="og:image" content="' + share + '" />',
                     '<meta property="og:image:alt" content="' + text(site["shareAlt"]) + '" />',
                     '<meta name="twitter:image" content="' + share + '" />',
                     '<meta name="twitter:card" content="summary_large_image" />'])
    else:
        tags.append('<meta name="twitter:card" content="summary" />')
    return "\n".join(tags)


def hreflang_links(data):
    url = data["site"]["url"]
    if not url:
        return ""
    return "\n".join([
        '<link rel="alternate" hreflang="zh-CN" href="' + text(url) + '" />',
        '<link rel="alternate" hreflang="en" href="' + text(urljoin(url, "en/")) + '" />',
        '<link rel="alternate" hreflang="x-default" href="' + text(url) + '" />',
    ])


def lang_switch(ui, locale):
    return ('<a class="nav__lang" href="' + text(locale["lang_href"]) + '" hreflang="'
            + text(locale["lang_hreflang"]) + '" lang="' + text(locale["lang_hreflang"])
            + '" aria-label="' + text(ui["lang_switch_aria"]) + '">' + text(ui["lang_switch"]) + '</a>')


def now_rows(items):
    rows = []
    for item in items:
        body = '<span class="now__label">' + text(item["label"]) + '</span><span class="now__body"><strong>' + text(item["title"]) + '</strong><span>' + text(item["detail"]) + '</span></span>'
        if item["target"]:
            body = '<a href="#' + text(item["target"]) + '">' + body + '<span class="now__arrow" aria-hidden="true">↗</span></a>'
        else:
            body = '<div>' + body + '</div>'
        rows.append('<li>' + body + '</li>')
    return "".join(rows)


def journey_rows(items):
    return "".join('<li><span class="journey__when">' + text(item["when"]) + '</span><div><h4>' + text(item["title"]) + '</h4><p>' + text(item["detail"]) + '</p></div></li>' for item in items)


def achievement_rows(items, b):
    rows = []
    for item in items:
        meta = "".join('<span>' + text(item[key]) + '</span>' for key in ("when", "category") if item[key].strip())
        body = '<div class="achievement__meta">' + meta + '</div>' if meta else ""
        body += '<h4 class="achievement__title">' + text(item["title"]) + '</h4>'
        if item["issuer"].strip():
            body += '<p class="achievement__issuer">' + text(item["issuer"]) + '</p>'
        body += '<p class="achievement__summary">' + text(item["summary"]) + '</p>'
        if item["image"].strip():
            cover = image(item["image"])
            zoom = text(fill(b["achievement_zoom"], title=item["title"]))
            body += ('<details class="achievement__preview"><summary>' + text(b["achievement_preview"])
                     + '</summary><figure><a href="' + cover + '" target="_blank" rel="noopener" aria-label="'
                     + zoom + '"><img src="' + cover + '" alt="' + text(item["imageAlt"])
                     + '" loading="lazy" /></a><figcaption>' + text(b["achievement_copy"])
                     + '</figcaption></figure></details>')
        rows.append('<li class="achievement">' + body + '</li>')
    return '<ul class="achievements__list">' + "".join(rows) + '</ul>' if rows else ""


RELATIVE_URL = re.compile(r'(\b(?:href|src|srcset|data-src|data-srcset)=")([^"]*)"')


def rebase(document, prefix):
    """Point root-relative assets one level up for pages rendered into a subdirectory."""
    if not prefix:
        return document

    def swap(match):
        url = match.group(2)
        if not url or url.startswith(("#", "/", "?", "//", "http:", "https:", "mailto:", "tel:", "data:", "../")):
            return match.group(0)
        return match.group(1) + prefix + url + '"'

    return RELATIVE_URL.sub(swap, document)


LOCAL_ASSET = re.compile(r'\b((?:href|src)=")((?:\.\./)*)((?:css|js)/[^"?#]+)(\?[^"]*)?"')


def asset_digest(relative):
    """Short content hash so a republished stylesheet is not served from cache."""
    path = ROOT / relative
    if not path.is_file():
        return ""
    return hashlib.sha1(path.read_bytes()).hexdigest()[:8]


def fingerprint(document):
    """Version every local css/js reference with the hash of the file it points at."""
    def stamp(match):
        head, prefix, relative = match.group(1), match.group(2), match.group(3)
        digest = asset_digest(relative)
        if not digest:
            return match.group(0)
        return head + prefix + relative + "?v=" + digest + '"'

    return LOCAL_ASSET.sub(stamp, document)


def render_locale(data, strings, lang):
    copy = strings[lang]
    ui = copy["ui"]
    b = copy["build"]
    locale = LOCALES[lang]
    current = published(data["now"])
    journey = published(data["journey"])
    project_items = published(data["projects"])
    profile = data["profile"]
    focus = current[0] if current else {"label": b["profile_focus_empty"], "title": data["name"], "target": "about"}
    replacements = {
        "NAME": text(data["name"]), "MONOGRAM": text(data["monogram"]),
        "SOCIAL_METADATA": metadata(data, strings, lang),
        "DESCRIPTION": text(data["description"]), "HERO_KICKER": text(data["hero"]["kicker"]),
        "HERO_LINES": "<br />".join(text(line) for line in data["hero"]["lines"]),
        "ABOUT": "".join("<p>" + text(line) + "</p>" for line in data["about"]),
        "NOW_ROWS": now_rows(current) if current else '<li class="now__empty">' + text(b["now_empty"]) + '</li>',
        "NOW_FOCUS": text(focus["title"]), "NOW_LABEL": text(focus["label"]),
        "NOW_HREF": "#" + text(focus["target"] or "about"),
        "JOURNEY_CONTENT": '<ol class="journey__list">' + journey_rows(journey) + '</ol>' if journey else '<p class="quiet-empty">' + text(b["journey_empty"]) + '</p>',
        "ACHIEVEMENTS": achievement_rows(published(data.get("achievements", [])), b),
        "YEAR": str(date.today().year),
        "PROFILE_NAME": text(data["name"].upper()),
        "PROFILE_FOCUS": text(profile["focus"]) if profile["published"] else text(b["profile_focus_empty"]),
        "PROFILE_TOPIC": text(profile["topic"]) if profile["published"] else text(b["profile_topic_empty"]),
        "PROFILE_FORMAT": text(profile["format"]) if profile["published"] else text(b["profile_format_empty"]),
        "PROFILE_PROJECT": text(profile["project"]) if profile["published"] else text(project_items[0]["name"] if project_items else b["profile_project_empty"]),
        "PROFILE_INTERESTS": "".join('<p class="bp__mono">· ' + text(item) + '</p>' for item in profile["interests"]) if profile["published"] else '<p class="bp__mono">NOTES</p><p class="bp__mono">MOMENTS</p><p class="bp__mono">BUILD</p>',
        "PROFILE_EXPERIENCE": text(profile["experience"]) if profile["published"] else text(b["profile_experience_empty"]),
        "PROFILE_FACTS": "".join('<div><dt>' + text(item["label"]) + '</dt><dd>' + text(item["value"]) + '</dd></div>' for item in profile.get("details", []) if profile["published"]),
        "MARQUEE": text((" · ".join([data["name"], *data["keywords"]]) + " · ") * 5),
        "HTML_LANG": text(locale["html_lang"]),
        "HREFLANG": hreflang_links(data),
        "LANG_SWITCH": lang_switch(ui, locale),
        "PRIVACY_HREF": text(locale["privacy_href"]),
        "I18N_JSON": js_json({"js": copy["js"], "gallery": copy["gallery"]}),
    }
    replacements.update({"S_" + key.upper(): text(value) for key, value in ui.items()})
    replacements.update({"S_PRIVACY_" + key.upper(): text(value) for key, value in copy["privacy"].items()})
    portrait = data["portrait"]
    source_attribute = "data-srcset" if portrait["kind"] == "cutout" else "srcset"
    image_attribute = "data-src" if portrait["kind"] == "cutout" else "src"
    portrait_picture = (
        '<picture><source ' + source_attribute + '="' + image(portrait["heroImage"]) + '" type="'
        + IMAGE_MIME_TYPES[(ROOT / asset_path(portrait["heroImage"])).suffix.lower()] + '" />'
        '<img ' + image_attribute + '="' + image(portrait["heroFallback"].strip() or portrait["heroImage"])
        + '" alt="' + text(portrait["alt"]) + '" class="portrait__img" width="1024" height="1536" decoding="async" /></picture>'
    )
    replacements.update({
        "PORTRAIT_KIND": text(portrait["kind"]),
        "HERO_ORIGINAL": image(portrait.get("originalImage", portrait["heroImage"])),
        "HERO_ORIGINAL_ALT": text(portrait.get("originalAlt", fill(b["portrait_alt_default"], name=data["name"]))),
        "HERO_PICTURE": portrait_picture,
        "BLUEPRINT_IMAGE": image(portrait["blueprintImage"]),
        "BLUEPRINT_ALT": text(portrait["alt"]),
        "PORTRAIT_LABEL": text(b["portrait_label_placeholder"]) if portrait["isPlaceholder"] else "",
        "BLUEPRINT_LABEL": text(b["portrait_label_placeholder"]) if portrait["isPlaceholder"] else text(fill(b["blueprint_label_default"], name=data["name"])),
        "PHOTO_STATE": text(b["photo_state_placeholder"] if portrait["isPlaceholder"] else b["photo_state_illustration"] if portrait["kind"] == "illustration" else b["photo_state_photo"]),
        "PORTRAIT_EXPLANATION": text(portrait["note"]),
    })
    github = next((item for item in data["links"] if item["platform"] == "github"), {})
    github_url = link(github.get("url"))
    replacements["NAV_GITHUB_OPEN"] = ('<a class="nav__github" href="' + github_url + '" target="_blank" rel="noopener" aria-label="'
                                     + text(fill(ui["github_aria"], name=data["name"])) + '">') if github_url else '<span hidden>'
    replacements["NAV_GITHUB_CLOSE"] = "</a>" if github_url else "</span>"
    replacements["GITHUB_PROJECT_LINK"] = ('<a class="text-link github-project-link" href="' + github_url
                                          + '" target="_blank" rel="noopener">' + text(b["more_github"])
                                          + ' <span aria-hidden="true">↗</span></a>') if github_url else ""
    personal_links = []
    for item in data["links"]:
        href = link(item["url"])
        if href:
            personal_links.append('<a href="' + href + '" target="_blank" rel="noopener">' + text(item["label"]) + '</a>')
    replacements["PERSONAL_LINKS"] = ('<nav class="personal-links" aria-label="' + text(ui["social_aria"]) + '">'
                                      + "".join(personal_links) + '</nav>') if personal_links else ""

    feature = data["writing"]["feature"]
    writing_items = published(data["writing"]["items"])
    writing = ""
    if feature["published"]:
        cover = image(feature.get("image"))
        feature_visual = '<span class="feat__frame feat__frame--paper"><img class="feat__img" src="' + cover + '" alt="" loading="lazy" /></span>' if cover else ""
        body = feature_visual + '<div class="feat__body"><h3 class="feat__title">' + text(feature["title"]) + '</h3><p class="feat__dek">' + text(feature["summary"]) + '</p><div class="feat__meta"><span>' + text(feature["tag"]) + '</span><span class="dotsep"></span><span>' + text(feature["date"]) + '</span></div><span class="feat__read">' + text(b["cta_read"]) + ' <span aria-hidden="true">↗</span></span></div>'
        writing += entry(feature, "feat" if cover else "feat feat--text", body, True)
    if writing_items:
        writing += '<div class="writing__list">'
    for number, item in enumerate(writing_items, 2 if feature["published"] else 1):
        body = '<span class="wpost__idx">' + str(number).zfill(2) + '</span><div class="wpost__body"><h3 class="wpost__title">' + text(item["title"]) + '</h3><div class="wpost__meta"><span class="wpost__tag">' + text(item["tag"]) + '</span></div></div><span class="wpost__thumb placeholder-thumbnail" aria-hidden="true">' + text(item["category"].upper()) + '</span>'
        writing += entry(item, "wpost", body, True)
    if writing_items:
        writing += '</div>'
    writing_count = len(writing_items) + int(feature["published"])
    replacements["WRITING"] = writing or '<div class="section-empty"><h3>' + text(b["writing_empty_title"]) + '</h3><p>' + text(b["writing_empty_body"]) + '</p><div class="section-empty__links"><a class="text-link" href="#shoot">' + text(b["writing_empty_photo"]) + ' <span aria-hidden="true">→</span></a><a class="text-link" href="#build">' + text(b["writing_empty_project"]) + ' <span aria-hidden="true">→</span></a></div></div>'
    replacements["WRITING_STATE"] = "" if writing_count else " writing--empty"
    replacements["WRITING_GRID_STATE"] = 'data-feature-hidden="' + str(not feature["published"]).lower() + '" data-list-hidden="' + str(not writing_items).lower() + '"'
    replacements["WRITING_LEAD"] = text(data["sections"]["writing"])
    replacements["WRITING_NOTE"] = text(fill(b["writing_count"], n=writing_count)) if writing_count else ""
    replacements["SEARCH_VISIBILITY"] = "" if writing_count else "hidden"
    replacements["HERO_SECONDARY"] = ('<a href="#writing" class="btn btn--link">' + text(b["cta_notes"]) + ' <span class="arr">→</span></a>') if writing_count else ('<a href="#about" class="btn btn--link">' + text(b["cta_meet"]) + ' <span class="arr">→</span></a>')

    replacements.update(render_gallery(data, copy))

    lab = data.get("lab", {"intro": "", "directions": []})
    replacements["LAB_INTRO"] = text(lab["intro"])
    directions = []
    for item in lab["directions"]:
        state = '<span class="lab-direction__status">' + text(item["status"].strip()) + '</span>' if item.get("status", "").strip() else ""
        directions.append('<div><div class="lab-direction__heading"><h3>' + text(item["title"]) + '</h3>' + state + '</div><p>' + text(item["description"]) + '</p></div>')
    replacements["LAB_DIRECTIONS"] = "".join(directions)

    projects = []
    for item in project_items:
        href = link(item["url"])
        source_href = link(item.get("sourceUrl"))
        source_link = ('<a class="project-case__visit project-case__source" href="' + source_href
                       + '" target="_blank" rel="noopener">' + text(b["source_link"]) + ' <span aria-hidden="true">↗</span></a>') if source_href else ""
        body = '<span class="queue__name">' + text(item["name"]) + '</span><span class="queue__desc">' + text(item["description"]) + "</span>"
        status = '<span class="queue__status">' + text(item["status"]) + '</span>'
        story = item["story"]
        if any(value.strip() for value in story.values()):
            paragraphs = "".join('<div><h4>' + text(b["story_" + key]) + '</h4><p>' + text(story[key]) + '</p></div>' for key in ("question", "approach", "next") if story[key].strip())
            visit = '<a class="project-case__visit" href="' + href + '" target="_blank" rel="noopener">' + text(b["visit_project"]) + '</a>' if href else ""
            actions = '<div class="project-case__links">' + visit + source_link + '</div>' if visit or source_link else ""
            content = '<details class="project-case"><summary><span class="queue__link">' + body + '</span>' + status + '<span class="project-case__toggle"><span class="sr-only">' + text(b["project_notes_sr"]) + '</span></span></summary><div class="project-case__body">' + paragraphs + actions + '</div></details>'
        else:
            content = ('<a class="queue__link" href="' + href + '" target="_blank" rel="noopener">' + body + '</a>' if href else '<span class="queue__link">' + body + '</span>') + status + source_link
        projects.append('<li class="queue__project">' + content + '</li>')
    replacements["PROJECTS"] = "".join(projects) or '<li class="quiet-empty">' + text(b["project_empty"]) + '</li>'
    project_count = len(project_items)
    replacements["PROJECT_LEAD"] = text(data["sections"]["projects"]) + (fill(b["project_count_suffix"], n=project_count) if project_count else "")
    replacements["PROJECT_NOTE"] = text(b["project_note"] if project_count else b["project_note_empty"])
    replacements["PROJECT_LABEL"] = text(b["project_label"] if project_count else b["project_label_empty"])
    replacements["TERMINAL"] = text("\n".join([data["terminal"]["command"], *data["terminal"]["lines"]]))
    visual_project = next((item for item in project_items if item["image"]), None)
    if visual_project:
        visual = '<img src="' + image(visual_project["image"]) + '" alt="' + text(visual_project["imageAlt"]) + '" width="1440" height="1000" loading="lazy" />'
        caption = '<span>' + text(fill(b["project_preview_caption"], name=visual_project["name"])) + '</span>'
        if visual_project["url"]:
            visual = ('<a class="project-preview__image" href="' + link(visual_project["url"]) + '" target="_blank" rel="noopener" aria-label="'
                      + text(fill(b["project_preview_open"], name=visual_project["name"])) + '">' + visual + '</a>')
            caption += '<a href="' + link(visual_project["url"]) + '" target="_blank" rel="noopener">' + text(b["open_project"]) + ' <span aria-hidden="true">↗</span></a>'
        replacements["BUILD_VISUAL"] = '<figure class="project-preview" data-reveal>' + visual + '<figcaption>' + caption + '</figcaption></figure>'
        replacements["BUILD_EXPLANATION"] = text(b["build_explain_visual"])
    else:
        replacements["BUILD_VISUAL"] = ('<div class="build__terminal" role="img" aria-label="' + text(b["terminal_aria"])
                                       + '" data-build data-reveal><div class="term__bar"><i></i><i></i><i></i></div><div class="term__body"><pre class="term__code" data-typed aria-hidden="true">'
                                       + replacements["TERMINAL"] + '</pre><div class="term__compile"><span class="term__ver">'
                                       + text(b["terminal_version"]) + '<span data-compile-label>' + text(b["terminal_label"])
                                       + '</span></span><div class="term__bar2"><i data-progress-bar style="width:100%"></i></div><span class="term__pct" data-progress-num>100%</span></div></div></div>')
        replacements["BUILD_EXPLANATION"] = text(b["build_explain_terminal"])

    contact = data["contact"]
    email = contact.get("email", "").strip()
    contact_html = (
        '<div class="cbar__item cbar__item--mail" data-email-contact><span class="cbar__lbl">' + text(b["email_label"]) + '</span>'
        '<a class="cbar__val cbar__val--mail" data-email-address href="mailto:' + text(email) + '">' + text(email) + '</a>'
        '<button type="button" class="email-copy" data-copy-email hidden>' + text(b["copy_email"]) + '</button>'
        '<p class="email-feedback" data-email-feedback role="status" aria-live="polite" aria-atomic="true"></p></div>'
    ) if email else ""
    for label, value, caption in [("GITHUB", github.get("url", ""), github.get("handle", "")), ("SOCIAL", contact.get("socialUrl", ""), contact["socialLabel"])]:
        href = link(value)
        body = '<span class="cbar__lbl">' + label + '</span><span class="cbar__val">' + text(public_copy(caption, b["contact_caption_default"])) + "</span>"
        if href:
            contact_html += '<a class="cbar__item" href="' + href + '" target="_blank" rel="noopener">' + body + "</a>"
    qr = image(contact.get("qrImage"))
    if qr:
        qr_label = text(public_copy(contact["qrLabel"], b["qr_default"]))
        contact_html += '<div class="cbar__item"><span class="cbar__lbl">CONNECT</span><div class="qr"><img class="qr__img" src="' + qr + '" alt="' + qr_label + '" loading="lazy"></div><span class="cbar__note">' + qr_label + "</span></div>"
    has_contact = bool(contact_html or personal_links)
    replacements["CONTACT_BAR"] = '<div class="contact__bar">' + contact_html + '</div>' if contact_html else ('<div class="contact-empty"><a class="text-link" href="#build">' + text(b["contact_resume"]) + ' <span aria-hidden="true">→</span></a></div>' if not personal_links else "")
    replacements["CONTACT_TITLE"] = text(b["contact_title_on"] if has_contact else b["contact_title_off"])
    replacements["CONTACT_LINE"] = text(public_copy(contact["line"], b["contact_line_default"])) if has_contact else text(b["contact_line_off"])
    replacements["CONTACT_AVAILABLE"] = str(has_contact).lower()
    replacements["CONTACT_STATE"] = text(b["contact_state_on"] if has_contact else b["contact_state_off"])
    replacements["CONTACT_EXPLANATION"] = text(b["contact_explain_on"] if has_contact else b["contact_explain_off"])

    services = data.get("services", {})
    replacements["NAV_SERVICES"] = ""
    replacements["SERVICES_CONTENT"] = ""
    if services.get("published"):
        if not has_contact:
            raise ContentError("services：请先设置有效联系方式，再公开服务模块。")
        rows = []
        for item in published(services["items"]):
            rows.append('<li><h3>' + text(item["title"]) + '</h3><div><p>' + text(item["summary"])
                        + '</p><p class="service-deliverable"><span>' + text(b["services_deliverable"]) + '</span>' + text(item["deliverable"]) + '</p></div></li>')
        replacements["SERVICES_CONTENT"] = (
            '<section class="services" id="services" tabindex="-1" aria-labelledby="services-title">'
            '<h2 id="services-title">' + text(services["title"]) + '</h2><p class="services__intro">' + text(services["intro"]) + '</p>'
            '<ul class="services__list">' + ''.join(rows) + '</ul><a class="text-link" href="#contact">' + text(b["services_cta"]) + ' <span aria-hidden="true">→</span></a></section>'
        )
        replacements["NAV_SERVICES"] = '<a href="#services">' + text(b["services_nav"]) + '</a><span class="sep">·</span>'

    pages = {}
    document = compile_template("index.html", replacements)
    pages[locale["index"]] = fingerprint(rebase(document, locale.get("base", "")))
    privacy_replacements = dict(replacements, BASE=locale["privacy_base"], HOME_HREF=locale["privacy_home"],
                               PRIVACY_LANG_HREF=text(locale["privacy_lang_href"]),
                               PRIVACY_LANG_HREFLANG=text(locale["privacy_lang_hreflang"]))
    pages[locale["privacy"]] = fingerprint(compile_template("privacy.html", privacy_replacements))
    if locale["favicon"]:
        pages[locale["favicon"]] = compile_template("favicon.svg", replacements)
    return pages


def render_not_found(data, strings):
    zh = strings["zh"]["build"]
    en = strings["en"]["build"]
    values = {
        "TITLE": text("404 · " + data["name"]),
        "NAME": text(data["name"]),
        "HOME": text(data["site"]["url"] or "/"),
        "S404_TITLE": text(zh["not_found_title"]),
        "S404_BODY": text(zh["not_found_body"]),
        "S404_TITLE_EN": text(en["not_found_title"]),
        "S404_BODY_EN": text(en["not_found_body"]),
        "S404_CTA": text(zh["not_found_cta"] + " / " + en["not_found_cta"]),
    }
    return compile_template("404.html", values)


def render_robots(data):
    lines = ["User-agent: *", "Allow: /", ""]
    if data["site"]["url"]:
        lines.append("Sitemap: " + urljoin(data["site"]["url"], "sitemap.xml"))
    return "\n".join(lines).rstrip() + "\n"


def render_sitemap(data):
    base = data["site"]["url"]
    header = ('<?xml version="1.0" encoding="UTF-8"?>\n'
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
              ' xmlns:xhtml="http://www.w3.org/1999/xhtml">')
    if not base:
        return header + "\n</urlset>\n"
    groups = (
        ((base, "zh-CN"), (urljoin(base, "en/"), "en")),
        ((urljoin(base, "privacy/"), "zh-CN"), (urljoin(base, "en/privacy/"), "en")),
    )
    entries = []
    for group, priority in zip(groups, (("1.0", "0.9"), ("0.3", "0.3"))):
        for position, (loc, _) in enumerate(group):
            alternates = "".join('<xhtml:link rel="alternate" hreflang="' + lang + '" href="'
                                 + html.escape(href) + '"/>' for href, lang in group)
            entries.append('  <url><loc>' + html.escape(loc) + '</loc>' + alternates
                           + '<changefreq>monthly</changefreq><priority>' + priority[position] + '</priority></url>')
    return header + "\n" + "\n".join(entries) + "\n</urlset>\n"


def render():
    strings = load_strings()
    data = load_content()
    english = load_content("en")
    check_parity(data, english)
    pages = {}
    pages.update(render_locale(data, strings, "zh"))
    pages.update(render_locale(english, strings, "en"))
    pages["404.html"] = render_not_found(data, strings)
    pages["robots.txt"] = render_robots(data)
    pages["sitemap.xml"] = render_sitemap(data)
    # All content and every template are validated before overwriting any page.
    for destination, document in pages.items():
        write_atomic(ROOT / destination, document)
    print(f"已生成 {data['name']} 的中文与英文页面。", flush=True)
    return data


if __name__ == "__main__":
    try:
        render()
    except (ContentError, OSError) as error:
        print(f"生成失败：{error}", file=sys.stderr)
        sys.exit(1)
