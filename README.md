# YouTube视频自动化处理与发布系统

基于LangGraph Multi-Agent的YouTube视频自动化处理与发布系统。

## 🎯 功能特性

### MVP版本 (当前)
- ✅ YouTube视频搜索与筛选（YouTube Data API）
- ✅ 视频和字幕下载（yt-dlp）
- ✅ 语音识别（Whisper）
- ✅ 字幕翻译（DeepSeek LLM）
- ✅ 视频剪辑（FFmpeg + MoviePy）
- ✅ 内容总结（DeepSeek LLM）
- ✅ 解说词生成（DeepSeek LLM）
- ✅ 封面图生成（PIL）
- ✅ 社交媒体文案生成（DeepSeek LLM）
- ✅ 人工审核（命令行交互）
- ⚠️  平台发布（占位符，待完善）

### 未来版本
- [ ] FastAPI Server + React Frontend
- [ ] Web界面人工审核
- [ ] 完整的平台自动发布
- [ ] LangSmith监控
- [ ] 批量并行处理

## 🏗️ 系统架构

```
youtube-agent/
├── agents/                    # Agent模块
│   ├── orchestrator.py        # 主协调Agent
│   ├── youtube_crawler.py     # YouTube搜索Agent
│   ├── download.py            # 下载Agent
│   ├── transcription.py       # 语音识别Agent
│   ├── translation.py         # 翻译Agent
│   ├── video_edit.py          # 视频剪辑Agent
│   ├── summary.py             # 内容总结Agent
│   ├── script_generation.py   # 解说词生成Agent
│   ├── thumbnail.py           # 封面生成Agent
│   ├── social_copy.py         # 文案生成Agent
│   ├── human_review.py        # 人工审核节点
│   └── publishers.py          # 发布Agent
├── config/                    # 配置文件
│   └── config.yaml            # 主配置文件
├── state.py                   # LangGraph状态定义
├── workflow.py                # LangGraph工作流
├── main.py                    # 主入口
├── requirements.txt           # 依赖包
└── README.md                  # 本文档
```

## 🚀 快速开始

### 1. 环境准备

**系统要求:**
- Python 3.11+
- FFmpeg
- macOS/Linux/Windows

**安装FFmpeg:**

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt-get install ffmpeg

# Windows
# 从 https://ffmpeg.org/download.html 下载并添加到PATH
```

### 2. 安装依赖

```bash
cd youtube-agent
pip install -r requirements.txt
```

### 3. 配置API密钥

编辑 `config/config.yaml`:

```yaml
# YouTube Data API密钥
youtube_api_key: "YOUR_YOUTUBE_API_KEY"

# DeepSeek API密钥
deepseek_api_key: "YOUR_DEEPSEEK_API_KEY"
deepseek_base_url: "https://api.deepseek.com"

# 搜索配置
search_config:
  keywords: ["财经分析", "stock market"]
  top_n: 50
  time_range: "week"
  min_views: 10000
