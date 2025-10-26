# 🔥 YouTube Agent Workflow 详细流程图

## 完整编排流程（含所有判断条件与分支逻辑）

```
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                           START (入口)                                  ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
                          ↓
    ┌─────────────────────────────────────────────────────────────┐
    │  Orchestrator (编排决策)                                      │
    │  - 读取config中的search_config和processing_config           │
    │  - 决定搜索策略：by_keywords 或 by_channel                   │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓ (无条件跳转)
    ┌─────────────────────────────────────────────────────────────┐
    │  YouTube Crawler (搜索视频)                                   │
    │  - 调用YouTube Data API搜索视频                              │
    │  - 返回video_list (可能包含0-N个视频)                        │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓ (无条件跳转)
    ┌─────────────────────────────────────────────────────────────┐
    │  Human Review 1 (第一次人工审核 - 视频选择)                   │
    │  - 展示video_list给用户                                       │
    │  - 用户选择要处理的视频 → selected_videos                    │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓
    ╔═════════════════════════════════════════════════════════════╗
    ║  [条件判断1] route_after_review_1                            ║
    ║  判断逻辑：selected_videos 是否为空？                        ║
    ╚═════════════════════╦═══════════════════════════════════════╝
                          ↓
           ┌──────────────┴──────────────┐
           │                              │
    【是】 len(selected_videos) > 0     len(selected_videos) == 0 【否】
           ↓                              ↓
      继续到Download                     ╔═══════════════╗
           │                             ║   END (终止)   ║
           │                             ║  原因：用户未   ║
           │                             ║  选择任何视频   ║
           │                             ╚═══════════════╝
           ↓
    ┌─────────────────────────────────────────────────────────────┐
    │  Download Agent (下载视频)                                    │
    │  - 遍历selected_videos，逐个下载视频和字幕                   │
    │  - 使用cookies_file (yt-dlp --cookies)                       │
    │  - 更新每个video的字段：                                      │
    │    • video_file: 下载成功时的文件路径                        │
    │    • subtitle_file: 字幕文件路径                             │
    │    • download_error: 下载失败时的错误信息                    │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓
    ╔═════════════════════════════════════════════════════════════╗
    ║  [条件判断2] route_after_download (复杂逻辑)                 ║
    ║                                                              ║
    ║  统计结果：                                                  ║
    ║  1. has_success = any(v.get("video_file") for v...)         ║
    ║     → 是否有至少1个视频下载成功？                           ║
    ║                                                              ║
    ║  2. has_cookie_error = any("cookie" in error_msg...)        ║
    ║     → 是否有Cookie相关的错误？                               ║
    ║                                                              ║
    ║  3. all_failed = all(not v.get("video_file") for v...)      ║
    ║     → 是否所有视频都下载失败？                               ║
    ║                                                              ║
    ║  4. retry_count = state["download_retry_count"]             ║
    ║     → 当前已重试次数（初始为0，最多3次）                     ║
    ╚═════════════════════╦═══════════════════════════════════════╝
                          ↓
         ┌────────────────┴────────────────┬────────────────┐
         │                                 │                │
    【情况1】                          【情况2】           【情况3】
    has_success == True              has_cookie_error     all_failed == True
    (至少1个成功)                    && retry_count < 3   && retry_count >= 3
         ↓                                 ↓                ↓
    继续到Transcription              刷新Cookie并重试    ╔═══════════════╗
         │                                 │              ║   END (终止)   ║
         │                                 ↓              ║  原因：下载全   ║
         │                    ┌────────────────────┐     ║  部失败，已重   ║
         │                    │ Cookie Manager      │     ║  试3次仍失败    ║
         │                    │ - 打开浏览器        │     ╚═══════════════╝
         │                    │ - 引导用户登录      │
         │                    │ - 提取并保存cookies │
         │                    └──────┬─────────────┘
         │                           ↓
         │              state["download_retry_count"] += 1
         │                           ↓
         │              返回到 Download Agent (重试)
         │                           │
         │                           │ (形成循环，最多3次)
         │                           │
         ↓                           ↓
    ┌─────────────────────────────────────────────────────────────┐
    │  Transcription Agent (语音识别)                               │
    │  - 遍历selected_videos (只处理有video_file的)                │
    │  - 如果有subtitle_file，跳过                                 │
    │  - 否则用Whisper识别语音 → transcript                        │
    │  - 更新每个video的字段：                                      │
    │    • subtitle_file: 已有字幕或Whisper生成                    │
    │    • transcript: Whisper转录文本                             │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓
    ╔═════════════════════════════════════════════════════════════╗
    ║  [条件判断3] route_after_transcription                       ║
    ║  判断逻辑：                                                  ║
    ║  has_valid_content = any(                                   ║
    ║      video.get("subtitle_file") or video.get("transcript")  ║
    ║      for video in selected_videos                           ║
    ║  )                                                           ║
    ║  → 是否有至少1个视频有字幕或transcript？                     ║
    ╚═════════════════════╦═══════════════════════════════════════╝
                          ↓
           ┌──────────────┴──────────────┐
           │                              │
    【是】 has_valid_content == True    has_valid_content == False 【否】
           ↓                              ↓
      继续到Translation                 ╔═══════════════╗
           │                            ║   END (终止)   ║
           │                            ║  原因：所有视   ║
           │                            ║  频的Transcrip ║
           │                            ║  tion都失败     ║
           │                            ╚═══════════════╝
           ↓
    ┌─────────────────────────────────────────────────────────────┐
    │  Translation Agent (翻译)                                     │
    │  - 遍历selected_videos (只处理有subtitle/transcript的)       │
    │  - 调用DeepSeek-V3翻译英文→中文                              │
    │  - 保持原字幕时间轴对齐                                      │
    │  - 更新每个video的字段：                                      │
    │    • translated_subtitles: 翻译后的字幕列表                  │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓
    ╔═════════════════════════════════════════════════════════════╗
    ║  [条件判断4] route_after_translation                         ║
    ║  判断逻辑：                                                  ║
    ║  has_translation = any(                                     ║
    ║      video.get("translated_subtitles")                      ║
    ║      for video in selected_videos                           ║
    ║  )                                                           ║
    ║  → 是否有至少1个视频有翻译后的字幕？                         ║
    ╚═════════════════════╦═══════════════════════════════════════╝
                          ↓
           ┌──────────────┴──────────────┐
           │                              │
    【是】 has_translation == True       has_translation == False 【否】
           ↓                              ↓
      继续到Summary                     ╔═══════════════╗
           │                            ║   END (终止)   ║
           │                            ║  原因：所有视   ║
           │                            ║  频的Translati ║
           │                            ║  on都失败       ║
           │                            ╚═══════════════╝
           ↓
    ┌─────────────────────────────────────────────────────────────┐
    │  Summary Agent (提取关键片段)                                 │
    │  - 遍历selected_videos (只处理有translated_subtitles的)      │
    │  - 调用DeepSeek-V3分析内容，选择3-5个关键片段                │
    │  - 每个片段包含：start_time, end_time, reason                │
    │  - 更新每个video的字段：                                      │
    │    • key_segments: 关键片段列表                              │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓
    ╔═════════════════════════════════════════════════════════════╗
    ║  [条件判断5] route_after_summary                             ║
    ║  判断逻辑：                                                  ║
    ║  has_summary = any(                                         ║
    ║      video.get("key_segments")                              ║
    ║      for video in selected_videos                           ║
    ║  )                                                           ║
    ║  → 是否有至少1个视频有关键片段？                             ║
    ╚═════════════════════╦═══════════════════════════════════════╝
                          ↓
           ┌──────────────┴──────────────┐
           │                              │
    【是】 has_summary == True            has_summary == False 【否】
           ↓                              ↓
      继续到Video Edit                  ╔═══════════════╗
           │                            ║   END (终止)   ║
           │                            ║  原因：所有视   ║
           │                            ║  频的Summary都 ║
           │                            ║  失败(无关键片  ║
           │                            ║  段可提取)      ║
           │                            ╚═══════════════╝
           ↓
    ┌─────────────────────────────────────────────────────────────┐
    │  Video Edit Agent (视频剪辑)                                  │
    │  - 遍历selected_videos (只处理有key_segments的)              │
    │  - 根据key_segments剪辑视频片段                              │
    │  - 使用MoviePy裁剪为竖屏(9:16)                               │
    │  - 重新映射字幕时间轴 → remapped_subtitles                   │
    │  - 更新每个video的字段：                                      │
    │    • edited_video_file: 剪辑后的视频文件                     │
    │    • remapped_subtitles: 重映射后的字幕                      │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓
    ╔═════════════════════════════════════════════════════════════╗
    ║  [条件判断6] route_after_video_edit                          ║
    ║  判断逻辑：                                                  ║
    ║  has_edited_video = any(                                    ║
    ║      video.get("edited_video_file")                         ║
    ║      for video in selected_videos                           ║
    ║  )                                                           ║
    ║  → 是否有至少1个视频剪辑成功？                               ║
    ╚═════════════════════╦═══════════════════════════════════════╝
                          ↓
           ┌──────────────┴──────────────┐
           │                              │
    【是】 has_edited_video == True      has_edited_video == False 【否】
           ↓                              ↓
      继续到TTS Optimizer               ╔═══════════════╗
           │                            ║   END (终止)   ║
           │                            ║  原因：所有视   ║
           │                            ║  频的Video Edi ║
           │                            ║  t都失败        ║
           │                            ╚═══════════════╝
           ↓
    ┌─────────────────────────────────────────────────────────────┐
    │  TTS Text Optimizer Agent (DeepSeek语义切分)                 │
    │  - 遍历selected_videos (只处理有remapped_subtitles的)        │
    │  - 调用DeepSeek-V3进行语义切分，每段≤150字符                 │
    │  - 保持语义完整性，优化停顿位置                              │
    │  - 更新每个video的字段：                                      │
    │    • tts_optimized_segments: 优化后的文本片段                │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓ (无条件跳转 - ⚠️ 假设不会失败)
    ┌─────────────────────────────────────────────────────────────┐
    │  TTS Aligned Agent (生成TTS音频)                              │
    │  - 遍历selected_videos (只处理有tts_optimized_segments的)    │
    │  - 调用腾讯云TTS短文本API (超自然大模型音色)                 │
    │  - 串行执行（不支持并发），带重试机制                        │
    │  - 为每个片段生成音频，中间插入静音                          │
    │  - 拼接所有音频文件 → 完整的TTS音频                          │
    │  - 更新每个video的字段：                                      │
    │    • tts_audio_file: 完整的TTS音频文件                       │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓
    ╔═════════════════════════════════════════════════════════════╗
    ║  [条件判断7] route_after_tts                                 ║
    ║  判断逻辑：                                                  ║
    ║  has_tts_audio = any(                                       ║
    ║      video.get("tts_audio_file")                            ║
    ║      for video in selected_videos                           ║
    ║  )                                                           ║
    ║  → 是否有至少1个视频生成了TTS音频？                          ║
    ╚═════════════════════╦═══════════════════════════════════════╝
                          ↓
           ┌──────────────┴──────────────┐
           │                              │
    【是】 has_tts_audio == True          has_tts_audio == False 【否】
           ↓                              ↓
      继续到Final Merge                 ╔═══════════════╗
           │                            ║   END (终止)   ║
           │                            ║  原因：所有视   ║
           │                            ║  频的TTS都失败  ║
           │                            ╚═══════════════╝
           ↓
    ┌─────────────────────────────────────────────────────────────┐
    │  Final Merge Agent (视频音频合成)                             │
    │  - 遍历selected_videos (只处理有edited_video+tts_audio的)    │
    │  - 使用FFmpeg合成视频和音频                                  │
    │  - 移除原视频的音轨，替换为TTS音频                           │
    │  - 更新每个video的字段：                                      │
    │    • final_video_file: 最终合成的视频文件                    │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓
    ╔═════════════════════════════════════════════════════════════╗
    ║  [条件判断8] route_after_final_merge                         ║
    ║  判断逻辑：                                                  ║
    ║  has_final_video = any(                                     ║
    ║      video.get("final_video_file")                          ║
    ║      for video in selected_videos                           ║
    ║  )                                                           ║
    ║  → 是否有至少1个视频合成成功？                               ║
    ╚═════════════════════╦═══════════════════════════════════════╝
                          ↓
           ┌──────────────┴──────────────┐
           │                              │
    【是】 has_final_video == True       has_final_video == False 【否】
           ↓                              ↓
      继续到Script Gen                  ╔═══════════════╗
           │                            ║   END (终止)   ║
           │                            ║  原因：所有视   ║
           │                            ║  频的Final Mer ║
           │                            ║  ge都失败       ║
           │                            ╚═══════════════╝
           ↓
    ┌─────────────────────────────────────────────────────────────┐
    │  Script Generation Agent (生成文案)                           │
    │  - 基于视频内容生成发布文案                                  │
    │  - 无条件跳转                                                │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓ (无条件跳转)
    ┌─────────────────────────────────────────────────────────────┐
    │  Thumbnail Agent (生成封面)                                   │
    │  - 提取关键帧作为封面                                        │
    │  - 无条件跳转                                                │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓ (无条件跳转)
    ┌─────────────────────────────────────────────────────────────┐
    │  Social Copy Agent (生成社交媒体文案)                         │
    │  - 生成抖音、小红书等平台的文案                              │
    │  - 无条件跳转                                                │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓ (无条件跳转)
    ┌─────────────────────────────────────────────────────────────┐
    │  Human Review 2 (第二次人工审核 - 发布审核)                   │
    │  - 展示final_video_file、文案、封面给用户                    │
    │  - 用户决定是否批准发布 → publish_approved (bool)            │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓
    ╔═════════════════════════════════════════════════════════════╗
    ║  [条件判断9] route_after_review_2                            ║
    ║  判断逻辑：                                                  ║
    ║  publish_approved = state.get("publish_approved", False)    ║
    ║  → 用户是否批准发布？                                        ║
    ╚═════════════════════╦═══════════════════════════════════════╝
                          ↓
           ┌──────────────┴──────────────┐
           │                              │
    【是】 publish_approved == True      publish_approved == False 【否】
           ↓                              ↓
      继续到发布流程                    ╔═══════════════╗
           │                            ║   END (终止)   ║
           │                            ║  原因：用户拒   ║
           │                            ║  绝发布         ║
           │                            ╚═══════════════╝
           ↓
    ┌─────────────────────────────────────────────────────────────┐
    │  Douyin Publisher Agent (发布到抖音)                          │
    │  - 调用抖音开放平台API发布视频                               │
    │  - 无条件跳转                                                │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓ (无条件跳转)
    ┌─────────────────────────────────────────────────────────────┐
    │  Xiaohongshu Publisher Agent (发布到小红书)                   │
    │  - 调用小红书开放平台API发布视频                             │
    │  - 无条件跳转                                                │
    └─────────────────────┬───────────────────────────────────────┘
                          ↓ (无条件跳转)
                   ╔═══════════════╗
                   ║ END (流程结束) ║
                   ║  输出：发布成   ║
                   ║  功的视频链接   ║
                   ╚═══════════════╝
```

