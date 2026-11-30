"""Public photo collections. Private couple memories remain in their own project."""

import html

from content import image_url


def esc(value):
    return html.escape(str(value), quote=True)


def fill(template, **values):
    for key, value in values.items():
        template = template.replace("{" + key + "}", str(value))
    return template


def render_gallery(data, copy):
    g = copy["gallery"]
    gallery = data.get("gallery", {})
    collections = gallery.get("collections", [])
    photos = [item for item in data["videos"] if item["published"]]
    titles = {item["id"]: item["title"] for item in collections}
    featured = sum(item.get("featured", True) for item in photos)

    def count_label(count):
        return fill(g["count"], n=count) if count else g["count_pending"]

    def filter_link(identifier, title, description, count, topic=False):
        body = '<span class="photo-topic__body"><span class="photo-topic__title">' + esc(title) + '</span>'
        if topic:
            body += '<span class="photo-topic__description">' + esc(description) + '</span>'
        body += '</span><span class="photo-topic__count">' + esc(count_label(count)) + '</span>'
        return ('<a class="' + ('photo-topic' if topic else 'photo-choice') + '" href="?album=' + esc(identifier)
                + '#shoot" data-photo-filter="' + esc(identifier) + '" data-view-title="' + esc(title)
                + '" data-view-description="' + esc(description) + '" aria-controls="photo-grid">' + body + '</a>')

    choices = filter_link("featured", g["featured_title"], g["featured_desc"], featured)
    choices += filter_link("all", g["all_title"], g["all_desc"], len(photos))
    relationship = gallery.get("relationship", {})
    love_title = relationship.get("title", g["love_origin"])
    love_description = relationship.get("description", g["love_pending"])
    love_url = relationship.get("url", "")
    love_body = ('<span class="photo-topic__body"><span class="photo-topic__title">' + esc(love_title)
                 + '</span><span class="photo-topic__description">' + esc(love_description) + '</span>'
                 + '<span class="photo-topic__origin">' + esc(g["love_origin"]) + '</span></span>')
    love = ('<a class="photo-topic photo-topic--relationship" href="' + esc(love_url)
            + '" target="_blank" rel="noopener noreferrer">' + love_body
            + '<span class="photo-topic__count">' + esc(g["love_enter"]) + ' <span aria-hidden="true">↗</span><span class="sr-only">' + esc(copy["ui"]["new_window"]) + '</span></span></a>') if love_url else (
                '<div class="photo-topic photo-topic--relationship">' + love_body
                + '<span class="photo-topic__count">' + esc(g["love_pending"]) + '</span></div>')
    topics = []
    for index, item in enumerate(collections):
        count = sum(photo.get("collection", "") == item["id"] for photo in photos)
        topics.append(filter_link(item["id"], item["title"], item["description"], count, True))
        if index == 0:
            topics.append(love)
    if not collections:
        topics.append(love)

    figures = []
    for item in photos:
        cover = image_url(item.get("image", ""))
        generated = item.get("kind") == "generated"
        alt = item.get("alt", "").strip() or item["title"]
        if generated:
            alt = g["ai_prefix"] + alt
        media = ('<a class="gallery-photo__open" href="' + esc(cover) + '" target="_blank" rel="noopener" data-photo-open'
                 + ' aria-label="' + esc(fill(g["zoom"], title=item["title"])) + '"><img src="' + esc(cover) + '" alt="' + esc(alt)
                 + '" loading="lazy" decoding="async"><span class="gallery-photo__expand">' + esc(g["zoom_hint"]) + ' <span aria-hidden="true">↗</span></span></a>') if cover else ''
        metadata = []
        collection_title = titles.get(item.get("collection", ""))
        if collection_title:
            metadata.append('<span>' + esc(collection_title) + '</span>')
        if item.get("takenAt"):
            metadata.append('<time datetime="' + esc(item["takenAt"]) + '">' + esc(item["takenAt"].replace('-', '.')) + '</time>')
        if item.get("location"):
            metadata.append('<span>' + esc(item["location"]) + '</span>')
        if generated:
            metadata.append('<span>' + esc(g["ai_badge"]) + (' · ' + esc(item["style"]) if item.get("style") else '') + '</span>')
        visit = '<a class="gallery-photo__story" href="' + esc(item["url"]) + '" target="_blank" rel="noopener">' + esc(g["related"]) + ' <span aria-hidden="true">↗</span></a>' if item["url"] else ''
        figures.append('<figure class="gallery-photo" data-photo-collection="' + esc(item.get("collection", ""))
                       + '" data-photo-featured="' + str(item.get("featured", True)).lower() + '">' + media
                       + '<figcaption><div class="gallery-photo__meta">' + ''.join(metadata) + '</div><h4>' + esc(item["title"])
                       + '</h4><p class="gallery-photo__summary">' + esc(item["summary"]) + '</p>' + visit + '</figcaption></figure>')
    markup = ('<div class="photo-gallery" data-photo-gallery>'
              '<aside class="photo-gallery__browse" id="photo-collections" tabindex="-1" aria-label="' + esc(g["collections_aria"]) + '"><div class="photo-choices">' + choices + '</div>'
              '<div class="photo-topics">' + ''.join(topics) + '</div></aside>'
              '<div class="photo-gallery__stage" id="photo-selection" tabindex="-1"><header class="photo-gallery__heading"><h3 data-photo-view-title>' + esc(g["all_title"]) + '</h3>'
              '<div class="photo-gallery__tools"><p data-photo-view-count>' + esc(count_label(len(photos))) + '</p>'
              '<a class="photo-gallery__jump" href="#photo-collections">' + esc(g["choose_topic"]) + ' <span aria-hidden="true">↓</span></a></div></header>'
              '<p class="photo-gallery__description" data-photo-view-description>' + esc(g["all_desc"]) + '</p>'
              '<div class="photo-grid" id="photo-grid" tabindex="-1">' + ''.join(figures) + '</div>'
              '<div class="photo-gallery__empty" data-photo-empty' + (' hidden' if photos else '') + '><h4>' + esc(g["empty_title"]) + '</h4>'
              '<p data-photo-empty-copy>' + esc(g["empty_copy"]) + '</p><a href="?album=all#shoot" data-photo-reset>' + esc(g["empty_reset"]) + ' <span aria-hidden="true">→</span></a></div>'
              '<p class="sr-only" data-photo-status role="status" aria-live="polite" aria-atomic="true"></p>'
              '<noscript><p class="photo-gallery__description">' + esc(g["noscript"]) + '</p></noscript></div></div>'
              '<dialog class="photo-viewer" data-photo-viewer aria-labelledby="photo-viewer-title">'
              '<div class="photo-viewer__bar"><p data-viewer-count></p><button type="button" data-viewer-close>' + esc(g["close"]) + ' <span aria-hidden="true">×</span></button></div>'
              '<div class="photo-viewer__image"><img alt="" data-viewer-image><p data-viewer-error hidden>' + esc(g["viewer_error"]) + '</p></div>'
              '<div class="photo-viewer__caption"><div><h3 id="photo-viewer-title" data-viewer-title></h3><p data-viewer-caption></p></div>'
              '<a data-viewer-original target="_blank" rel="noopener">' + esc(g["viewer_original"]) + ' <span aria-hidden="true">↗</span></a></div>'
              '<div class="photo-viewer__steps"><button type="button" data-viewer-prev>' + esc(g["prev"]) + '</button><span class="sr-only" data-viewer-status role="status" aria-live="polite"></span><button type="button" data-viewer-next>' + esc(g["next"]) + '</button></div></dialog>')
    return {"PHOTO_GALLERY": markup, "VIDEO_STATE": " shoot--collections", "VIDEO_LEAD": esc(data["sections"]["video"])}
