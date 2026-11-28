"""Public photo collections. Private couple memories remain in their own project."""

import html

from content import image_url


def esc(value):
    return html.escape(str(value), quote=True)


def render_gallery(data):
    gallery = data.get("gallery", {})
    collections = gallery.get("collections", [])
    photos = [item for item in data["videos"] if item["published"]]
    titles = {item["id"]: item["title"] for item in collections}
    featured = sum(item.get("featured", True) for item in photos)

    def filter_link(identifier, title, description, count, topic=False):
        body = '<span class="photo-topic__body"><span class="photo-topic__title">' + esc(title) + '</span>'
        if topic:
            body += '<span class="photo-topic__description">' + esc(description) + '</span>'
        body += '</span><span class="photo-topic__count">' + (str(count) + ' 张' if count else '整理中') + '</span>'
        return ('<a class="' + ('photo-topic' if topic else 'photo-choice') + '" href="?album=' + esc(identifier)
                + '#shoot" data-photo-filter="' + esc(identifier) + '" data-view-title="' + esc(title)
                + '" data-view-description="' + esc(description) + '" aria-controls="photo-grid">' + body + '</a>')

    choices = filter_link("featured", "精选影像", "先留住这些喜欢的瞬间。", featured)
    choices += filter_link("all", "全部照片", "毕业、远行，以及生活中的片刻。", len(photos))
    relationship = gallery.get("relationship", {})
    love_title = relationship.get("title", "我们的一百件事")
    love_description = relationship.get("description", "把一起完成的小事，慢慢存成共同的回忆。")
    love_url = relationship.get("url", "")
    love_body = ('<span class="photo-topic__body"><span class="photo-topic__title">' + esc(love_title)
                 + '</span><span class="photo-topic__description">' + esc(love_description) + '</span>'
                 + '<span class="photo-topic__origin">Love Capsule · 独立网站</span></span>')
    love = ('<a class="photo-topic photo-topic--relationship" href="' + esc(love_url)
            + '" target="_blank" rel="noopener noreferrer">' + love_body
            + '<span class="photo-topic__count">进入网站 <span aria-hidden="true">↗</span><span class="sr-only">（新窗口）</span></span></a>') if love_url else (
                '<div class="photo-topic photo-topic--relationship">' + love_body
                + '<span class="photo-topic__count">网站筹备中</span></div>')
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
            alt = "AI 演绎：" + alt
        media = ('<a class="gallery-photo__open" href="' + esc(cover) + '" target="_blank" rel="noopener" data-photo-open'
                 + ' aria-label="放大查看：' + esc(item["title"]) + '"><img src="' + esc(cover) + '" alt="' + esc(alt)
                 + '" loading="lazy" decoding="async"><span class="gallery-photo__expand">放大查看 <span aria-hidden="true">↗</span></span></a>') if cover else ''
        metadata = []
        collection_title = titles.get(item.get("collection", ""))
        if collection_title:
            metadata.append('<span>' + esc(collection_title) + '</span>')
        if item.get("takenAt"):
            metadata.append('<time datetime="' + esc(item["takenAt"]) + '">' + esc(item["takenAt"].replace('-', '.')) + '</time>')
        if item.get("location"):
            metadata.append('<span>' + esc(item["location"]) + '</span>')
        if generated:
            metadata.append('<span>AI 演绎' + (' · ' + esc(item["style"]) if item.get("style") else '') + '</span>')
        visit = '<a class="gallery-photo__story" href="' + esc(item["url"]) + '" target="_blank" rel="noopener">相关记录 <span aria-hidden="true">↗</span></a>' if item["url"] else ''
        figures.append('<figure class="gallery-photo" data-photo-collection="' + esc(item.get("collection", ""))
                       + '" data-photo-featured="' + str(item.get("featured", True)).lower() + '">' + media
                       + '<figcaption><div class="gallery-photo__meta">' + ''.join(metadata) + '</div><h4>' + esc(item["title"])
                       + '</h4><p class="gallery-photo__summary">' + esc(item["summary"]) + '</p>' + visit + '</figcaption></figure>')
    markup = ('<div class="photo-gallery" data-photo-gallery>'
              '<aside class="photo-gallery__browse" id="photo-collections" tabindex="-1" aria-label="选择影像专题"><div class="photo-choices">' + choices + '</div>'
              '<div class="photo-topics">' + ''.join(topics) + '</div></aside>'
              '<div class="photo-gallery__stage" id="photo-selection" tabindex="-1"><header class="photo-gallery__heading"><h3 data-photo-view-title>全部照片</h3>'
              '<div class="photo-gallery__tools"><p data-photo-view-count>' + str(len(photos)) + ' 张</p>'
              '<a class="photo-gallery__jump" href="#photo-collections">选专题 <span aria-hidden="true">↓</span></a></div></header>'
              '<p class="photo-gallery__description" data-photo-view-description>毕业、远行，以及生活中的片刻。</p>'
              '<div class="photo-grid" id="photo-grid" tabindex="-1">' + ''.join(figures) + '</div>'
              '<div class="photo-gallery__empty" data-photo-empty' + (' hidden' if photos else '') + '><h4>照片慢慢攒，日子慢慢过。</h4>'
              '<p data-photo-empty-copy>这一组照片正在整理，之后会放在这里。</p><a href="?album=all#shoot" data-photo-reset>看看全部照片 <span aria-hidden="true">→</span></a></div>'
              '<p class="sr-only" data-photo-status role="status" aria-live="polite" aria-atomic="true"></p>'
              '<noscript><p class="photo-gallery__description">当前展示全部公开照片，点击图片可在新窗口查看原图。</p></noscript></div></div>'
              '<dialog class="photo-viewer" data-photo-viewer aria-labelledby="photo-viewer-title">'
              '<div class="photo-viewer__bar"><p data-viewer-count></p><button type="button" data-viewer-close>关闭 <span aria-hidden="true">×</span></button></div>'
              '<div class="photo-viewer__image"><img alt="" data-viewer-image><p data-viewer-error hidden>图片暂时无法显示，可以尝试打开原图。</p></div>'
              '<div class="photo-viewer__caption"><div><h3 id="photo-viewer-title" data-viewer-title></h3><p data-viewer-caption></p></div>'
              '<a data-viewer-original target="_blank" rel="noopener">打开原图 <span aria-hidden="true">↗</span></a></div>'
              '<div class="photo-viewer__steps"><button type="button" data-viewer-prev>上一张</button><span class="sr-only" data-viewer-status role="status" aria-live="polite"></span><button type="button" data-viewer-next>下一张</button></div></dialog>')
    return {"PHOTO_GALLERY": markup, "VIDEO_STATE": " shoot--collections", "VIDEO_LEAD": esc(data["sections"]["video"])}
