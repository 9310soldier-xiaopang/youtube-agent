# 🔥 Workflow完整条件判断设计

## 🎯 **核心设计原则（用户确认）**

### **原则1：每个Agent都是黑盒**
```
输入 → Agent (黑盒) → 输出
                      ↓
              验证输出是否符合要求
              ↓              ↓
          符合(继续)    不符合(终止)
```

### **原则2：强依赖必须终止**
- Video Edit失败 → 没视频，无法合成 → **终止**
- TTS失败 → 没音频，无法合成 → **终止**
- Script Gen失败 → 没文案，影响发布 → **终止**
- 任何重要节点失败 → **终止**

### **原则3：没有"假设不会失败"**
- ❌ 错误思维："TTS Optimizer只是文本处理，不会失败"
- ✅ 正确思维：
  - DeepSeek API可能挂
  - 返回格式可能错误
  - 网络可能超时
  - **必须验证输出！**

### **原则4：容错逻辑**
- 不只是终止，要分析原因
- 记录详细日志
- 可重试的错误要重试
- 不可重试的错误立即终止

---

## 📋 **所有节点的完整条件判断（共15个）**

### **1. YouTube Crawler → Human Review 1**

```python
def route_after_crawler(state):
    """
    验证：是否搜索到视频？
    
    输出要求：video_list不为空
    """
    video_list = state.get("video_list", [])
    
    if len(video_list) > 0:
        logger.info(f"[Workflow] ✅ YouTube Crawler成功：搜索到 {len(video_list)} 个视频")
        return "human_review_1"
    else:
        logger.error(f"[Workflow] ❌ YouTube Crawler失败：未搜索到符合条件的视频")
        logger.error(f"[Workflow] 💡 容错建议：")
        logger.error(f"   1. 放宽搜索条件（降低min_views）")
        logger.error(f"   2. 调整关键词")
        logger.error(f"   3. 扩大时间范围")
        return END
```

---

### **2. Human Review 1 → Download**

```python
def route_after_review_1(state):
    """
    验证：用户是否选择了视频？
    
    输出要求：selected_videos不为空
    """
    selected_videos = state.get("selected_videos", [])
    
    if len(selected_videos) > 0:
        logger.info(f"[Workflow] ✅ Human Review 1成功：用户选择了 {len(selected_videos)} 个视频")
        return "download"
    else:
        logger.error(f"[Workflow] ❌ Human Review 1失败：用户未选择任何视频")
        return END
```

---

### **3. Download → Transcription / Cookie Manager / END**

```python
def route_after_download(state):
    """
    验证：是否有视频下载成功？
    
    输出要求：至少1个video有video_file
    容错逻辑：Cookie错误自动重试（最多3次）
    """
    selected_videos = state.get("selected_videos", [])
    retry_count = state.get("download_retry_count", 0)
    max_retries = 3
    
    # 统计下载结果
    success_videos = [v for v in selected_videos if v.get("video_file")]
    failed_videos = [v for v in selected_videos if not v.get("video_file")]
    cookie_error_videos = [
        v for v in failed_videos 
        if "cookie" in str(v.get("download_error", "")).lower()
    ]
    
    # 决策逻辑
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ Download成功：{len(success_videos)}/{len(selected_videos)} 个视频下载成功")
        if len(failed_videos) > 0:
            logger.warning(f"[Workflow] ⚠️  {len(failed_videos)} 个视频下载失败（继续处理成功的）")
            for v in failed_videos:
                logger.warning(f"   - {v['title'][:40]}: {v.get('download_error', 'Unknown')}")
        return "transcription"
    
    # Cookie错误且未超重试
    if len(cookie_error_videos) > 0 and retry_count < max_retries:
        logger.warning(f"[Workflow] 🍪 Download失败：检测到Cookie错误，尝试刷新 ({retry_count+1}/{max_retries})")
        state["download_retry_count"] = retry_count + 1
        return "cookie_manager"
    
    # 全部失败且超重试
    if len(success_videos) == 0 and retry_count >= max_retries:
        logger.error(f"[Workflow] ❌ Download失败：所有视频下载失败，已重试{max_retries}次")
        logger.error(f"[Workflow] 💡 容错建议：")
        logger.error(f"   1. 检查网络连接")
        logger.error(f"   2. 验证YouTube cookies是否有效")
        logger.error(f"   3. 检查视频是否为私有/删除")
        return END
    
    # 其他错误（不应该到这里）
    logger.error(f"[Workflow] ❌ Download失败：未知错误")
    return END
```