---

## 🔄 **重试循环详解（Download + Cookie Manager）**

```
┌───────────────────────────────────────────────────────────────┐
│                    Download重试循环                             │
│                                                                 │
│  初始状态: retry_count = 0                                      │
│                                                                 │
│  ┌─────────┐         ┌──────────────┐        ┌──────────────┐ │
│  │ Download│         │ route_after_ │        │   Cookie     │ │
│  │  Agent  │────────▶│  download    │───────▶│   Manager    │ │
│  └─────────┘         └──────────────┘        └──────┬───────┘ │
│       ▲                     │                        │         │
│       │                     │ has_success            │         │
│       │                     ├─────────────▶ Transcription     │
│       │                     │                        │         │
│       │                     │ all_failed &&          │         │
│       │                     │ retry_count >= 3       │         │
│       │                     ├─────────────▶ END      │         │
│       │                     │                        │         │
│       │   retry_count += 1  │ has_cookie_error &&    │         │
│       │   (最多3次)         │ retry_count < 3        │         │
│       └─────────────────────┴────────────────────────┘         │
│                                                                 │
│  每次循环：                                                     │
│  1. 尝试下载                                                    │
│  2. 检查是否有Cookie错误                                       │
│  3. 如果有 && retry_count < 3:                                 │
│     a. 打开浏览器让用户登录                                    │
│     b. 提取新的cookies                                         │
│     c. retry_count += 1                                        │
│     d. 返回Download再试                                        │
│  4. 如果retry_count >= 3 → END                                 │
└───────────────────────────────────────────────────────────────┘
```

