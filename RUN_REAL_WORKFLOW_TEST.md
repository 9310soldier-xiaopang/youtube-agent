# 🎯 LangGraph Workflow真实测试指南

## 📝 说明

这是**真正使用LangGraph workflow编排**的测试，不是在测试脚本中手动串联Agent。

### ✅ 正确的方式（本测试）
```python
# 1. 使用workflow_phase1_2.py中定义好的LangGraph编排
app = build_workflow()

# 2. 准备初始state
initial_state = {...}

# 3. 执行workflow（LangGraph自动编排所有Agent）
for event in app.stream(initial_state, config):
    # 处理事件
    pass
```

### ❌ 错误的方式（之前的test_phase1_2_complete.py）
```python
# ❌ 在测试脚本中手动初始化每个Agent
orchestrator = Orchestrator(...)
crawler = YouTubeCrawlerAgent(...)
state = orchestrator.execute(state)
state = crawler.execute(state)
# ... 手动串联
```

## 🚀 运行测试

### 1. 确保环境就绪

```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
```

### 2. 确认配置正确

检查 `config/config.yaml`:
- ✅ `youtube_api_key` 已设置
- ✅ `deepseek_api_key` 已设置
- ✅ `keywords` 已设置（如 ["LLM", "agent", "RAG", "memory"]）
- ✅ `top_n`, `max_search_results`, `page_size` 已设置

### 3. 运行测试

```bash
python test_workflow_real.py
```

## 📊 测试流程

### Phase 1: 视频搜索与筛选

1. **Orchestrator** - 解析用户输入，设置搜索策略
2. **YouTube Crawler** - 搜索视频，获取元数据
3. **Human Review 1** - 暂停，等待用户选择视频

   ```
   找到 X 个候选视频:
   
   1. 视频标题...
      频道: ...
      观看: ... | 点赞: ...
   
   请选择要处理的视频 (输入编号，如: 1,3,5):
   你的选择: _
   ```

### Phase 2: 视频下载与处理

4. **Cookie Manager** - 使用Playwright Persistent Context获取cookies
   - 首次运行：打开浏览器，等待用户登录YouTube
   - 后续运行：直接使用缓存的cookies

5. **Download Agent** - 下载视频和字幕（使用cookies）

6. **[条件路由]** - LangGraph智能判断：
   - ✅ 有字幕 → 直接翻译
   - ⚠️  无字幕 → Whisper转录（暂未实现）

7. **Translation Agent** - DeepSeek翻译字幕

## ✅ 预期结果

测试成功后，你会看到：

```
================================================================================
✅ Workflow执行完成
================================================================================

📊 最终结果:
   选择视频: 1 个
   下载视频: 1 个
   翻译字幕: 1 个

📁 测试结果已保存: test_workflow_real_results.json
```

并且会生成以下文件：
- `./downloads/[video_id].mp4` - 下载的视频
- `./downloads/[video_id].en.vtt` - 英文字幕
- `./downloads/[video_id].zh.vtt` - 中文字幕
- `./downloads/youtube_cookies.txt` - YouTube cookies
- `./browser_data/` - Playwright持久化的浏览器数据

## 🎯 验证LangGraph能力

本测试验证了以下LangGraph核心能力：

1. ✅ **Multi-Agent编排** - 7个节点自动协作
2. ✅ **条件路由** - 有字幕vs无字幕的智能分支
3. ✅ **Human-in-the-Loop** - 在Human Review前暂停，等待用户输入
4. ✅ **State管理** - 所有Agent共享同一个state
5. ✅ **Checkpointing** - 使用MemorySaver保存执行状态

## 🐛 常见问题

### Q1: Cookie Manager第一次运行需要多久？

A: 首次运行会打开浏览器，等待你登录YouTube（约2-3分钟）。后续运行会直接使用缓存的cookies，几秒钟完成。

### Q2: 如果YouTube检测到自动化怎么办？

A: 本方案使用Playwright Persistent Context + `--disable-blink-features=AutomationControlled`，可以绕过YouTube的automation检测。

### Q3: 测试失败怎么办？

A: 查看错误信息，检查：
1. API keys是否正确
2. cookies是否成功获取
3. 网络连接是否正常
4. yt-dlp是否安装

## 📂 相关文件

- `workflow_phase1_2.py` - LangGraph workflow定义（编排逻辑）
- `test_workflow_real.py` - 本测试脚本（调用workflow）
- `agents/cookie_manager_persistent.py` - Cookie Manager实现
- `docs/PLAYWRIGHT_COOKIE_SOLUTION.md` - Cookie方案文档

## 🎉 成功标志

如果看到以下输出，说明测试成功：

```
✅ Workflow执行完成
📊 最终结果:
   选择视频: 1 个
   下载视频: 1 个
   翻译字幕: 1 个
```

这说明：
- ✅ LangGraph workflow正常工作
- ✅ 所有Agent正确集成
- ✅ 条件路由正确执行
- ✅ Human-in-the-Loop正常
- ✅ Cookie方案有效
- ✅ Phase 1+2 MVP完成