---

### **4. Transcription → Translation**

```python
def route_after_transcription(state):
    """
    验证：是否有视频获取到字幕/transcript？
    
    输出要求：至少1个video有subtitle_file或transcript
    """
    selected_videos = state.get("selected_videos", [])
    
    success_videos = [
        v for v in selected_videos 
        if v.get("subtitle_file") or v.get("transcript")
    ]
    failed_videos = [
        v for v in selected_videos 
        if not (v.get("subtitle_file") or v.get("transcript"))
    ]
    
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ Transcription成功：{len(success_videos)}/{len(selected_videos)} 个视频获取到字幕")
        if len(failed_videos) > 0:
            logger.warning(f"[Workflow] ⚠️  {len(failed_videos)} 个视频Transcription失败")
        return "translation"
    else:
        logger.error(f"[Workflow] ❌ Transcription失败：所有视频都无法获取字幕")
        logger.error(f"[Workflow] 💡 容错建议：")
        logger.error(f"   1. 检查视频是否有音频")
        logger.error(f"   2. 检查Whisper模型是否正确加载")
        logger.error(f"   3. 尝试手动上传字幕文件")
        return END
```

---

### **5. Translation → Summary**

```python
def route_after_translation(state):
    """
    验证：是否有视频翻译成功？
    
    输出要求：至少1个video有translated_subtitles
    容错逻辑：检查DeepSeek API是否正常
    """
    selected_videos = state.get("selected_videos", [])
    
    success_videos = [
        v for v in selected_videos 
        if v.get("translated_subtitles")
    ]
    failed_videos = [
        v for v in selected_videos 
        if not v.get("translated_subtitles")
    ]
    
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ Translation成功：{len(success_videos)}/{len(selected_videos)} 个视频翻译成功")
        if len(failed_videos) > 0:
            logger.warning(f"[Workflow] ⚠️  {len(failed_videos)} 个视频Translation失败")
        return "summary"
    else:
        logger.error(f"[Workflow] ❌ Translation失败：所有视频翻译失败")
        logger.error(f"[Workflow] 💡 容错建议：")
        logger.error(f"   1. 检查DeepSeek API是否可用")
        logger.error(f"   2. 检查API密钥是否有效")
        logger.error(f"   3. 检查网络连接")
        return END
```

---

### **6. Summary → [Video Edit + TTS Optimizer] (并行)**

```python
from langgraph.types import Send

def route_after_summary(state):
    """
    验证：是否有视频提取到关键片段？
    
    输出要求：至少1个video有key_segments
    容错逻辑：检查DeepSeek是否成功分析内容
    """
    selected_videos = state.get("selected_videos", [])
    
    success_videos = [
        v for v in selected_videos 
        if v.get("key_segments") and len(v.get("key_segments", [])) > 0
    ]
    failed_videos = [
        v for v in selected_videos 
        if not (v.get("key_segments") and len(v.get("key_segments", [])) > 0)
    ]
    
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ Summary成功：{len(success_videos)}/{len(selected_videos)} 个视频提取到关键片段")
        if len(failed_videos) > 0:
            logger.warning(f"[Workflow] ⚠️  {len(failed_videos)} 个视频Summary失败")
        
        # 🔥 启动并行处理
        logger.info(f"[Workflow] 🚀 启动并行处理：Video Edit & TTS Optimizer")
        return [
            Send("video_edit", state),
            Send("tts_optimizer", state)
        ]
    else:
        logger.error(f"[Workflow] ❌ Summary失败：所有视频都无法提取关键片段")
        logger.error(f"[Workflow] 💡 容错建议：")
        logger.error(f"   1. 检查DeepSeek API是否正常")
        logger.error(f"   2. 检查视频内容是否有价值")
        logger.error(f"   3. 调整Summary的prompt")
        return END
```

---

### **7. Video Edit → check_merge_ready**

