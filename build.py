"""Render the Ji Feng content into the retained XYF HTML template."""

import html
import json
import os
import re
import sys
import tempfile
from datetime import date
from urllib.parse import urljoin

from content import ROOT, IMAGE_MIME_TYPES, ContentError, asset_path, configured_images, image_url, load_content, url_value
from gallery import render_gallery

PUBLIC_FILES = (
    "index.html", "privacy/index.html", "LICENSE",
    "css/tokens.css", "css/base.css", "css/sections.css", "css/work-split.css",
    "css/post.css", "css/personal.css", "css/identity.css", "css/gallery.css", "js/gallery.js", "js/particles.js", "js/portrait-depth.js", "js/contact.js", "js/build.js", "js/main.js",
    "assets/favicon.svg",
)
TOKENS = re.compile(r"\{\{([A-Z_]+)\}\}")


def text(value):
    return html.escape(str(value), quote=True)


def link(value):
    return text(url_value(value or ""))


def image(value):
    return text(image_url(value or ""))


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


def metadata(data):
    title = data["name"] + " — Personal Website"
    tags = [
        '<meta property="og:type" content="website" />',
        '<meta property="og:locale" content="zh_CN" />',
        '<meta property="og:title" content="' + text(title) + '" />',
        '<meta property="og:description" content="' + text(data["description"]) + '" />',
        '<meta property="og:site_name" content="' + text(data["name"]) + '" />',
        '<meta name="theme-color" content="#F4EFE6" />',
        '<meta name="twitter:title" content="' + text(title) + '" />',
        '<meta name="twitter:description" content="' + text(data["description"]) + '" />',
    ]
    site = data["site"]
    if site["url"]:
        tags.extend(['<link rel="canonical" href="' + text(site["url"]) + '" />',
                     '<meta property="og:url" content="' + text(site["url"]) + '" />'])
        person = {"@context": "https://schema.org", "@type": "ProfilePage", "url": site["url"],
                  "mainEntity": {"@type": "Person", "name": data["name"], "url": site["url"]}}
        social = [item["url"] for item in data["links"] if item["url"]]
        if social:
            person["mainEntity"]["sameAs"] = social
        tags.append('<script type="application/ld+json">' + json.dumps(person, ensure_ascii=False).replace("<", "\\u003c") + '</script>')
    else:
        tags.append('<meta name="robots" content="noindex,follow" />')
    if site["url"] and site["shareImage"]:
        share = text(urljoin(site["url"], image_url(site["shareImage"])))
        tags.extend(['<meta property="og:image" content="' + share + '" />',
                     '<meta property="og:image:alt" content="' + text(site["shareAlt"]) + '" />',
                     '<meta name="twitter:image" content="' + share + '" />',
                     '<meta name="twitter:card" content="summary_large_image" />'])
    else:
        tags.append('<meta name="twitter:card" content="summary" />')
    return "\n".join(tags)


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


def achievement_rows(items):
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
            body += '<details class="achievement__preview"><summary>查看公开凭证</summary><figure><a href="' + cover + '" target="_blank" rel="noopener" aria-label="查看大图：' + text(item["title"]) + '（新窗口）"><img src="' + cover + '" alt="' + text(item["imageAlt"]) + '" loading="lazy" /></a><figcaption>公开打码副本</figcaption></figure></details>'
        rows.append('<li class="achievement">' + body + '</li>')
    return '<ul class="achievements__list">' + "".join(rows) + '</ul>' if rows else ""


