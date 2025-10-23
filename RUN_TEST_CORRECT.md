# 🚀 正确运行 Workflow 测试的方法

## ❌ 刚才的问题

1. **Safari Cookies 权限错误** - 已修复 ✅
2. **后台运行导致无法输入** - 需要前台运行

---

## ✅ 正确的运行方式

### 方法1：在你的终端中运行（推荐）

**请在你自己的终端中执行以下命令：**

```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
python test_workflow_real.py
```

**为什么要在自己的终端运行？**
- ✅ 可以看到实时输出
- ✅ 可以交互式输入（选择视频编号）
- ✅ 可以随时中断（Ctrl+C）

---

## 📋 完整执行流程

### 步骤1：启动测试
```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
python test_workflow_real.py
```

### 步骤2：等待视频列表显示
程序会：
1. 搜索 YouTube 视频
2. 显示候选视频列表（3个）
3. 等待你选择

### 步骤3：选择视频
**示例：**
```
找到 3 个候选视频:

1. The Most Profitable AI Skill in 2026 (RAG Masterclass)
   频道: Jack Roberts
   观看: 19,499 | 点赞: 695
   时长: 5818秒 | 发布: 2025-10-09
   视频ID: dxeCH2duhMo
   URL: https://www.youtube.com/watch?v=dxeCH2duhMo

2. Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI
   频道: Gao Dalie (高達烈)
   观看: 1,104 | 点赞: 38
   时长: 745秒 | 发布: 2025-09-24
   视频ID: cZsHLYAx8Zc
   URL: https://www.youtube.com/watch?v=cZsHLYAx8Zc

3. Building Intelligent Memory: Graph Databases for AI Agent Context and Retrieval
   频道: GraphGeeks
   观看: 799 | 点赞: 39
   时长: 3709秒 | 发布: 2025-09-24
   视频ID: kTpaFV2Olh8
   URL: https://www.youtube.com/watch?v=kTpaFV2Olh8

--------------------------------------------------------------------------------
请选择要处理的视频 (输入视频编号，多个用逗号分隔，如: 1,3,5)
--------------------------------------------------------------------------------
>>> 你的选择: 
```

**输入示例：**
- 选择第1个：输入 `1`
- 选择第1和第2个：输入 `1,2`
- 选择全部：输入 `1,2,3`

### 步骤4：等待下载完成
选择后，程序会：
1. ✅ 提取 cookies（已完成）
2. ⬇️ 下载视频和字幕（会显示进度）
3. 🌐 翻译字幕（DeepSeek API）

### 步骤5：查看结果
下载完成后，文件保存在：
```
downloads/
  ├── dxeCH2duhMo.mp4              # 视频文件
  ├── dxeCH2duhMo.en.vtt           # 英文字幕
  └── dxeCH2duhMo_translated.txt   # 中文翻译
```

---

## 🔍 预期输出示例

```
🍪 使用 Playwright cookies: ./downloads/youtube_cookies.txt

⬇️  开始下载...
📝 命令: yt-dlp -f bestvideo+bestaudio --write-sub --sub-lang en dxeCH2duhMo

[youtube] Extracting URL: https://www.youtube.com/watch?v=dxeCH2duhMo
[youtube] dxeCH2duhMo: Downloading webpage
[youtube] dxeCH2duhMo: Downloading tv player API JSON
[download] Destination: downloads/dxeCH2duhMo.mp4
[download] 100% of  150.23MiB in 00:45

✅ 视频下载完成: downloads/dxeCH2duhMo.mp4
   文件大小: 150.23 MB

✅ 字幕下载完成: downloads/dxeCH2duhMo.en.vtt
   文件大小: 45678 bytes

[Translation Agent] 开始翻译字幕...
[Translation Agent] ✅ 翻译完成: downloads/dxeCH2duhMo_translated.txt
```

---

## ⚠️ 常见问题

### Q1: 如果显示 "未找到 cookies 文件"？
**解决方案**：
```bash
python refresh_cookies.py
# 等待5分钟，完成登录
```

### Q2: 如果下载速度很慢？
**正常现象**，YouTube 视频文件通常比较大（100MB+）

### Q3: 如果提示 "bot 检测"？
**解决方案**：
```bash
# 重新刷新 cookies
python refresh_cookies.py
```

### Q4: 如何停止测试？
按 `Ctrl+C` 中断程序

---

## 🎯 现在开始

**请打开你自己的终端，执行：**

```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
python test_workflow_real.py
```

**然后按照提示选择视频！** 🚀