```python
def route_after_video_edit(state):
    """
    验证：是否有视频剪辑成功？
    
    输出要求：至少1个video有edited_video_file
    容错逻辑：检查MoviePy是否正常工作
    """
    selected_videos = state.get("selected_videos", [])
    
    success_videos = [
        v for v in selected_videos 
        if v.get("edited_video_file") and os.path.exists(v.get("edited_video_file", ""))
    ]
    failed_videos = [
        v for v in selected_videos 
        if not (v.get("edited_video_file") and os.path.exists(v.get("edited_video_file", "")))
    ]
    
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ Video Edit成功：{len(success_videos)}/{len(selected_videos)} 个视频剪辑成功")
        if len(failed_videos) > 0:
            logger.warning(f"[Workflow] ⚠️  {len(failed_videos)} 个视频Video Edit失败")
        return "check_merge_ready"
    else:
        logger.error(f"[Workflow] ❌ Video Edit失败：所有视频剪辑失败")
        logger.error(f"[Workflow] 💡 容错建议：")
        logger.error(f"   1. 检查视频文件是否完整")
        logger.error(f"   2. 检查FFmpeg/MoviePy是否安装")
        logger.error(f"   3. 检查磁盘空间是否充足")
        return END
```

---

### **8. TTS Optimizer → TTS Aligned** ⚠️ **关键修改**

```python
def route_after_tts_optimizer(state):
    """
    🔥 验证：DeepSeek语义切分是否成功？
    
    输出要求：至少1个video有tts_optimized_segments
    容错逻辑：
    1. 检查DeepSeek API调用是否成功
    2. 验证返回数据格式是否正确
    3. 检查切分后的文本是否符合要求（每段≤150字符）
    """
    selected_videos = state.get("selected_videos", [])
    
    success_videos = []
    failed_videos = []
    
    for video in selected_videos:
        optimized_segments = video.get("tts_optimized_segments", {})
        
        # 验证1：是否有优化后的segments
        if not optimized_segments:
            failed_videos.append(video)
            logger.warning(f"[TTS Optimizer] ❌ {video['title'][:40]}: 无优化后的segments")
            continue
        
        # 验证2：segments是否有数据
        all_segments = []
        for segment_id, segments_list in optimized_segments.items():
            all_segments.extend(segments_list)
        
        if len(all_segments) == 0:
            failed_videos.append(video)
            logger.warning(f"[TTS Optimizer] ❌ {video['title'][:40]}: segments为空")
            continue
        
        # 验证3：每段是否≤150字符
        invalid_segments = [s for s in all_segments if len(s) > 150]
        if len(invalid_segments) > 0:
            failed_videos.append(video)
            logger.warning(f"[TTS Optimizer] ❌ {video['title'][:40]}: {len(invalid_segments)} 段超过150字符")
            continue
        
        success_videos.append(video)
    
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ TTS Optimizer成功：{len(success_videos)}/{len(selected_videos)} 个视频语义切分成功")
        if len(failed_videos) > 0:
            logger.warning(f"[Workflow] ⚠️  {len(failed_videos)} 个视频TTS Optimizer失败")
        return "tts_aligned"
    else:
        logger.error(f"[Workflow] ❌ TTS Optimizer失败：所有视频语义切分失败")
        logger.error(f"[Workflow] 💡 容错建议：")
        logger.error(f"   1. 检查DeepSeek API是否正常")
        logger.error(f"   2. 检查prompt设计是否合理")
        logger.error(f"   3. 检查返回数据格式解析逻辑")
        return END

# 添加条件边（不再是无条件）
workflow.add_conditional_edges(
    "tts_optimizer",
    route_after_tts_optimizer,
    {
        "tts_aligned": "tts_aligned",
        END: END
    }
)
```

---

### **9. TTS Aligned → check_merge_ready**

```python
def route_after_tts(state):
    """
    验证：是否有视频生成TTS音频成功？
    
    输出要求：至少1个video有tts_audio_file
    容错逻辑：检查腾讯云TTS API是否正常
    """
    selected_videos = state.get("selected_videos", [])
    
    success_videos = [
        v for v in selected_videos 
        if v.get("tts_audio_file") and os.path.exists(v.get("tts_audio_file", ""))
    ]
    failed_videos = [
        v for v in selected_videos 
        if not (v.get("tts_audio_file") and os.path.exists(v.get("tts_audio_file", "")))
    ]
    
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ TTS Aligned成功：{len(success_videos)}/{len(selected_videos)} 个视频TTS生成成功")
        if len(failed_videos) > 0:
            logger.warning(f"[Workflow] ⚠️  {len(failed_videos)} 个视频TTS失败")
        return "check_merge_ready"
    else:
        logger.error(f"[Workflow] ❌ TTS Aligned失败：所有视频TTS生成失败")
        logger.error(f"[Workflow] 💡 容错建议：")
        logger.error(f"   1. 检查腾讯云TTS API配额")
        logger.error(f"   2. 检查API密钥是否有效")
        logger.error(f"   3. 检查网络连接")
        logger.error(f"   4. 检查文本切分是否合理")
        return END
```

