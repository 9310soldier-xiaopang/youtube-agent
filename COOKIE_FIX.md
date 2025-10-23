# 🍪 Cookie 问题快速修复指南

## 🚨 问题现象

```
ERROR: [youtube] cZsHLYAx8Zc: Sign in to confirm you're not a bot. 
Use --cookies-from-browser or --cookies for the authentication.
```

## 🔍 问题原因

YouTube 检测到自动化下载，需要有效的登录 cookies。当前可能的问题：
1. ✅ Cookies 文件存在（`downloads/youtube_cookies.txt`）
2. ❌ **Cookies 可能已过期或未真正登录**
3. ❌ **缺少关键认证 cookies**

---

## 🛠️ 解决方案 1：重新获取 Cookies（推荐）

### 步骤 1：删除旧 cookies
```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
rm downloads/youtube_cookies.txt
rm -rf browser_data/
```

### 步骤 2：重新运行 Cookie Manager
```bash
python test_workflow_real.py
```

**重要**：当浏览器打开时：
1. ✅ **一定要真正登录 YouTube 账号**
2. ✅ 等待页面完全加载
3. ✅ 确认右上角显示了你的头像
4. ✅ 等待程序自动提取 cookies（2分钟）

---

## 🛠️ 解决方案 2：使用浏览器 Cookies（快速方法）

### 方法 A：使用 Chrome 浏览器的 cookies

```bash
cd /Users/weixiaofeng/Desktop/youtube-agent

# 直接从 Chrome 导出 cookies
yt-dlp --cookies-from-browser chrome --write-sub \
       --skip-download \
       "https://www.youtube.com/watch?v=dxeCH2duhMo" \
       -o "test.%(ext)s"
```

如果成功，说明 Chrome cookies 有效。然后修改 `download.py`：

```python
# 在 cmd 中添加（第165行附近）
cmd.extend(["--cookies-from-browser", "chrome"])
# 替代
# cmd.extend(["--cookies", self.cookies_file])
```

### 方法 B：手动导出 Chrome Cookies

1. **安装 Chrome 扩展**：
   - 打开 Chrome，访问 YouTube 并登录
   - 安装扩展：[Get cookies.txt LOCALLY](https://chrome.google.com/webstore/detail/get-cookiestxt-locally)

2. **导出 cookies**：
   - 在 YouTube 页面点击扩展图标
   - 点击 "Export" 导出 cookies
   - 保存为 `downloads/youtube_cookies.txt`

3. **验证 cookies**：
```bash
yt-dlp --cookies downloads/youtube_cookies.txt \
       --skip-download \
       "https://www.youtube.com/watch?v=dxeCH2duhMo"
```

---

## 🛠️ 解决方案 3：临时禁用登录检测（可能失效）

修改 `agents/download.py` 的 yt-dlp 参数：

```python
cmd = [
    "yt-dlp",
    "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
    "--write-sub",
    "--write-auto-sub",
    "--sub-lang", "en",
    "--sub-format", "vtt",
    "-o", f"{self.output_dir}/{video_id}.%(ext)s",
    f"https://www.youtube.com/watch?v={video_id}",
    "--no-playlist",
    
    # 🔥 增强反检测参数
    "--user-agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "--referer", "https://www.youtube.com/",
    "--extractor-args", "youtube:player_client=android,web",  # 多客户端尝试
    
    # 🔥 添加额外 headers
    "--add-header", "Accept-Language:en-US,en;q=0.9",
    "--add-header", "Accept:text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
]
```

---

## 🔍 调试：检查 Cookies 有效性

### 检查 cookies 文件内容
```bash
cat downloads/youtube_cookies.txt | grep -E "(SAPISID|HSID|SSID|LOGIN_INFO)"
```

**关键 cookies 说明**：
- `VISITOR_INFO1_LIVE`: ✅ 访客信息（已有）
- `SAPISID`: ❌ **关键认证 cookie**（如果缺失说明未登录）
- `HSID`: ❌ **会话 ID**（如果缺失说明未登录）
- `LOGIN_INFO`: ❌ **登录信息**（如果缺失说明未登录）

### 测试单个视频下载
```bash
cd /Users/weixiaofeng/Desktop/youtube-agent

# 测试带 cookies
yt-dlp --cookies downloads/youtube_cookies.txt \
       --write-sub --sub-lang en \
       --skip-download \
       "https://www.youtube.com/watch?v=dxeCH2duhMo"

# 如果失败，尝试从浏览器获取
yt-dlp --cookies-from-browser chrome \
       --write-sub --sub-lang en \
       --skip-download \
       "https://www.youtube.com/watch?v=dxeCH2duhMo"
```

---

## ✅ 推荐方案（最可靠）

**使用 `--cookies-from-browser chrome`**

### 修改代码
在 `agents/download.py` 第 167-170 行附近：

```python
# 🆕 优先使用浏览器 cookies
cmd.extend(["--cookies-from-browser", "chrome"])

# 如果上面失败，再尝试文件
# if hasattr(self, 'cookies_file') and self.cookies_file:
#     cmd.extend(["--cookies", self.cookies_file])
```

### 优点
- ✅ 使用真实浏览器的有效 cookies
- ✅ 不需要手动导出
- ✅ 自动同步浏览器登录状态
- ✅ 更新及时

### 前提条件
1. Chrome 浏览器已登录 YouTube
2. Chrome 需要关闭（或 yt-dlp 有权限访问）

---

## 🎯 立即执行（推荐）

1. **确保 Chrome 已登录 YouTube**
2. **修改 download.py**：
   ```bash
   cd /Users/weixiaofeng/Desktop/youtube-agent
   # 我来帮你修改代码
   ```

3. **重新运行测试**：
   ```bash
   python test_workflow_real.py
   ```

---

**下一步我来修改代码，使用 `--cookies-from-browser chrome` 方案？**

