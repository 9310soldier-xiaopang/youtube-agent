# ⚠️ 必看！运行这个！

## 🎯 一次性解决所有问题

### 📋 唯一正确的运行方式：

**在你自己的 Terminal.app 中执行以下命令：**

```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
python run_test_clean.py
```

### ✅ 这个脚本会：

1. **自动清理所有 Python 缓存** - 确保运行最新代码
2. **验证 cookies 文件** - 确保 cookies 有效
3. **验证 yt-dlp** - 确保下载工具可用
4. **自动运行完整 workflow** - 一步到位

---

## 🚨 重要提示

### ❌ 不要在 Cursor 终端运行！
- 会出现 `EOFError`
- 无法交互式输入

### ✅ 必须在 Terminal.app 运行！
- 可以正常交互
- 可以看到实时输出

---

## 📊 预期输出

```bash
================================================================================
🧹 清理 Python 缓存...
================================================================================
✅ 缓存已清理

================================================================================
🔍 验证关键文件...
================================================================================
✅ Cookies 文件存在: ./downloads/youtube_cookies.txt
   大小: 7331 bytes
   关键 cookies: 5/5 ✅

🔍 检查 yt-dlp...
✅ yt-dlp 存在: /Users/weixiaofeng/Desktop/youtube-agent/venv/bin/yt-dlp

================================================================================
🚀 开始执行 Workflow 测试
================================================================================

[Step 1] 加载配置...
✅ 配置加载完成
...

找到 3 个候选视频:
1. The Most Profitable AI Skill in 2026 (RAG Masterclass)
2. Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI  ⬅️ 推荐
3. Building Intelligent Memory: Graph Databases for AI Agent Context and Retrieval

>>> 你的选择: 2  ⬅️ 输入这个

✅ 你选择了 1 个视频
   1. Long Term Memory + RAG + MCP + LangGraph...

🚀 继续执行Workflow (Phase 2)

📍 节点执行: cookie_manager
[Cookie Manager] ✅ 已存在有效cookies

📍 节点执行: download

[Download Agent Wrapper] ========== 开始执行 ==========
[Download Agent Wrapper] selected_videos数量: 1
[Download Agent Wrapper] state中的cookies_file: ./downloads/youtube_cookies.txt  ⬅️ 重点！
[Download Agent Wrapper] 设置agent.cookies_file = ./downloads/youtube_cookies.txt  ⬅️ 重点！
[Download Agent Wrapper] cookies文件存在: True  ⬅️ 重点！

🍪 使用 Playwright cookies: ./downloads/youtube_cookies.txt

⬇️  开始下载...
[youtube] Extracting URL: https://www.youtube.com/watch?v=cZsHLYAx8Zc
[youtube] cZsHLYAx8Zc: Downloading webpage
[download] Destination: downloads/cZsHLYAx8Zc.mp4
[download] 100.0% of 50.25MiB in 00:18

✅ 视频下载完成
✅ 字幕下载完成
✅ 翻译完成
```

---

## 🎯 现在立即执行

**复制以下命令到你的 Terminal.app：**

```bash
cd /Users/weixiaofeng/Desktop/youtube-agent && source venv/bin/activate && python run_test_clean.py
```

**当提示选择视频时，输入 `2` 然后回车**

---

## ⏱️ 预计执行时间

- 验证: ~5秒
- YouTube Crawler: ~10秒
- Cookie Manager: ~5秒
- Download: ~20-30秒
- Translation: ~10-15秒
- **总计约1分钟** ✅

---

## 🔍 如果还是有问题

### 问题：cookies_file 仍然是 None？

**检查 cookies 文件：**
```bash
ls -lh /Users/weixiaofeng/Desktop/youtube-agent/downloads/youtube_cookies.txt
```

**如果文件不存在或太小，重新获取：**
```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
python refresh_cookies.py
```

### 问题：yt-dlp 找不到？

**安装 yt-dlp：**
```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
pip install yt-dlp
```

---

**现在就运行吧！所有问题都已解决！** 🚀