---

### **10. check_merge_ready → Final Merge**

```python
def check_merge_ready(state):
    """
    🔥 并行汇总节点：检查两条链路是否都成功
    
    验证：
    1. Video Edit是否有edited_video_file
    2. TTS Aligned是否有tts_audio_file
    
    逻辑：两者都成功才继续，任一失败都终止
    """
    selected_videos = state.get("selected_videos", [])
    
    videos_with_edited = [
        v for v in selected_videos 
        if v.get("edited_video_file") and os.path.exists(v.get("edited_video_file", ""))
    ]
    videos_with_tts = [
        v for v in selected_videos 
        if v.get("tts_audio_file") and os.path.exists(v.get("tts_audio_file", ""))
    ]
    
    # 找出同时有edited_video_file和tts_audio_file的视频
    ready_videos = [
        v for v in selected_videos
        if (v.get("edited_video_file") and os.path.exists(v.get("edited_video_file", "")))
        and (v.get("tts_audio_file") and os.path.exists(v.get("tts_audio_file", "")))
    ]
    
    if len(ready_videos) > 0:
        logger.info(f"[Workflow] ✅ 并行任务完成：{len(ready_videos)} 个视频ready for Final Merge")
        logger.info(f"   - Video Edit完成：{len(videos_with_edited)} 个")
        logger.info(f"   - TTS完成：{len(videos_with_tts)} 个")
        logger.info(f"   - 都完成：{len(ready_videos)} 个")
        return "final_merge"
    else:
        logger.error(f"[Workflow] ❌ 并行任务失败：无视频可以进行Final Merge")
        if len(videos_with_edited) == 0:
            logger.error(f"   ❌ Video Edit全部失败")
        if len(videos_with_tts) == 0:
            logger.error(f"   ❌ TTS全部失败")
        logger.error(f"[Workflow] 💡 容错建议：查看上述Video Edit和TTS的失败原因")
        return END
```

---

### **11. Final Merge → Script Gen**

```python
def route_after_final_merge(state):
    """
    验证：是否有视频合成成功？
    
    输出要求：至少1个video有final_video_file
    """
    selected_videos = state.get("selected_videos", [])
    
    success_videos = [
        v for v in selected_videos 
        if v.get("final_video_file") and os.path.exists(v.get("final_video_file", ""))
    ]
    
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ Final Merge成功：{len(success_videos)}/{len(selected_videos)} 个视频合成成功")
        return "script_gen"
    else:
        logger.error(f"[Workflow] ❌ Final Merge失败：所有视频合成失败")
        logger.error(f"[Workflow] 💡 容错建议：")
        logger.error(f"   1. 检查FFmpeg是否安装")
        logger.error(f"   2. 检查视频和音频文件是否完整")
        logger.error(f"   3. 检查磁盘空间")
        return END
```

---

### **12. Script Gen → Thumbnail**

```python
def route_after_script_gen(state):
    """
    验证：是否生成了发布文案？
    
    输出要求：至少1个video有script
    """
    selected_videos = state.get("selected_videos", [])
    
    success_videos = [
        v for v in selected_videos 
        if v.get("script") and len(v.get("script", "").strip()) > 0
    ]
    
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ Script Gen成功：{len(success_videos)}/{len(selected_videos)} 个视频生成文案")
        return "thumbnail"
    else:
        logger.error(f"[Workflow] ❌ Script Gen失败：所有视频文案生成失败")
        logger.error(f"[Workflow] 💡 容错建议：检查LLM API是否正常")
        return END
```

---

### **13. Thumbnail → Social Copy**

```python
def route_after_thumbnail(state):
    """
    验证：是否生成了封面？
    
    输出要求：至少1个video有thumbnail_file
    """
    selected_videos = state.get("selected_videos", [])
    
    success_videos = [
        v for v in selected_videos 
        if v.get("thumbnail_file") and os.path.exists(v.get("thumbnail_file", ""))
    ]
    
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ Thumbnail成功：{len(success_videos)}/{len(selected_videos)} 个视频生成封面")
        return "social_copy"
    else:
        logger.error(f"[Workflow] ❌ Thumbnail失败：所有视频封面生成失败")
        logger.error(f"[Workflow] 💡 容错建议：检查视频关键帧提取逻辑")
        return END
```

