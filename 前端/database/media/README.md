# 图片文件

运行图片在项目根目录 `media/`，当前只有项目图片：

```text
media/project/   # 144 张
```

V1.1 的 `media_asset` 只有 `path / mime / size / is_cover`，**没有作者、许可、来源页字段**。
因此：

- 资源库、传承人、图集、地区影像不在 V1.1 范围，已下线；
- 图片作者/许可不进入数据库，也不在页面逐图展示；
- 公网发布前必须另行确认图片授权范围。

## 放到后端

把 `media/` 复制为后端静态目录：

```text
backend/static/media/project/
```

`projects.json` 的 `media[].path` 形如：

```text
assets/media/project/m0001.jpg
```

后端返回时映射为：

```text
/media/project/m0001.jpg
```

## 上线前必须做

1. 确认每张图片的授权范围；
2. 如需要在页面展示署名/许可，必须在内容层单独维护，不能往 V1.1 14 表里加字段；
3. 生成 400px 缩略图与 WebP/AVIF，列表只加载缩略图；
4. 用户上传的图片要重新编码、剥离 EXIF、限制 MIME/大小、使用 UUID 文件名。