---

## 📊 **所有条件判断汇总表**

| 条件判断 | 位置 | 判断逻辑 | 成功分支 | 失败分支 |
|---------|------|---------|---------|---------|
| **route_after_review_1** | Human Review 1 → ? | `len(selected_videos) > 0` | Download | END (用户未选择) |
| **route_after_download** | Download → ? | 复杂逻辑（见下方详细说明） | Transcription / Cookie Manager | END (全部失败且重试≥3次) |
| **route_after_transcription** | Transcription → ? | `any(v.get("subtitle_file") or v.get("transcript"))` | Translation | END (全部失败) |
| **route_after_translation** | Translation → ? | `any(v.get("translated_subtitles"))` | Summary | END (全部失败) |
| **route_after_summary** | Summary → ? | `any(v.get("key_segments"))` | Video Edit | END (全部失败) |
| **route_after_video_edit** | Video Edit → ? | `any(v.get("edited_video_file"))` | TTS Optimizer | END (全部失败) |
| **route_after_tts** | TTS Aligned → ? | `any(v.get("tts_audio_file"))` | Final Merge | END (全部失败) |
| **route_after_final_merge** | Final Merge → ? | `any(v.get("final_video_file"))` | Script Gen | END (全部失败) |
| **route_after_review_2** | Human Review 2 → ? | `state.get("publish_approved") == True` | Douyin Publish | END (用户拒绝) |

