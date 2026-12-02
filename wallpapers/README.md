# maoTV 壁纸库

电视软件（TVBox / FongMi 影视等）专用壁纸库。

## 规格

- 尺寸：1920 × 1080（16:9）
- 格式：JPEG
- 选图原则：画面简洁、无文字/水印、层次柔和、适合电视端作为背景
- 来源：Lorem Picsum（图片源自 Unsplash，可免费使用）

## 默认壁纸

配置中 `wallpaper` 字段默认指向：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/wallpapers/05-dark-sea.jpg
```

选用暗海风暴图，深色背景对 TVBox/FongMi 的白色文字更友好。

## 文件清单

| 文件 | 名称 | 来源 ID |
|---|---|---|
| `01-lake-forest.jpg` | 湖畔森林 | 10 |
| `02-fjord.jpg` | 峡湾海岸 | 1015 |
| `03-red-mountain.jpg` | 赤色山峦 | 1016 |
| `04-green-highland.jpg` | 青翠高地 | 1018 |
| `05-dark-sea.jpg` | 暗海风暴 | 1019 |
| `06-waterfall.jpg` | 森林瀑布 | 1039 |
| `07-yosemite.jpg` | 山谷晨光 | 1043 |
| `08-coast.jpg` | 海湾礁石 | 1050 |
| `09-city-sunset.jpg` | 城市黄昏 | 1067 |

机器可读清单：`index.json`。

## 使用

在 TVBox / FongMi 配置中把 `wallpaper` 改成上面任意一个直链即可。由于新文件名不会命中旧 CDN 缓存，通常无需手动 purge；若改了已有文件内容，可用：

```
https://purge.jsdelivr.net/gh/guaishouaotuman/maoTV@main/wallpapers/<文件名>
```