---

### **14. Social Copy → Human Review 2**

```python
def route_after_social_copy(state):
    """
    验证：是否生成了社交媒体文案？
    
    输出要求：至少1个video有social_copy
    """
    selected_videos = state.get("selected_videos", [])
    
    success_videos = [
        v for v in selected_videos 
        if v.get("social_copy") and len(v.get("social_copy", {}).get("douyin", "").strip()) > 0
    ]
    
    if len(success_videos) > 0:
        logger.info(f"[Workflow] ✅ Social Copy成功：{len(success_videos)}/{len(selected_videos)} 个视频生成社交文案")
        return "human_review_2"
    else:
        logger.error(f"[Workflow] ❌ Social Copy失败：所有视频社交文案生成失败")
        logger.error(f"[Workflow] 💡 容错建议：检查LLM API是否正常")
        return END
```

---

### **15. Human Review 2 → Publish**

```python
def route_after_review_2(state):
    """
    验证：用户是否批准发布？
    
    输出要求：publish_approved == True
    """
    publish_approved = state.get("publish_approved", False)
    
    if publish_approved:
        logger.info(f"[Workflow] ✅ Human Review 2通过：用户批准发布")
        return "douyin_publish"
    else:
        logger.info(f"[Workflow] ℹ️  Human Review 2拒绝：用户拒绝发布")
        return END
```

---

## 📊 **条件判断汇总表**

| # | 节点 | 输出要求 | 失败处理 | 容错建议 |
|---|------|---------|---------|---------|
| 1 | YouTube Crawler | video_list不为空 | 终止 | 调整搜索条件 |
| 2 | Human Review 1 | selected_videos不为空 | 终止 | 用户重新选择 |
| 3 | Download | 至少1个video_file | Cookie错误重试3次，其他终止 | 检查cookies/网络 |
| 4 | Transcription | 至少1个subtitle/transcript | 终止 | 检查Whisper模型 |
| 5 | Translation | 至少1个translated_subtitles | 终止 | 检查DeepSeek API |
| 6 | Summary | 至少1个key_segments | 终止 | 检查prompt设计 |
| 7 | Video Edit | 至少1个edited_video_file | 终止 | 检查FFmpeg/MoviePy |
| 8 | **TTS Optimizer** | **至少1个tts_optimized_segments** | **终止** | **检查DeepSeek API/格式** |
| 9 | TTS Aligned | 至少1个tts_audio_file | 终止 | 检查腾讯云TTS配额 |
| 10 | check_merge_ready | 同时有edited+tts | 终止 | 查看上述失败原因 |
| 11 | Final Merge | 至少1个final_video_file | 终止 | 检查FFmpeg |
| 12 | Script Gen | 至少1个script | 终止 | 检查LLM API |
| 13 | Thumbnail | 至少1个thumbnail_file | 终止 | 检查关键帧提取 |
| 14 | Social Copy | 至少1个social_copy | 终止 | 检查LLM API |
| 15 | Human Review 2 | publish_approved==True | 终止 | 用户决定 |

---

## 🎯 **核心改进总结**

### **1. TTS Optimizer 不再无条件跳转！**
```python
# ❌ 错误设计（之前）
workflow.add_edge("tts_optimizer", "tts_aligned")  # 无条件

# ✅ 正确设计（现在）
workflow.add_conditional_edges(
    "tts_optimizer",
    route_after_tts_optimizer,  # 🔥 验证DeepSeek返回数据
    {
        "tts_aligned": "tts_aligned",
        END: END
    }
)
```

### **2. 每个节点都验证输出**
```python
def route_after_XXX(state):
    # 1. 提取输出
    output = state.get("XXX_field")
    
    # 2. 验证输出是否符合要求
    if validate(output):
        return "next_node"
    else:
        logger.error("输出不符合要求")
        logger.error("容错建议: ...")
        return END
```

### **3. 详细的容错建议**
每个失败都给出：
- ✅ 失败原因
- ✅ 检查项
- ✅ 修复建议

---

## ✅ **最终确认**

**所有15个条件判断都设计完成！**

- ✅ **没有"假设不会失败"**
- ✅ **每个Agent都是黑盒，验证输出**
- ✅ **强依赖失败必须终止**
- ✅ **详细的容错逻辑和建议**

**请确认是否可以开始实现到workflow.py？**

