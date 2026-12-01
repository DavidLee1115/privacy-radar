# PrivacyRadar · AI 训练与隐私条款索引

选用 SaaS 工具之前，可以先查一件事：厂商提到的训练开关，管的是哪些模型、哪些数据、哪个方案？在 PrivacyRadar 搜索产品名，展开「检视证据」，就能点进引文对应的政策原页。[打开 PrivacyRadar](https://davidlee1115.github.io/privacy-radar/)

2026 年 11 月 29 日的快照收录 **220 个产品**，同一公司可以有多款产品。**33 个**能从摘录中初步辨认训练立场，**139 个**摘录不足以判断，另有 **48 个**因来源、适用范围或分析结果待核而未分类。**786 段**引文有对应来源，分布在 **206 个**产品记录里。[固定版本的公开 JSON](https://raw.githubusercontent.com/DavidLee1115/privacy-radar/397742584ed296107b944dd3b2eb24f0e4d3a966/data/privacy.json)

![PrivacyRadar 英文首页，显示 220 个产品及三组分类数字](docs/launch/overview.png)

## 从一个有开关的产品开始

Spline 政策第 2.10 节写到，自家模型的内容训练在个人账户中默认开启，可在个人设置中关闭；企业账户默认关闭。第 2.7 节另谈向第三方授权数据。读者核对开关能控制哪种用途时，需要把两节一起读。产品卡保留了 11 月 30 日更正和历史引文。[Spline 政策原页](https://spline.design/privacy) · [桌面实屏](docs/launch/desktop.png)

搜索 Sanity 可看到另一种情况：历史抓取误收了 Google 的 reCAPTCHA 条款。卡片给出 Sanity 官方 AI 附约和更正日期，并明确提示缺少可匹配的历史引文。[Sanity AI 附约](https://www.sanity.io/legal/tos-ai) · [手机实屏](docs/launch/mobile.png)

## How to read the index

Search by product, then open **Inspect evidence** to read the dated excerpt and follow its source. The November 29, 2026 snapshot covers **220 product records**. Machine readings suggest a training stance for **33**. The excerpts were inconclusive for **139**, and **48** remain unclassified because their source, scope or analysis needs review. The index includes **786 source-linked excerpts across 206 products**. [Open PrivacyRadar](https://davidlee1115.github.io/privacy-radar/)

For a quick example, look up **Spline** and compare sections 2.7 and 2.10. A product can have different terms for different models, account types and uses of data. ZDR and regulatory keywords help locate captured text; check your plan, region, data type and contract before relying on a service guarantee. Quoted policies belong to their respective rights holders. [Desktop screenshot](docs/launch/desktop.png) · [Mobile screenshot](docs/launch/mobile.png)

## 在本机打开同一份公开站点

`gh-pages` 分支存放已部署的静态网页和数据。`main` 包含较早的开发实现及本次发布材料。复核线上数字可以使用上方固定 JSON；查看线上界面的本地副本，可执行：

```sh
git clone --branch gh-pages --single-branch https://github.com/DavidLee1115/privacy-radar.git privacy-radar-pages
cd privacy-radar-pages
python3 -m http.server 4182 --bind 127.0.0.1
```

在浏览器打开 `http://127.0.0.1:4182/`。浏览快照无需 API 密钥。第三方政策及引文的权利归各权利人，整库商业再发行授权尚未核实。资料提供中英文发布短稿及网站截图。[发布材料](docs/LAUNCH_POST.md)
