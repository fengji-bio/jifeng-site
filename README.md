# Ji Feng · 个人静态网站引擎

一个仅依赖 Python 标准库的静态站点生成器：`data/content.json` 存内容，
`templates/` 存模板，`build.py` 渲染页面，`package.py` 打包部署产物。

## 用法

```bash
python build.py                          # 渲染 index.html 与 privacy/（写入站点根目录）
python package.py                        # 生成 ji-feng-public.zip / ji-feng-template.zip（上级目录）
python preview.py                        # 本地预览服务器
python -m unittest discover -s tests     # 运行发布约束测试
```

## 目录

- `data/content.json` —— 全部站点内容（文章、照片、导航、联系信息）
- `templates/` —— 页面模板与 favicon 源文件
- `css/` `js/` —— 手写样式与脚本（构建时原样进入产物）
- `assets/` —— 图片素材
- `.github/workflows/deploy.yml` —— GitHub Actions：测试 → 构建 → 发布到 GitHub Pages

## 测试

`tests/test_publication.py` 校验发布约束：未发布内容不得进入产物、联系方式渠道生效才展示、
分享元数据需要真实站点地址等。

## License

MIT