def render():
    data = load_content()
    current = published(data["now"])
    journey = published(data["journey"])
    project_items = published(data["projects"])
    profile = data["profile"]
    focus = current[0] if current else {"label": "个人空间", "title": data["name"], "target": "about"}
    replacements = {
        "NAME": text(data["name"]), "MONOGRAM": text(data["monogram"]),
        "SOCIAL_METADATA": metadata(data),
        "DESCRIPTION": text(data["description"]), "HERO_KICKER": text(data["hero"]["kicker"]),
        "HERO_LINES": "<br />".join(text(line) for line in data["hero"]["lines"]),
        "ABOUT": "".join("<p>" + text(line) + "</p>" for line in data["about"]),
        "NOW_ROWS": now_rows(current) if current else '<li class="now__empty">近况会更新在这里。</li>',
        "NOW_FOCUS": text(focus["title"]), "NOW_LABEL": text(focus["label"]),
        "NOW_HREF": "#" + text(focus["target"] or "about"),
        "JOURNEY_CONTENT": '<ol class="journey__list">' + journey_rows(journey) + '</ol>' if journey else '<p class="quiet-empty">经历与故事，会慢慢写在这里。</p>',
        "ACHIEVEMENTS": achievement_rows(published(data.get("achievements", []))),
        "YEAR": str(date.today().year),
        "PROFILE_NAME": text(data["name"].upper()),
        "PROFILE_FOCUS": text(profile["focus"]) if profile["published"] else "PERSONAL NOTES",
        "PROFILE_TOPIC": text(profile["topic"]) if profile["published"] else "WORKS & MOMENTS",
        "PROFILE_FORMAT": text(profile["format"]) if profile["published"] else "PERSONAL WEBSITE",
        "PROFILE_PROJECT": text(profile["project"]) if profile["published"] else text(project_items[0]["name"] if project_items else "IN PROGRESS"),
        "PROFILE_INTERESTS": "".join('<p class="bp__mono">· ' + text(item) + '</p>' for item in profile["interests"]) if profile["published"] else '<p class="bp__mono">NOTES</p><p class="bp__mono">MOMENTS</p><p class="bp__mono">BUILD</p>',
        "PROFILE_EXPERIENCE": text(profile["experience"]) if profile["published"] else "A PERSONAL SPACE",
        "PROFILE_FACTS": "".join('<div><dt>' + text(item["label"]) + '</dt><dd>' + text(item["value"]) + '</dd></div>' for item in profile.get("details", []) if profile["published"]),
        "MARQUEE": text((" · ".join([data["name"], *data["keywords"]]) + " · ") * 5),
    }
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
        "HERO_ORIGINAL_ALT": text(portrait.get("originalAlt", data["name"] + " 提供的完整图片")),
        "HERO_PICTURE": portrait_picture,
        "BLUEPRINT_IMAGE": image(portrait["blueprintImage"]),
        "BLUEPRINT_ALT": text(portrait["alt"]),
        "PORTRAIT_LABEL": "形象图占位 · 待替换" if portrait["isPlaceholder"] else "",
        "BLUEPRINT_LABEL": "个人档案图占位 · 待替换" if portrait["isPlaceholder"] else text(data["name"] + " / PERSONAL SPACE"),
        "PHOTO_STATE": "IMAGE / TO COME" if portrait["isPlaceholder"] else "ART / ILLUSTRATION" if portrait["kind"] == "illustration" else "PHOTO / PERSONAL",
        "PORTRAIT_EXPLANATION": text(portrait["note"]),
    })
    github = next((item for item in data["links"] if item["platform"] == "github"), {})
    github_url = link(github.get("url"))
    replacements["NAV_GITHUB_OPEN"] = '<a class="nav__github" href="' + github_url + '" target="_blank" rel="noopener" aria-label="' + text(data["name"]) + ' 的 GitHub">' if github_url else '<span hidden>'
    replacements["NAV_GITHUB_CLOSE"] = "</a>" if github_url else "</span>"
    replacements["GITHUB_PROJECT_LINK"] = '<a class="text-link github-project-link" href="' + github_url + '" target="_blank" rel="noopener">在 GitHub 看更多 <span aria-hidden="true">↗</span></a>' if github_url else ""
    personal_links = []
    for item in data["links"]:
        href = link(item["url"])
        if href:
            personal_links.append('<a href="' + href + '" target="_blank" rel="noopener">' + text(item["label"]) + '</a>')
    replacements["PERSONAL_LINKS"] = '<nav class="personal-links" aria-label="社交主页">' + "".join(personal_links) + '</nav>' if personal_links else ""

    feature = data["writing"]["feature"]
    writing_items = published(data["writing"]["items"])
    writing = ""
    if feature["published"]:
        cover = image(feature.get("image"))
        feature_visual = '<span class="feat__frame feat__frame--paper"><img class="feat__img" src="' + cover + '" alt="" loading="lazy" /></span>' if cover else ""
        body = feature_visual + '<div class="feat__body"><h3 class="feat__title">' + text(feature["title"]) + '</h3><p class="feat__dek">' + text(feature["summary"]) + '</p><div class="feat__meta"><span>' + text(feature["tag"]) + '</span><span class="dotsep"></span><span>' + text(feature["date"]) + '</span></div><span class="feat__read">阅读原文 <span aria-hidden="true">↗</span></span></div>'
        writing += entry(feature, "feat" if cover else "feat feat--text", body, True)
    if writing_items:
        writing += '<div class="writing__list">'
    for number, item in enumerate(writing_items, 2 if feature["published"] else 1):
        body = '<span class="wpost__idx">' + str(number).zfill(2) + '</span><div class="wpost__body"><h3 class="wpost__title">' + text(item["title"]) + '</h3><div class="wpost__meta"><span class="wpost__tag">' + text(item["tag"]) + '</span></div></div><span class="wpost__thumb placeholder-thumbnail" aria-hidden="true">' + text(item["category"].upper()) + '</span>'
        writing += entry(item, "wpost", body, True)
    if writing_items:
        writing += '</div>'
    writing_count = len(writing_items) + int(feature["published"])
    replacements["WRITING"] = writing or '<div class="section-empty"><h3>文字，留给下一次分享。</h3><p>这里还没有公开的文章。先看看我的照片，或正在做的项目。</p><div class="section-empty__links"><a class="text-link" href="#shoot">看看照片 <span aria-hidden="true">→</span></a><a class="text-link" href="#build">了解项目 <span aria-hidden="true">→</span></a></div></div>'
    replacements["WRITING_STATE"] = "" if writing_count else " writing--empty"
    replacements["WRITING_GRID_STATE"] = 'data-feature-hidden="' + str(not feature["published"]).lower() + '" data-list-hidden="' + str(not writing_items).lower() + '"'
    replacements["WRITING_LEAD"] = text(data["sections"]["writing"])
    replacements["WRITING_NOTE"] = f"{writing_count} 篇公开文章" if writing_count else ""
    replacements["SEARCH_VISIBILITY"] = "" if writing_count else "hidden"
    replacements["HERO_SECONDARY"] = '<a href="#writing" class="btn btn--link">读些记录 <span class="arr">→</span></a>' if writing_count else '<a href="#about" class="btn btn--link">认识一下 <span class="arr">→</span></a>'

    replacements.update(render_gallery(data))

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
        source_link = '<a class="project-case__visit project-case__source" href="' + source_href + '" target="_blank" rel="noopener">GitHub 源码 <span aria-hidden="true">↗</span></a>' if source_href else ""
        body = '<span class="queue__name">' + text(item["name"]) + '</span><span class="queue__desc">' + text(item["description"]) + "</span>"
        status = '<span class="queue__status">' + text(item["status"]) + '</span>'
        story = item["story"]
        if any(value.strip() for value in story.values()):
            paragraphs = "".join('<div><h4>' + label + '</h4><p>' + text(story[key]) + '</p></div>' for key, label in (("question", "起点"), ("approach", "做法"), ("next", "下一步")) if story[key].strip())
            visit = '<a class="project-case__visit" href="' + href + '" target="_blank" rel="noopener">访问项目 →</a>' if href else ""
            actions = '<div class="project-case__links">' + visit + source_link + '</div>' if visit or source_link else ""
            content = '<details class="project-case"><summary><span class="queue__link">' + body + '</span>' + status + '<span class="project-case__toggle"><span class="sr-only">项目笔记</span></span></summary><div class="project-case__body">' + paragraphs + actions + '</div></details>'
        else:
            content = ('<a class="queue__link" href="' + href + '" target="_blank" rel="noopener">' + body + '</a>' if href else '<span class="queue__link">' + body + '</span>') + status + source_link
        projects.append('<li class="queue__project">' + content + '</li>')
    replacements["PROJECTS"] = "".join(projects) or '<li class="quiet-empty">新的项目会在准备好后放到这里。</li>'
    project_count = len(project_items)
    replacements["PROJECT_LEAD"] = text(data["sections"]["projects"]) + (f" · {project_count} 项可查看" if project_count else "")
    replacements["PROJECT_NOTE"] = "展开项目笔记，看看起点与下一步" if project_count else "项目主页与代码链接待填写"
    replacements["PROJECT_LABEL"] = "正在实践" if project_count else "新的实践正在整理"
    replacements["TERMINAL"] = text("\n".join([data["terminal"]["command"], *data["terminal"]["lines"]]))
    visual_project = next((item for item in project_items if item["image"]), None)
    if visual_project:
        visual = '<img src="' + image(visual_project["image"]) + '" alt="' + text(visual_project["imageAlt"]) + '" width="1440" height="1000" loading="lazy" />'
        caption = '<span>' + text(visual_project["name"]) + ' · 公开首页</span>'
        if visual_project["url"]:
            visual = '<a class="project-preview__image" href="' + link(visual_project["url"]) + '" target="_blank" rel="noopener" aria-label="访问 ' + text(visual_project["name"]) + '（新窗口）">' + visual + '</a>'
            caption += '<a href="' + link(visual_project["url"]) + '" target="_blank" rel="noopener">打开项目 <span aria-hidden="true">↗</span></a>'
        replacements["BUILD_VISUAL"] = '<figure class="project-preview" data-reveal>' + visual + '<figcaption>' + caption + '</figcaption></figure>'
        replacements["BUILD_EXPLANATION"] = "Lab 区域展示研究与实践的记录方向，以及已存在项目的公开界面和访问入口。项目内容以其网站的当前页面为准。"
    else:
        replacements["BUILD_VISUAL"] = '<div class="build__terminal" role="img" aria-label="构建过程示意动画，不代表项目的实时状态" data-build data-reveal><div class="term__bar"><i></i><i></i><i></i></div><div class="term__body"><pre class="term__code" data-typed aria-hidden="true">' + replacements["TERMINAL"] + '</pre><div class="term__compile"><span class="term__ver">示意动画 · <span data-compile-label>静态预览</span></span><div class="term__bar2"><i data-progress-bar style="width:100%"></i></div><span class="term__pct" data-progress-num>100%</span></div></div></div>'
        replacements["BUILD_EXPLANATION"] = "Build 区域的终端与进度条用于模板动画演示，不表示真实项目的运行或完成情况。"

    contact = data["contact"]
    email = contact.get("email", "").strip()
    contact_html = (
        '<div class="cbar__item cbar__item--mail" data-email-contact><span class="cbar__lbl">EMAIL / 写信给我</span>'
        '<a class="cbar__val cbar__val--mail" data-email-address href="mailto:' + text(email) + '">' + text(email) + '</a>'
        '<button type="button" class="email-copy" data-copy-email hidden>复制邮箱</button>'
        '<p class="email-feedback" data-email-feedback role="status" aria-live="polite" aria-atomic="true"></p></div>'
    ) if email else ""
    for label, value, caption in [("GITHUB", github.get("url", ""), github.get("handle", "[GitHub 待填写]")), ("SOCIAL", contact.get("socialUrl", ""), contact["socialLabel"])]:
        href = link(value)
        body = '<span class="cbar__lbl">' + label + '</span><span class="cbar__val">' + text(public_copy(caption, "访问主页")) + "</span>"
        if href:
            contact_html += '<a class="cbar__item" href="' + href + '" target="_blank" rel="noopener">' + body + "</a>"
    qr = image(contact.get("qrImage"))
    if qr:
        qr_label = text(public_copy(contact["qrLabel"], "联系二维码"))
        contact_html += '<div class="cbar__item"><span class="cbar__lbl">CONNECT</span><div class="qr"><img class="qr__img" src="' + qr + '" alt="' + qr_label + '" loading="lazy"></div><span class="cbar__note">' + qr_label + "</span></div>"
    has_contact = bool(contact_html or personal_links)
    replacements["CONTACT_BAR"] = '<div class="contact__bar">' + contact_html + '</div>' if contact_html else ('<div class="contact-empty"><a class="text-link" href="#build">继续看看我的项目 <span aria-hidden="true">→</span></a></div>' if not personal_links else "")
    replacements["CONTACT_TITLE"] = "Let’s talk." if has_contact else "See you."
    replacements["CONTACT_LINE"] = text(public_copy(contact["line"], "可以通过以下方式找到我。")) if has_contact else "谢谢你来到这里。公开联系方式会在准备好后更新。"
    replacements["CONTACT_AVAILABLE"] = str(has_contact).lower()
    replacements["CONTACT_STATE"] = "可以通过以下方式联系" if has_contact else "联系方式尚未公开"
    replacements["CONTACT_EXPLANATION"] = "已公开的联系方式可在首页联系区查看。" if has_contact else "目前尚未公开联系方式。资料准备好后，会统一更新首页联系区。"

    services = data.get("services", {})
    replacements["NAV_SERVICES"] = ""
    replacements["SERVICES_CONTENT"] = ""
    if services.get("published"):
        if not has_contact:
            raise ContentError("services：请先设置有效联系方式，再公开服务模块。")
        rows = []
        for item in published(services["items"]):
            rows.append('<li><h3>' + text(item["title"]) + '</h3><div><p>' + text(item["summary"])
                        + '</p><p class="service-deliverable"><span>交付内容</span>' + text(item["deliverable"]) + '</p></div></li>')
        replacements["SERVICES_CONTENT"] = (
            '<section class="services" id="services" tabindex="-1" aria-labelledby="services-title">'
            '<h2 id="services-title">' + text(services["title"]) + '</h2><p class="services__intro">' + text(services["intro"]) + '</p>'
            '<ul class="services__list">' + ''.join(rows) + '</ul><a class="text-link" href="#contact">联系我，聊聊具体需求 <span aria-hidden="true">→</span></a></section>'
        )
        replacements["NAV_SERVICES"] = '<a href="#services">服务与合作</a><span class="sep">·</span>'

    pages = {
        "index.html": compile_template("index.html", replacements),
        "privacy/index.html": compile_template("privacy.html", replacements),
        "assets/favicon.svg": compile_template("favicon.svg", replacements),
    }
    # All content and both templates are validated before overwriting any page.
    for destination, document in pages.items():
        write_atomic(ROOT / destination, document)
    print(f"已生成 {data['name']} 的首页与网站说明。", flush=True)
    return data


if __name__ == "__main__":
    try:
        render()
    except (ContentError, OSError) as error:
        print(f"生成失败：{error}", file=sys.stderr)
        sys.exit(1)
