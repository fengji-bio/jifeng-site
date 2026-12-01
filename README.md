# Ji Feng · 个人静态网站引擎

一个仅依赖 Python 标准库的静态站点生成器：`data/content.json` 存内容，
`templates/` 存模板，`build.py` 渲染页面，`package.py` 打包部署产物。
站点中英双语：中文在根目录，英文在 `en/`。

## 用法

```bash
python build.py                          # 渲染中文 index.html、privacy/ 与英文 en/、en/privacy/
python package.py                        # 生成 ji-feng-public.zip / ji-feng-template.zip（上级目录）
python preview.py                        # 本地预览服务器
python -m unittest discover -s tests     # 运行发布约束测试
```

构建会先渲染中英两套页面，全部成功才写盘；任何一处内容校验失败都不会覆盖线上产物。

生成的页面：

| 文件 | 说明 |
| - | - |
| `index.html` / `en/index.html` | 中文 / 英文首页（经历与荣誉在 About 区块底部横带） |
| `privacy/index.html` / `en/privacy/index.html` | 隐私说明页 |
| `404.html` | 找不到页面时显示，自包含样式，不依赖外部 CSS |
| `robots.txt` | 允许抓取，并指向 sitemap（站点地址取自 `site.url`） |
| `sitemap.xml` | 四个页面，每条带中英 `hreflang` 互指 |

`site.url` 为空时不输出 canonical、不写 sitemap 地址，页面标 `noindex`；填好地址重新构建才会被收录。

所有 `css/…`、`js/…` 引用在构建时会自动附加内容哈希（`?v=8 位十六进制`）：文件内容变了，地址就变，访客不会用到缓存里的旧样式；不需要手工维护版本号。

## 自托管字体

站点不依赖 Google Fonts：`css/fonts.css` 用本地 `@font-face` 声明，字体文件在 `assets/fonts/`。

- **Playfair Display、Inter** —— 使用 @fontsource 的 Latin 子集（每个字重约 22–24 KB）。
- **Noto Serif SC、Noto Sans SC** —— 从 Google Fonts 的分片文件合并后，按站点实际用到的约 720 个字符用 `fonttools` 裁成子集（每个字重约 100–135 KB），避免整包中文字体数 MB 的下载。

新增内容若用到子集之外的字符，会回落到系统字体（显示正常，只是字形略变）。要重新裁子集：

```bash
python tools/subset_fonts.py   # 需要 fonttools：pip install fonttools
```

字符集取自构建产物与 `data/` 里的全部文本，加了新内容后先 `python build.py` 再运行即可。

## 双语结构

- `data/content.json` —— 中文内容；`data/content.en.json` —— 英文内容，两者结构必须一一对应
  （字段、列表条数都相同），否则构建会报错并指出差异位置。
- `data/strings.json` —— 界面文案，分 `zh` / `en` 两套，各有 `ui`（导航、按钮）、`build`（各区块标题与空状态）、
  `gallery`（相册）、`js`（前端脚本提示）、`meta`（SEO/分享）、`privacy`（隐私页）六个小节。
- 英文页写在 `en/` 子目录，构建时会把 `css/…`、`js/…`、`assets/…` 统一重定基为 `../` 前缀；
  中文页不受影响。两条语言互跳链接在导航右上角，隐私页导航栏也有各自的语言切换。
- 只改中文会让 `content.en.json` 结构对不上而构建失败——这是有意的，避免英文版悄悄缺段落。

## 目录

- `data/content.json` `data/content.en.json` —— 中英站点内容（文章、照片、导航、联系信息）
- `data/strings.json` —— 中英界面文案
- `templates/` —— 页面模板与 favicon 源文件
- `css/` `js/` —— 手写样式与脚本（构建时原样进入产物）
- `assets/` —— 图片素材与自托管字体（`assets/fonts/`）
- `tools/subset_fonts.py` —— 按站点用字重新裁剪中文字体子集
- `.github/workflows/deploy.yml` —— GitHub Actions：测试 → 构建 → 发布到 GitHub Pages

## 测试

`tests/test_publication.py` 校验发布约束：未发布内容不得进入产物、联系方式渠道生效才展示、
分享元数据需要真实站点地址等。

## License

MIT
