# 🚀 Phase 1-2 完整流程测试 - 交互式版本

## ✅ 字段名问题已修复

**修复内容**:
- ✅ `channel_title` 字段统一
- ✅ `view_count` 字段统一  
- ✅ `like_count` 字段统一
- ✅ 观看量、点赞数正常显示

## 📋 测试准备

### 1. 确认环境
```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
```

### 2. 确认配置
确保 `config/config.yaml` 中：
- ✅ `youtube_api_key` 已设置
- ✅ `deepseek_api_key` 已设置
- ✅ `keywords` 已设置（当前：['LLM', 'agent', 'RAG', 'memory']）

---

## 🎯 执行完整测试

### 运行命令
```bash
python test_workflow_real.py
```

---

## 📖 测试流程说明

### Phase 1: 视频搜索与筛选

#### Step 1: Orchestrator
- 自动解析配置
- 规划搜索策略

#### Step 2: YouTube Crawler
- 调用 YouTube Data API
- 分页获取视频
- 按观看量筛选

**预期输出**:
```
[YouTube API] ✅ 分页完成: 共获取 15 个视频ID
[YouTube API] ✅ 详情获取完成: 15 个视频

示例视频（前3个）:
  1. The Most Profitable AI Skill in 2026 (RAG Masterclass) | 观看: 19,012
  2. AI Agent Memory: Building Self-Improving Agents | 观看: 3,399
  3. Long Term Memory + RAG + MCP + LangGraph = ... | 观看: 1,093

[筛选] 结果: 15 个 → 4 个（过滤了 11 个）
```

#### Step 3: Human Review 1 🔴 **需要用户交互**

**Workflow 暂停**，等待你选择视频：

```
找到 4 个候选视频:

1. The Most Profitable AI Skill in 2026 (RAG Masterclass)
   频道: Jack Roberts
   观看: 19,012 | 点赞: 679
   时长: 5818秒 | 发布: 2025-10-09

2. AI Agent Memory: Building Self-Improving Agents
   频道: Microsoft Developer
   观看: 3,399 | 点赞: 76
   时长: 801秒 | 发布: 2025-09-22

... (更多视频)

--------------------------------------------------------------------------------
请选择要处理的视频 (输入视频编号，多个用逗号分隔，如: 1,3,5)
--------------------------------------------------------------------------------
>>> 你的选择: 
```

**操作指引**:
1. 输入视频编号，例如：`1` 或 `1,2` 或 `1,3,4`
2. 按回车确认

**示例**:
- 选择第1个视频：输入 `1`
- 选择第1和第3个：输入 `1,3`
- 选择全部：输入 `1,2,3,4`

---

### Phase 2: 下载与处理

#### Step 4: Cookie Manager 🍪
**自动执行**（可能需要登录）

**如果需要登录**:
1. Playwright 会打开 Chrome 浏览器
2. 导航到 YouTube
3. **请在浏览器中登录你的 YouTube 账号**
4. 登录完成后，程序会自动提取 Cookies
5. Cookies 会保存到 `./downloads/youtube_cookies.txt`
6. 下次运行时会自动使用缓存的 Cookies（24小时有效）

**预期输出**:
```
[Cookie Manager] ========== 开始获取YouTube Cookies ==========
[Cookie Manager] 🔄 检查Cookie缓存...
[Cookie Manager] ⚠️  缓存不存在或已过期
[Cookie Manager] 🌐 打开浏览器（Playwright Persistent Context）...
[Cookie Manager] 📋 导航到 YouTube...
[Cookie Manager] ⏰ 等待2分钟，请在浏览器中登录...
[Cookie Manager] ✅ 提取到 45 个 Cookies
[Cookie Manager] 💾 保存到: ./downloads/youtube_cookies.txt
```

#### Step 5: Download Agent 📥
**自动下载**（使用 Cookies）

**预期输出**:
```
[1/2] 下载视频: The Most Profitable AI Skill in 2026 (RAG Masterclass)
================================================================================
✅ 下载成功
   视频文件: ./downloads/video_xxxxx.mp4
   字幕文件: ./downloads/video_xxxxx.en.vtt

[2/2] 下载视频: AI Agent Memory: Building Self-Improving Agents
================================================================================
✅ 下载成功
   视频文件: ./downloads/video_yyyyy.mp4
   字幕文件: ./downloads/video_yyyyy.en.vtt
```

#### Step 6: Translation Agent 🌏
**自动翻译**（DeepSeek API）

**预期输出**:
```
[1/2] 翻译字幕: The Most Profitable AI Skill in 2026 (RAG Masterclass)
================================================================================
✅ 翻译成功
   中文字幕: ./downloads/video_xxxxx.zh.vtt

[2/2] 翻译字幕: AI Agent Memory: Building Self-Improving Agents
================================================================================
✅ 翻译成功
   中文字幕: ./downloads/video_yyyyy.zh.vtt
```

---

## ✅ 完整测试通过标志

如果看到以下输出，说明 **Phase 1-2 完全成功**：

```
================================================================================
🎉 Workflow 执行完成！
================================================================================

📊 执行结果:
  ✅ 搜索到视频: 4 个
  ✅ 用户选择: 2 个
  ✅ 下载成功: 2 个
  ✅ 翻译成功: 2 个

📂 输出文件:
  视频目录: ./downloads/
  字幕目录: ./downloads/

下一步: Phase 3 - 视频剪辑与内容生成
```

---

## ⚠️ 可能遇到的问题

### 问题1: YouTube API Quota 超限
**错误信息**: `quotaExceeded`

**解决方案**:
- YouTube Data API 每日有 Quota 限制
- 等待第二天重置
- 或申请更高 Quota

### 问题2: yt-dlp 403 Forbidden
**错误信息**: `HTTP Error 403: Forbidden`

**解决方案**:
1. 确保 Cookie Manager 成功获取了 Cookies
2. 检查 `./downloads/youtube_cookies.txt` 文件是否存在
3. 重新运行 Cookie Manager（删除旧的 cookies 文件）

### 问题3: DeepSeek API 错误
**错误信息**: `API key invalid`

**解决方案**:
- 检查 `config/config.yaml` 中的 `deepseek_api_key`
- 确认 API Key 有效且有余额

### 问题4: 浏览器无法打开
**错误信息**: `Playwright not installed`

**解决方案**:
```bash
playwright install chromium
```

---

## 🎓 测试要点

### 验证内容
1. ✅ **字段正确性**: 观看量、点赞数显示正常
2. ✅ **分页逻辑**: 获取到足够数量的视频
3. ✅ **筛选逻辑**: 按 `min_views` 过滤
4. ✅ **用户交互**: Human Review 能正常选择视频
5. ✅ **Cookie 管理**: 自动登录和缓存
6. ✅ **下载功能**: 视频和字幕都下载成功
7. ✅ **翻译功能**: 字幕翻译准确

### 性能观察
- YouTube API 调用次数
- 下载速度
- 翻译耗时
- 总流程时长

---

## 📝 测试记录模板

```
测试时间: 2025-01-22 14:00
测试人员: 魏小锋

Phase 1:
  ✅ Orchestrator: 成功
  ✅ YouTube Crawler: 搜索到 4 个视频
  ✅ Human Review: 选择了 2 个视频

Phase 2:
  ✅ Cookie Manager: 使用缓存 Cookies
  ✅ Download: 下载 2 个视频，成功 2，失败 0
  ✅ Translation: 翻译 2 个字幕，成功 2，失败 0

总耗时: XX 分钟
问题记录: 无

结论: Phase 1-2 测试通过 ✅
```

---

**准备好了吗？在你的终端运行测试吧！** 🚀

