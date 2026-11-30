"""Publishing boundaries: drafts stay private, valid content remains reachable."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import build
import content


def rendered(data):
    pages = {}
    def save(path, document):
        pages[path.relative_to(content.ROOT).as_posix()] = document
    with patch("build.load_content", return_value=data), patch("build.write_atomic", side_effect=save), patch("builtins.print"):
        build.render()
    return pages


class PublicationTests(unittest.TestCase):
    def setUp(self):
        # Synthetic records never replace the user's real content file.
        self.data = {
            "name": "Ji Feng", "monogram": "JF", "description": "Personal website",
            "site": {"url": "", "shareImage": "assets/jifeng-paper.png", "shareAlt": "Blue paper"},
            "profile": {"published": False, "focus": "Draft", "topic": "Draft", "format": "Draft", "project": "Draft", "interests": ["Draft"], "experience": "Draft"},
            "keywords": ["Notes"], "terminal": {"command": "projects", "lines": ["Preview"]},
            "now": [{"published": False, "label": "Now", "title": "Draft", "detail": "Draft", "target": "writing"}],
            "journey": [{"published": False, "when": "Draft", "title": "Draft", "detail": "Draft"}],
            "sections": {"writing": "Notes", "video": "Moments", "projects": "Projects"},
            "hero": {"kicker": "Personal space", "lines": ["Welcome"]}, "about": ["Ji Feng"],
            "portrait": {"heroImage": "assets/jifeng-paper.png", "heroFallback": "", "blueprintImage": "assets/jifeng-paper.png", "isPlaceholder": False, "alt": "Blue paper", "note": "Illustration", "kind": "illustration"},
            "links": [{"platform": "github", "label": "GitHub", "url": "", "handle": ""}, {"platform": "x", "label": "X", "url": "", "handle": ""}],
            "writing": {
                "feature": {"published": False, "title": "Draft", "summary": "Draft", "tag": "Learning", "category": "Learning", "date": "", "url": "", "image": ""},
                "items": [{"published": False, "title": "Draft", "tag": "Life", "category": "Life", "url": ""}],
            },
            "videos": [{"published": False, "title": "Draft", "summary": "Draft", "tag": "Life", "medium": "Image", "url": "", "image": ""}],
            "projects": [{"published": False, "name": "Draft", "description": "Draft", "url": "", "status": "", "image": "", "imageAlt": "", "story": {"question": "", "approach": "", "next": ""}}],
            "contact": {"line": "", "email": "", "socialUrl": "", "socialLabel": "", "qrImage": "", "qrLabel": ""},
        }

    def test_drafts_do_not_enter_public_html_or_asset_allowlist(self):
        for key in ("focus", "topic", "format", "project", "experience"):
            self.data["profile"][key] = "PRIVATE_DRAFT"
        self.data["profile"]["interests"] = ["PRIVATE_DRAFT"]
        for group, key in (("now", "title"), ("journey", "title"), ("videos", "title"), ("projects", "name")):
            for item in self.data[group]:
                if not item["published"]:
                    item[key] = "PRIVATE_DRAFT"
        self.data["writing"]["feature"]["title"] = "PRIVATE_DRAFT"
        self.data["writing"]["feature"]["image"] = "assets/shoot-bg.webp"
        for item in self.data["writing"]["items"]:
            item["title"] = "PRIVATE_DRAFT"
        pages = rendered(self.data)
        self.assertNotIn("PRIVATE_DRAFT", "".join(pages.values()))
        # 干净检出没有已生成页面（index.html 属构建产物）；本断言只关心图片白名单
        with patch.object(build, "PUBLIC_FILES", ()):
            public = build.public_files(self.data)
        self.assertNotIn("assets/shoot-bg.webp", public)
        self.assertIn("writing--empty", pages["index.html"])
        self.assertIn("data-photo-empty>", pages["index.html"])

    def test_english_pages_are_translated_and_rebased(self):
        pages = rendered(self.data)
        self.assertIn("en/index.html", pages)
        self.assertIn("en/privacy/index.html", pages)
        english = pages["en/index.html"]
        self.assertIn('<html lang="en">', english)
        self.assertIn('href="../assets/favicon.svg"', english)
        self.assertRegex(english, r'src="\.\./js/main\.js\?v=[0-9a-f]{8}"')
        self.assertNotIn("{{", english + pages["en/privacy/index.html"])
        self.assertIn('lang="zh-CN"', english)

    def test_privacy_pages_link_to_each_other_language(self):
        pages = rendered(self.data)
        self.assertIn('href="../en/privacy/"', pages["privacy/index.html"])
        self.assertIn('href="../../privacy/"', pages["en/privacy/index.html"])

    def test_english_content_must_match_the_chinese_structure(self):
        with self.assertRaisesRegex(content.ContentError, "英文版有 1 条"):
            content.check_parity({"now": [{"title": "a"}, {"title": "b"}]}, {"now": [{"title": "a"}]})
        with self.assertRaisesRegex(content.ContentError, "缺少字段"):
            content.check_parity({"now": [{"title": "a", "label": "b"}]}, {"now": [{"title": "a"}]})

    def test_published_article_and_photo_have_real_content(self):
        feature = self.data["writing"]["feature"]
        feature.update(published=True, title="A public note", url="https://example.com/note", summary="A readable record", tag="Learning", date="2026-10-18")
        moment = self.data["videos"][0]
        moment.update(published=True, title="A public image", image="assets/jifeng-paper.png", summary="An illustration")
        page = rendered(self.data)["index.html"]
        self.assertIn('href="https://example.com/note"', page)
        self.assertIn("A public image", page)
        self.assertIn("1 篇公开文章", page)
        self.assertNotIn('class="writing writing--empty"', page)
        self.assertNotIn('class="shoot shoot--empty"', page)
        self.assertIn("读些记录", page)

    def test_contact_only_becomes_available_with_a_channel(self):
        page = rendered(self.data)["index.html"]
        self.assertIn("See you.", page)
        self.assertNotIn('href="mailto:', page)
        self.assertNotIn("二维码占位", page)
        self.data["links"][1]["url"] = "https://example.com/profile"
        page = rendered(self.data)["index.html"]
        self.assertIn("Let’s talk.", page)
        self.assertIn('data-contact-available="true"', page)
        self.assertIn('href="https://example.com/profile"', page)

    def test_share_metadata_requires_real_site_address(self):
        self.assertIn('content="noindex,follow"', build.metadata(self.data))
        self.assertNotIn('rel="canonical"', build.metadata(self.data))
        self.data["site"]["url"] = "https://example.com/personal/"
        self.data["name"] = '</script><script>alert(1)</script>'
        result = build.metadata(self.data)
        self.assertIn('href="https://example.com/personal/"', result)
        self.assertIn('https://example.com/personal/assets/jifeng-paper.png', result)
        self.assertNotIn("</script><script>", result)

    def test_cannot_publish_an_unreadable_article(self):
        self.data["writing"]["feature"]["published"] = True
        original_read = Path.read_text
        def read(path, *args, **kwargs):
            if path == content.ROOT / "data/content.json":
                return json.dumps(self.data)
            return original_read(path, *args, **kwargs)
        with patch.object(Path, "read_text", read):
            with self.assertRaisesRegex(content.ContentError, "公开文章需要标题"):
                content.load_content()

    def test_journey_and_honours_appear_once_published(self):
        self.data["journey"] = [{"published": True, "when": "2022.09", "title": "本科起点", "detail": "食品科学与工程"}]
        self.data["achievements"] = [{"published": True, "when": "2025", "title": "金晔杯二等奖", "issuer": "金晔杯",
                                      "summary": "植物基益生菌酸奶", "category": "竞赛", "image": "", "imageAlt": "",
                                      "redacted": False}]
        page = rendered(self.data)["index.html"]
        self.assertIn("journey__list", page)
        self.assertIn("本科起点", page)
        self.assertIn("achievements__list", page)
        self.assertIn("金晔杯二等奖", page)
        self.assertIn("植物基益生菌酸奶", page)

    def test_not_found_page_robots_and_sitemap_follow_the_site_address(self):
        self.data["site"]["url"] = "https://example.github.io/site/"
        pages = rendered(self.data)
        not_found = pages["404.html"]
        self.assertIn('href="https://example.github.io/site/"', not_found)
        self.assertIn("This page has moved on.", not_found)
        self.assertIn("<style", not_found)
        self.assertNotIn('<link rel="stylesheet"', not_found)
        self.assertIn("Sitemap: https://example.github.io/site/sitemap.xml", pages["robots.txt"])
        sitemap = pages["sitemap.xml"]
        self.assertIn("<loc>https://example.github.io/site/</loc>", sitemap)
        self.assertIn("<loc>https://example.github.io/site/en/privacy/</loc>", sitemap)
        self.assertIn('hreflang="zh-CN"', sitemap)
        self.assertEqual(sitemap.count("<url>"), 4)

    def test_head_announces_the_other_language(self):
        strings = content.load_strings()
        self.assertIn('content="en_US"', build.metadata(self.data, strings, "zh"))
        self.assertIn('content="zh_CN"', build.metadata(self.data, strings, "en"))


if __name__ == "__main__":
    unittest.main()
