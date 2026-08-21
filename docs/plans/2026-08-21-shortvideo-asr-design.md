# 短视频语音提取工具 — 设计文档 (v1)

日期：2026-08-21
状态：已实现首版骨架，待真实环境联调

## 目标
把抖音等短视频里「人物说的话」提取成文本，部署到服务器，随时用分享链接调用。

## 已确认的需求
1. 提取对象：视频中的人声（语音转文字 ASR）
2. 平台：抖音（首版）+ 腾讯短视频（视频号暂放，签名绑微信难下）
3. 输入：粘贴分享链接 → 返回文本
4. 部署：服务器常驻，随时调用（轻量云 + Docker 方向）
5. ASR：云 API（默认阿里百炼 Paraformer，可插拔）
6. 媒体：必须下载后 ffmpeg 抽音轨（视频文件用完即删）

## 架构
```
分享链接
  -> POST /transcribe
  -> 下载器(按 host 选择: douyin / tencent占位)
  -> ffmpeg 抽 16k 单声道 wav
  -> ASR 客户端(ali / mock)
  -> 返回 {"text": ...}
```
另含 `POST /transcribe/upload`（本地文件）与 `GET /`（网页表单）。

## 目录
```
shortvideo-asr/
  app/main.py            # FastAPI 接口 + 流水线
  app/config.py          # 环境变量配置
  app/audio.py           # ffmpeg 抽音轨
  app/downloaders/       # douyin.py(尽力而为) / tencent.py(占位)
  app/asr/               # base / ali(Paraformer) / mock(测试)
  Dockerfile
  requirements.txt
  .env.example
```

## 关键决策
- ASR 默认 mock，配 DASHSCOPE_API_KEY 切真实，便于先跑通整条链路
- 下载器可插拔；抖音用「短链跳转 + iteminfo 接口 + 页面抠地址」三连，失败抛清晰错误
- 视频号首版不支持，引导用户走上传/直链

## 待办 / 风险
- [ ] 抖音链接真实联调（反爬可能需 X-Bogus 或 Playwright 无头浏览器）
- [ ] 视频号攻关（高难度，可能需采集端配合）
- [ ] 长视频分片 / m3u8 支持
- [ ] 部署到轻量云 + 域名/鉴权（避免被白嫖）