---

## 🔍 **route_after_download 详细逻辑（最复杂）**

```python
def route_after_download(state):
    selected_videos = state.get("selected_videos", [])
    retry_count = state.get("download_retry_count", 0)
    max_retries = 3
    
    # 第1步：统计下载结果
    has_success = False         # 是否有至少1个成功
    has_cookie_error = False    # 是否有Cookie错误
    all_failed = True           # 是否全部失败
    
    for video in selected_videos:
        if video.get("video_file"):  # 有video_file说明下载成功
            has_success = True
            all_failed = False
        elif "cookie" in str(video.get("download_error", "")).lower():
            has_cookie_error = True  # 错误信息包含"cookie"
    
    # 第2步：决策逻辑（按优先级）
    
    # 优先级1：有成功 → 继续（即使有部分失败）
    if has_success:
        logger.info("[Workflow] ✅ 下载成功，继续流程")
        return "transcription"
    
    # 优先级2：Cookie错误 + 未超重试 → 刷新Cookie
    if has_cookie_error and retry_count < max_retries:
        logger.warning(f"[Workflow] 🍪 Cookie错误，重试 ({retry_count+1}/3)")
        state["download_retry_count"] = retry_count + 1
        return "cookie_manager"  # → Cookie Manager → Download (循环)
    
    # 优先级3：全部失败 + 超重试 → 终止
    if all_failed and retry_count >= max_retries:
        logger.error("[Workflow] ❌ 全部失败且重试3次，终止")
        return END
    
    # 优先级4：其他情况 → 继续（记录警告）
    logger.warning("[Workflow] ⚠️  部分下载失败，继续流程")
    return "transcription"
```

