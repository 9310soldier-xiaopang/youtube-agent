"""
Download Agent 测试

测试流程:
1. 使用Phase 1的结果（或创建测试数据）
2. 调用Download Agent下载视频
3. 验证下载的文件
4. 检查state更新是否正确
"""

import asyncio
import json
import os
import sys

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.download import DownloadAgent


async def test_download_agent():
    """测试Download Agent"""
    
    print("\n" + "="*80)
    print("  Download Agent 测试")
    print("="*80 + "\n")
    
    # 准备测试数据 - 使用一个短视频进行测试
    test_state = {
        "selected_videos": [
            {
                "video_id": "dQw4w9WgXcQ",  # Rick Astley - Never Gonna Give You Up (3分33秒)
                "title": "Rick Astley - Never Gonna Give You Up (Official Video)",
                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "duration": 213,
                "views": 1500000000,
                "channel": "Rick Astley"
            }
        ],
        "logs": [],
        "session_id": "test_download"
    }
    
    print("📋 测试配置:")
    print(f"  视频数量: {len(test_state['selected_videos'])}")
    print(f"  测试视频: {test_state['selected_videos'][0]['title']}")
    print(f"  视频ID: {test_state['selected_videos'][0]['video_id']}")
    print(f"  时长: {test_state['selected_videos'][0]['duration']}秒")
    
    # 创建Download Agent
    print("\n" + "="*80)
    print("  执行下载")
    print("="*80)
    
    agent = DownloadAgent(output_dir="./downloads")
    
    # 执行下载
    result_state = await agent.execute(test_state)
    
    # 验证结果
    print("\n" + "="*80)
    print("  验证结果")
    print("="*80)
    
    downloaded_video = result_state["selected_videos"][0]
    
    print(f"\n📊 下载结果:")
    print(f"  视频文件: {downloaded_video.get('video_file', 'N/A')}")
    print(f"  字幕文件: {downloaded_video.get('subtitle_file', 'N/A')}")
    
    # 验证文件是否存在
    video_file = downloaded_video.get("video_file")
    subtitle_file = downloaded_video.get("subtitle_file")
    
    if video_file and os.path.exists(video_file):
        file_size_mb = os.path.getsize(video_file) / (1024 * 1024)
        print(f"\n✅ 视频文件验证通过")
        print(f"   路径: {video_file}")
        print(f"   大小: {file_size_mb:.2f} MB")
    else:
        print(f"\n❌ 视频文件不存在: {video_file}")
    
    if subtitle_file and os.path.exists(subtitle_file):
        file_size_kb = os.path.getsize(subtitle_file) / 1024
        print(f"\n✅ 字幕文件验证通过")
        print(f"   路径: {subtitle_file}")
        print(f"   大小: {file_size_kb:.2f} KB")
    else:
        print(f"\n⚠️  字幕文件不存在（将使用Whisper转录）")
    
    # 保存测试结果
    test_results = {
        "test_summary": {
            "video_downloaded": video_file is not None and os.path.exists(video_file),
            "subtitle_downloaded": subtitle_file is not None and os.path.exists(subtitle_file),
            "video_file": video_file,
            "subtitle_file": subtitle_file
        },
        "logs": result_state.get("logs", [])
    }
    
    with open("download_test_results.json", "w", encoding="utf-8") as f:
        json.dump(test_results, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*80)
    print("  测试完成")
    print("="*80)
    print("\n📁 测试结果已保存到: download_test_results.json")
    
    if video_file and os.path.exists(video_file):
        print("\n✅ Download Agent 测试通过")
        print("   可以安全地传递给后续Agent（Transcription、Translation等）")
    else:
        print("\n❌ Download Agent 测试失败")


async def test_download_with_phase1_results():
    """使用Phase 1的实际结果测试"""
    
    print("\n" + "="*80)
    print("  Download Agent 测试 - 使用Phase 1结果")
    print("="*80 + "\n")
    
    # 尝试加载Phase 1的结果
    phase1_results_file = "phase1_auto_test_results.json"
    
    if not os.path.exists(phase1_results_file):
        print(f"⚠️  未找到Phase 1结果文件: {phase1_results_file}")
        print("    请先运行: python test_phase1_auto.py")
        return
    
    # 加载Phase 1结果
    with open(phase1_results_file, "r", encoding="utf-8") as f:
        phase1_results = json.load(f)
    
    selected_videos = phase1_results.get("selected_videos", [])
    
    if not selected_videos:
        print("❌ Phase 1结果中没有选中的视频")
        return
    
    print(f"📋 从Phase 1加载了 {len(selected_videos)} 个视频:")
    for i, v in enumerate(selected_videos, 1):
        print(f"  {i}. {v['title'][:60]}")
        print(f"     视频ID: {v['video_id']}")
    
    # 准备state
    test_state = {
        "selected_videos": selected_videos,
        "logs": [],
        "session_id": "test_download_phase1"
    }
    
    # 创建Download Agent
    print("\n" + "="*80)
    print("  执行下载")
    print("="*80)
    
    agent = DownloadAgent(output_dir="./downloads")
    
    # 执行下载
    result_state = await agent.execute(test_state)
    
    # 验证结果
    print("\n" + "="*80)
    print("  验证结果")
    print("="*80)
    
    success_count = 0
    for video in result_state["selected_videos"]:
        video_file = video.get("video_file")
        if video_file and os.path.exists(video_file):
            success_count += 1
    
    print(f"\n📊 下载统计:")
    print(f"  总数: {len(selected_videos)}")
    print(f"  成功: {success_count}")
    print(f"  失败: {len(selected_videos) - success_count}")
    
    # 保存结果
    test_results = {
        "test_summary": {
            "total_videos": len(selected_videos),
            "success_count": success_count,
            "failed_count": len(selected_videos) - success_count
        },
        "downloaded_videos": result_state["selected_videos"],
        "logs": result_state.get("logs", [])
    }
    
    with open("download_phase1_test_results.json", "w", encoding="utf-8") as f:
        json.dump(test_results, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*80)
    print("  测试完成")
    print("="*80)
    print("\n📁 测试结果已保存到: download_phase1_test_results.json")
    
    if success_count == len(selected_videos):
        print("\n✅ 所有视频下载成功")
        print("   可以继续Phase 2的后续步骤（Transcription、Translation等）")
    else:
        print(f"\n⚠️  部分视频下载失败")


if __name__ == "__main__":
    import sys
    
    print("\n选择测试模式:")
    print("  1. 快速测试（下载一个短视频）")
    print("  2. 使用Phase 1结果（下载Phase 1选中的视频）")
    
    if len(sys.argv) > 1 and sys.argv[1] == "phase1":
        # 使用Phase 1结果
        asyncio.run(test_download_with_phase1_results())
    else:
        # 快速测试
        asyncio.run(test_download_agent())

