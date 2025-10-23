# Phase 1 完整测试指南

## 🎯 测试目标

验证Phase 1的三个节点：
1. **Orchestrator Agent** - 解析配置
2. **YouTube Crawler Agent** - 获取视频元数据（支持分页）
3. **Human Review 1 Node** - 人工选择视频

---

## 🚀 运行测试

### 方式1：完整交互式测试（推荐）

在你的终端中运行以下命令：

```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
python test_phase1_complete.py
```

**测试流程：**

1. **Step 1**: Orchestrator解析配置（自动）
2. **Step 2**: YouTube Crawler获取视频元数据（自动，约10-20秒）
3. **Step 3**: Human Review 1 - **需要你手动选择视频**

**选择视频的方式：**
- 输入 `1,2,3` - 选择第1、2、3个视频
- 输入 `1-4` - 选择第1到第4个视频
- 输入 `all` - 选择所有视频
- 输入 `none` 或直接按Enter - 不选择任何视频

**示例输出：**
```
找到 4 个候选视频:
================================================================================

1. 【The Most Profitable AI Skill in 2026 (RAG Masterclass)】
   频道: Matt Wolfe
   观看: 18.9K | 点赞: 1034 | 时长: 96:58
   链接: https://www.youtube.com/watch?v=xxx

2. 【AI Agent Memory: Building Self-Improving Agents】
   频道: AI Jason
   观看: 3.4K | 点赞: 123 | 时长: 13:21
   链接: https://www.youtube.com/watch?v=yyy

...

请输入: 1,2  ← 你在这里输入选择
```

---

### 方式2：自动化测试（无需交互）

如果你只想验证逻辑，不想手动选择，可以运行：

```bash
python test_pagination_fixed.py
```

这个测试会自动验证：
- ✅ 分页功能（nextPageToken）
- ✅ 批量videos().list()调用
- ✅ 筛选逻辑（max_search_results → top_n）

---

## 📊 测试结果

### 成功标准

完整测试成功后，你会看到：

```
================================================================================
  ✅ Phase 1 完整流程测试完成
================================================================================

验证成功:
  ✅ Orchestrator Agent 正常工作
  ✅ YouTube Crawler Agent 正常工作（获取X个视频）
  ✅ Human Review 1 Node 正常工作（用户选择Y个视频）

📁 详细结果已保存到: phase1_complete_test_results.json

🎯 下一步:
  这 Y 个视频已准备好进入 Phase 2（下载与处理）
  selected_videos 数据结构完整，可以直接传递给 Download Agent
```

### 输出文件

测试完成后会生成：
- `phase1_complete_test_results.json` - 完整的测试结果和用户选择
- 包含：
  - `candidate_videos` - 所有候选视频
  - `selected_videos` - 用户选择的视频
  - `logs` - 完整的执行日志

---

## 🔍 验证要点

### 1. Orchestrator Agent
- ✅ 正确解析 `config.yaml` 中的配置
- ✅ 设置正确的搜索策略（by_keywords）
- ✅ 传递正确的参数给YouTube Crawler

### 2. YouTube Crawler Agent
- ✅ 使用YouTube Data API成功搜索
- ✅ 支持分页（如果视频数 > 50）
- ✅ 批量获取视频详情（分批调用videos().list()）
- ✅ 按min_views正确筛选
- ✅ 返回符合要求的视频列表

### 3. Human Review 1 Node
- ✅ 正确显示所有候选视频
- ✅ 支持多种选择格式（单个、范围、all、none）
- ✅ 正确解析用户输入
- ✅ 返回选中的视频列表

---

## 🐛 常见问题

### Q1: 显示 "EOFError: EOF when reading a line"
**原因**: 在非交互式终端中运行
**解决**: 直接在你的终端中运行 `python test_phase1_complete.py`

### Q2: 获取的视频数量少于预期
**原因**: 
- YouTube搜索结果本身就少
- `min_views`筛选过滤了很多视频

**解决**: 
- 降低 `min_views` 值（在 `config.yaml` 中）
- 增加 `max_search_results` 值

### Q3: API报错 "quota exceeded"
**原因**: YouTube API配额用完了
**解决**: 等待第二天配额重置，或使用另一个API密钥

---

## 📝 配置说明

当前测试配置（`config/config.yaml`）：

```yaml
search_config:
  keywords: ["LLM", "agent", "RAG", "memory"]
  top_n: 5                    # 最终筛选后的目标数量
  max_search_results: 200     # 第一阶段搜索上限（筛选前）
  page_size: 50               # 每页获取数量
  time_range: "month"         # 时间范围
  min_views: 500              # 最低观看量
```

**调整建议：**
- 测试时建议设置 `top_n: 3-5` 和 `max_search_results: 50-100`
- 真实使用时可以设置 `top_n: 50` 和 `max_search_results: 200`

---

## 🎯 下一步

Phase 1测试通过后，你选择的视频会保存在 `selected_videos` 中，包含完整的元数据：

```json
{
  "video_id": "xxx",
  "title": "...",
  "url": "https://www.youtube.com/watch?v=xxx",
  "duration": 976,
  "views": 18859,
  "likes": 1034,
  "comments": 89,
  "channel": "...",
  "thumbnail": "...",
  "published_at": "..."
}
```

这些数据可以直接传递给 **Phase 2: Download Agent**，开始视频下载和处理。

---

**准备好了吗？在你的终端中运行：**
```bash
python test_phase1_complete.py
```