```

**获取API密钥:**
- YouTube Data API: https://console.cloud.google.com/
- DeepSeek API: https://platform.deepseek.com/

### 4. 运行系统

```bash
python main.py
```

## 📖 使用说明

### 配置参数说明

#### search_config

| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| keywords | List[str] | 搜索关键词 | `["财经分析", "stock market"]` |
| channel_name | str (可选) | 指定频道或关键人物 | `"Warren Buffett"` |
| top_n | int | 获取视频数量 | `50` |
| time_range | str | 时间范围 | `"today"` / `"week"` / `"month"` |
| min_views | int | 最低观看量 | `10000` |

#### processing_config

| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| target_duration | int | 剪辑后时长（秒） | `180` |
| aspect_ratio | str | 画面比例 | `"9:16"` (竖屏) / `"16:9"` (横屏) |
| platforms | List[str] | 发布平台 | `["douyin", "xiaohongshu"]` |

### 执行流程

系统将按以下流程执行:

1. **Phase 1: 视频元数据获取**
   - Orchestrator解析用户配置
   - YouTube Crawler搜索并获取视频元数据
   
2. **Phase 1.5: Human Review 1（视频选择）**
   - 展示候选视频列表
   - 用户选择要下载的视频
   
3. **Phase 2: 视频下载与处理**
   - Download Agent下载视频和字幕
   - Transcription Agent语音识别（如无字幕）
   - Translation Agent翻译字幕为中文
   - Video Edit Agent剪辑视频
   - Summary Agent生成内容总结
   
4. **Phase 3: 内容生成**
   - Script Generation Agent生成解说词
   - Thumbnail Agent生成封面图
   - Social Copy Agent生成社交媒体文案
   
5. **Phase 3.5: Human Review 2（发布审核）**
   - 展示处理后的视频和文案
   - 用户确认是否发布
   
6. **Phase 4: 发布**
   - Douyin Publisher发布到抖音
   - Xiaohongshu Publisher发布到小红书

## 💡 注意事项

### API配额限制

**YouTube Data API:**
- 默认配额：10,000单位/天
- search().list() 消耗：100单位
- videos().list() 消耗：1单位

建议：
- 每天搜索次数 < 50次
- 使用 `top_n` 参数控制每次搜索数量

**DeepSeek API:**
- 按Token计费
- 成本约：0.3元/视频（包含翻译+总结+文案）

### 下载限制

- 使用yt-dlp下载，建议：
  - 每小时 < 10个视频
  - 使用代理IP（如有频繁下载需求）
  - 考虑YouTube Premium账号

### 版权合规

**重要提醒：**
1. 优先选择CC许可证视频
2. 添加原创元素（配音、剪辑、解说）
3. 标注来源链接
4. 避免商业化敏感内容
5. 遵守平台规则

## 🔧 故障排除

### 常见问题

**1. YouTube API错误**

```
Error: quotaExceeded
```

解决：API配额用尽，等待第二天重置或申请更高配额

**2. yt-dlp下载失败**

```
Error: Unable to download video
```

解决：
- 检查网络连接
- 更新yt-dlp: `pip install --upgrade yt-dlp`
- 使用代理

**3. Whisper识别慢**

```
识别一个10分钟视频需要5-10分钟
```

解决：
- 使用更小的模型：`whisper.load_model("medium")`
- 使用GPU：设置 `device="cuda"`

**4. MoviePy编码错误**

```
Error: FFMPEG error
```

解决：
- 确保安装了FFmpeg
- 更新MoviePy: `pip install --upgrade moviepy`

## 📊 成本估算

### 单个视频处理成本

| 项目 | 成本 |
|------|------|
| YouTube API | 免费（配额内） |
| DeepSeek翻译 | ~0.001元 |
| DeepSeek总结 | ~0.0004元 |
| DeepSeek文案 | ~0.0003元 |
| Whisper识别 | 本地免费 |
| **总计** | **~0.002元/视频** |

### 50个视频/天

- LLM成本：~0.1元/天
- 服务器成本：~10元/月（阿里云2核4G）
- **总成本：~13元/月**

## 🛣️ 开发路线图

### v1.0 MVP（已完成）
- [x] 核心LangGraph Multi-Agent系统
- [x] 命令行交互式运行
- [x] 基础视频处理功能

### v2.0 完整产品（规划中）
- [ ] FastAPI Server
- [ ] React Frontend
- [ ] Web界面人工审核
- [ ] 完整的平台自动发布
- [ ] LangSmith监控和调试
- [ ] Docker部署

## 📞 支持

遇到问题？

1. 查看日志文件：`youtube_agent.log`
2. 查看会话日志：`session_log_*.txt`
3. 提交Issue

## 📄 许可证

MIT License

---

**免责声明**：本工具仅供学习交流使用，请遵守相关平台的服务条款和版权法律。