**决策树：**
```
has_success?
  ├─ 是 → Transcription
  └─ 否 → has_cookie_error && retry_count < 3?
           ├─ 是 → Cookie Manager (retry_count += 1)
           └─ 否 → all_failed && retry_count >= 3?
                    ├─ 是 → END
                    └─ 否 → Transcription (其他错误)
```

---

## 🚫 **终止条件汇总**

整个Workflow有以下9个终止点：

1. **Human Review 1** - 用户未选择任何视频
2. **Download** - 全部下载失败且重试3次后仍失败
3. **Transcription** - 全部视频无法获取字幕/transcript
4. **Translation** - 全部视频翻译失败
5. **Summary** - 全部视频无法提取关键片段
6. **Video Edit** - 全部视频剪辑失败
7. **TTS Aligned** - 全部视频TTS生成失败
8. **Final Merge** - 全部视频合成失败
9. **Human Review 2** - 用户拒绝发布

---

## ⚠️ **无条件跳转节点（可能的风险点）**

以下节点是**无条件跳转**，即使失败也会继续：

1. **TTS Optimizer → TTS Aligned** (假设DeepSeek语义切分不会失败)
2. **Script Gen → Thumbnail** (假设文案生成不影响封面)
3. **Thumbnail → Social Copy** (假设封面生成不影响文案)
4. **Social Copy → Human Review 2** (假设文案生成不影响审核)
5. **Douyin Publish → Xiaohongshu Publish** (假设抖音发布不影响小红书)

**⚠️ 这些无条件跳转是否合理？需要您确认！**

---

## 📝 **流程总结**

- **总节点数**: 17个
- **条件判断点**: 9个
- **终止出口**: 9个
- **重试循环**: 1个 (Download + Cookie Manager)
- **人工审核点**: 2个 (Human Review 1 & 2)
- **无条件跳转**: 5个 (需确认是否合理)

**核心设计理念：**
- ✅ **至少1个成功就继续**（部分失败不影响整体）
- ✅ **全部失败立即终止**（不浪费资源）
- ✅ **Cookie错误自动重试**（最多3次）
- ⚠️ **某些节点无条件跳转**（可能需要改进）

---

**创建时间**: 2025-10-26  
**版本**: v1.0 - 超详细流程图

