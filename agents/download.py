"""
Download Agent - 视频下载Agent

使用yt-dlp下载YouTube视频和字幕

职责:
1. 下载选中的视频（最佳质量mp4格式）
2. 下载英文字幕（优先人工字幕，其次自动生成）
3. 保存到downloads目录
4. 更新state中的文件路径
"""

import os
import subprocess
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class DownloadAgent:
    """视频下载Agent"""
    
    def __init__(self, output_dir: str = "./downloads"):
        """
        初始化Download Agent
        
        Args:
            output_dir: 下载目录
        """
        self.output_dir = output_dir
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        logger.info(f"[Download Agent] 输出目录: {output_dir}")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行视频下载
        
        Args:
            state: 当前状态，包含selected_videos和可选的cookies_file
            
        Returns:
            更新后的状态（包含下载的文件路径）
        """
        logger.info("[Download Agent] 开始下载视频...")
        
        # 🆕 获取cookies文件（如果有）
        self.cookies_file = state.get("cookies_file")
        if self.cookies_file and os.path.exists(self.cookies_file):
            logger.info(f"[Download Agent] ✅ 使用cookies文件: {self.cookies_file}")
        else:
            logger.info("[Download Agent] ⚠️  无cookies文件，将尝试无登录下载")
            self.cookies_file = None
        
        selected_videos = state.get("selected_videos", [])
        
        if not selected_videos:
            logger.warning("[Download Agent] 没有选中的视频")
            state["logs"].append("[Download Agent] 没有选中的视频，跳过下载")
            return state
        
        print(f"\n[Download Agent] 准备下载 {len(selected_videos)} 个视频...")
        
        success_count = 0
        failed_count = 0
        
        for i, video in enumerate(selected_videos, 1):
            video_id = video["video_id"]
            title = video["title"]
            
            print(f"\n{'='*80}")
            print(f"[{i}/{len(selected_videos)}] 下载视频: {title[:60]}")
            print(f"视频ID: {video_id}")
            print(f"{'='*80}")
            
            try:
                # 下载视频和字幕（传递完整的video信息）
                video_file, subtitle_file = await self._download_video(video)
                
                # 更新state
                video["video_file"] = video_file
                video["subtitle_file"] = subtitle_file
                
                success_count += 1
                logger.info(f"[Download Agent] 成功下载: {video_id}")
                print(f"✅ 下载成功")
                print(f"   视频文件: {video_file}")
                print(f"   字幕文件: {subtitle_file if subtitle_file else '无字幕'}")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[Download Agent] 下载失败 {video_id}: {str(e)}"
                logger.error(error_msg)
                state["logs"].append(error_msg)
                
                print(f"❌ 下载失败: {str(e)}")
                
                # 记录失败但继续处理其他视频
                video["video_file"] = None
                video["subtitle_file"] = None
                video["download_error"] = str(e)
        
        # 记录总结
        summary = f"[Download Agent] 完成: 成功 {success_count} 个，失败 {failed_count} 个"
        state["logs"].append(summary)
        logger.info(summary)
        
        print(f"\n{'='*80}")
        print(f"下载任务完成")
        print(f"  成功: {success_count} 个")
        print(f"  失败: {failed_count} 个")
        print(f"{'='*80}\n")
        
        return state
    
    def _sanitize_filename(self, name: str, max_length: int = 100) -> str:
        """
        清理文件/文件夹名称，移除非法字符
        
        Args:
            name: 原始名称
            max_length: 最大长度
            
        Returns:
            清理后的名称
        """
        # 移除或替换非法字符
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            name = name.replace(char, '_')
        
        # 移除首尾空格和点
        name = name.strip('. ')
        
        # 限制长度
        if len(name) > max_length:
            name = name[:max_length].strip()
        
        return name
    
    def _determine_category(self, video_info: dict) -> str:
        """
        根据视频信息确定专业领域分类
        
        Args:
            video_info: 视频信息字典
            
        Returns:
            分类名称
        """
        title = video_info.get('title', '').lower()
        description = video_info.get('description', '').lower() if video_info.get('description') else ''
        
        # 根据关键词匹配分类
        if any(kw in title or kw in description for kw in ['agent', 'agentic', 'langgraph', 'langchain']):
            return 'AI_Agent'
        elif any(kw in title or kw in description for kw in ['llm', 'language model', 'gpt', 'claude']):
            return 'LLM'
        elif any(kw in title or kw in description for kw in ['rag', 'retrieval', 'vector']):
            return 'RAG'
        elif any(kw in title or kw in description for kw in ['memory', 'context', 'knowledge']):
            return 'Memory'
        else:
            return 'General'
    
    def _save_metadata(self, metadata_file: str, video_info: dict, video_file: str, 
                       subtitle_file: str, category: str, video_dir: str):
        """
        保存视频元数据到 JSON 文件
        
        Args:
            metadata_file: 元数据文件路径
            video_info: 视频信息字典
            video_file: 视频文件路径
            subtitle_file: 字幕文件路径
            category: 分类名称
            video_dir: 视频目录
        """
        import json
        from datetime import datetime
        
        metadata = {
            "video_id": video_info.get('video_id', ''),
            "title": video_info.get('title', ''),
            "url": f"https://www.youtube.com/watch?v={video_info.get('video_id', '')}",
            "channel_title": video_info.get('channel_title', ''),
            "view_count": video_info.get('view_count', 0),
            "like_count": video_info.get('like_count', 0),
            "comment_count": video_info.get('comment_count', 0),
            "category": category,
            "downloaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "video_file": os.path.basename(video_file),
            "subtitle_file": os.path.basename(subtitle_file) if subtitle_file else None,
            "video_dir": video_dir,
        }
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        
        logger.info(f"[Download Agent] 元数据已保存: {metadata_file}")
    
    async def _download_video(self, video_info: dict) -> tuple:
        """
        下载单个视频
        
        Args:
            video_info: 视频信息字典（包含 video_id, title, channel_title 等）
            
        Returns:
            (video_file, subtitle_file) 元组
        """
        video_id = video_info['video_id']
        title = video_info['title']
        
        # 🔥 新的目录结构：按分类/视频标题/文件
        # 1. 确定分类
        category = self._determine_category(video_info)
        
        # 2. 创建分类目录
        category_dir = os.path.join(self.output_dir, category)
        os.makedirs(category_dir, exist_ok=True)
        
        # 3. 创建视频专属文件夹（🔥 格式：videoId-视频名称）
        safe_title = self._sanitize_filename(title, max_length=80)
        folder_name = f"{video_id}-{safe_title}"  # 🔥 关键改动：videoId 前缀
        video_dir = os.path.join(category_dir, folder_name)
        os.makedirs(video_dir, exist_ok=True)
        
        # 4. 定义文件路径（videoId作为文件名）
        video_file = os.path.join(video_dir, f"{video_id}.mp4")
        subtitle_file = os.path.join(video_dir, f"{video_id}.en.vtt")
        metadata_file = os.path.join(video_dir, "metadata.json")
        
        # 显示目录结构信息
        print(f"📁 分类: {category}")
        print(f"📁 视频文件夹: {folder_name}")
        print(f"📁 完整路径: {video_dir}")
        
        # 🔥 防重策略：检查视频文件是否已存在
        if os.path.exists(video_file):
            logger.info(f"[Download Agent] ✅ 视频文件已存在，跳过下载: {video_id}")
            print(f"✅ 视频文件已存在，跳过下载")
            print(f"   视频文件: {video_file}")
            print(f"   文件大小: {os.path.getsize(video_file) / 1024 / 1024:.2f} MB")
            
            # 检查字幕文件（可能需要重新下载）
            actual_subtitle_file = None
            if os.path.exists(subtitle_file):
                actual_subtitle_file = subtitle_file
                print(f"   字幕文件: {subtitle_file}")
            else:
                print(f"⚠️  字幕文件不存在（可以单独下载）")
            
            # 🔥 即使视频存在，也确保 metadata.json 存在
            if not os.path.exists(metadata_file):
                print(f"📝 创建元数据文件...")
                self._save_metadata(metadata_file, video_info, video_file, actual_subtitle_file, category, video_dir)
            
            return (video_file, actual_subtitle_file)
        
        # 🔥 获取虚拟环境中的 yt-dlp 路径
        import sys
        venv_bin = os.path.dirname(sys.executable)
        yt_dlp_cmd = os.path.join(venv_bin, 'yt-dlp')
        if not os.path.exists(yt_dlp_cmd):
            yt_dlp_cmd = 'yt-dlp'  # fallback到系统PATH
        
        # 构建yt-dlp命令
        cmd = [
            yt_dlp_cmd,
            # 🔥 视频格式：最佳质量（不限制容器格式，自动合并）
            # bestvideo+bestaudio: 分别下载最佳视频和音频流，然后合并
            # best: 如果合并失败，下载预合并的最佳格式
            "-f", "bestvideo+bestaudio/best",
            # 🔥 合并输出为mp4（更通用）
            "--merge-output-format", "mp4",
            # 字幕：英文（优先人工字幕，其次自动生成）
            "--write-sub",
            "--write-auto-sub",
            "--sub-lang", "en",
            "--sub-format", "vtt",
            # 输出文件名（输出到视频专属文件夹）
            "-o", f"{video_dir}/{video_id}.%(ext)s",
            # 视频URL
            f"https://www.youtube.com/watch?v={video_id}",
            # 其他选项
            "--no-playlist",  # 不下载播放列表
            "--no-warnings",  # 不显示警告
            "--progress",     # 显示进度
            # 规避YouTube反爬虫
            "--user-agent", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "--referer", "https://www.youtube.com/",
            # 🔥 注意：不要使用 --extractor-args youtube:player_client=android
            # 因为 Android 客户端不支持 cookies，会导致下载失败
            # 我们已经有了有效的 Playwright cookies，直接用默认客户端即可
        ]
        
        # 🔥 使用 Playwright cookies（已验证有效）
        if hasattr(self, 'cookies_file') and self.cookies_file and os.path.exists(self.cookies_file):
            cmd.extend(["--cookies", self.cookies_file])
            logger.info(f"[Download Agent] ✅ 使用 Playwright cookies: {self.cookies_file}")
            print(f"🍪 使用 Playwright cookies: {self.cookies_file}")
        else:
            logger.warning(f"[Download Agent] ⚠️  未找到 cookies 文件: {self.cookies_file}")
            print(f"⚠️  未找到 cookies 文件，可能触发 bot 检测")
            print(f"💡 建议：运行 python refresh_cookies.py 刷新 cookies")
        
        logger.info(f"[Download Agent] 执行命令: {' '.join(cmd)}")
        print(f"\n⬇️  开始下载...")
        # 🔥 显示实际执行的命令（简化版，隐藏过长的参数）
        format_arg = cmd[cmd.index("-f") + 1] if "-f" in cmd else "默认"
        print(f"📝 格式: {format_arg}")
        print(f"📝 实际命令: {' '.join(cmd[:6])}... (共{len(cmd)}个参数)")
        
        # 执行下载（不捕获输出，直接显示进度）
        try:
            result = subprocess.run(
                cmd,
                text=True,
                timeout=600  # 10分钟超时
            )
            
            if result.returncode != 0:
                error_msg = f"yt-dlp执行失败 (返回码: {result.returncode})"
                logger.error(f"[Download Agent] {error_msg}")
                raise Exception(error_msg)
                
        except subprocess.TimeoutExpired:
            error_msg = "下载超时（10分钟）"
            logger.error(f"[Download Agent] {error_msg}")
            raise Exception(error_msg)
        except Exception as e:
            error_msg = f"下载异常: {str(e)}"
            logger.error(f"[Download Agent] {error_msg}")
            raise Exception(error_msg)
        
        # 验证视频文件是否存在
        if not os.path.exists(video_file):
            raise Exception(f"视频文件未生成: {video_file}")
        
        # 🔥 视频下载成功
        print(f"\n✅ 视频下载完成: {video_file}")
        print(f"   文件大小: {os.path.getsize(video_file) / 1024 / 1024:.2f} MB")
        
        # 检查字幕文件（可能不存在）
        # yt-dlp 可能生成多种字幕文件名，尝试所有可能的
        possible_subtitle_files = [
            subtitle_file,  # video_id.en.vtt
            os.path.join(video_dir, f"{video_id}.en-US.vtt"),
            os.path.join(video_dir, f"{video_id}.en.en.vtt"),
            os.path.join(video_dir, f"{video_id}.vtt"),
        ]
        
        actual_subtitle_file = None
        for sub_file in possible_subtitle_files:
            if os.path.exists(sub_file):
                actual_subtitle_file = sub_file
                break
        
        if actual_subtitle_file:
            logger.info(f"[Download Agent] ✅ 字幕文件已下载: {actual_subtitle_file}")
            print(f"✅ 字幕下载完成: {actual_subtitle_file}")
            print(f"   文件大小: {os.path.getsize(actual_subtitle_file)} bytes")
        else:
            logger.warning(f"[Download Agent] ⚠️  未找到字幕文件")
            print(f"⚠️  未找到字幕文件，尝试过的路径:")
            for sub_file in possible_subtitle_files:
                print(f"   - {sub_file}")
            print(f"💡 将使用Whisper转录")
        
        # 🔥 创建元数据文件
        self._save_metadata(metadata_file, video_info, video_file, actual_subtitle_file, category, video_dir)
        print(f"📝 元数据已保存: {metadata_file}")
        
        return (video_file, actual_subtitle_file)
    
    def get_video_info(self, video_id: str) -> Dict[str, Any]:
        """
        获取视频信息（不下载）
        
        Args:
            video_id: YouTube视频ID
            
        Returns:
            视频信息字典
        """
        cmd = [
            "yt-dlp",
            "--dump-json",
            f"https://www.youtube.com/watch?v={video_id}"
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            raise Exception(f"获取视频信息失败: {result.stderr}")
        
        import json
        return json.loads(result.stdout)


def download_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Download Agent的同步包装函数
    
    用于LangGraph节点
    """
    import asyncio
    import yaml
    
    # 🔍 调试：打印state信息
    print(f"\n" + "="*80)
    print(f"🔥🔥🔥 [VERSION CHECK] 这是最新版本的 download_agent! 🔥🔥🔥")
    print(f"="*80)
    print(f"[Download Agent Wrapper] ========== 开始执行 ==========")
    print(f"[Download Agent Wrapper] selected_videos数量: {len(state.get('selected_videos', []))}")
    print(f"[Download Agent Wrapper] state中的cookies_file: {state.get('cookies_file', 'None')}")
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    output_dir = config.get("output_dirs", {}).get("downloads", "./downloads")
    
    # 🔥 从state中获取cookies_file
    cookies_file = state.get("cookies_file", "./downloads/youtube_cookies.txt")
    
    # 创建Agent并执行
    agent = DownloadAgent(output_dir=output_dir)
    
    # 🔥 设置cookies_file到agent实例
    agent.cookies_file = cookies_file
    print(f"[Download Agent Wrapper] 设置agent.cookies_file = {cookies_file}")
    print(f"[Download Agent Wrapper] cookies文件存在: {os.path.exists(cookies_file) if cookies_file else False}")
    
    # 运行异步方法
    # 使用nest_asyncio允许嵌套event loop（兼容LangGraph环境）
    import nest_asyncio
    nest_asyncio.apply()
    
    result = asyncio.run(agent.execute(state))
    
    # 🔍 调试：打印结果
    print(f"\n[Download Agent Wrapper] ========== 执行完成 ==========")
    print(f"[Download Agent Wrapper] 处理后selected_videos数量: {len(result.get('selected_videos', []))}")
    for i, v in enumerate(result.get('selected_videos', []), 1):
        print(f"  {i}. video_file: {v.get('video_file', 'None')}")
        print(f"     subtitle_file: {v.get('subtitle_file', 'None')}")
    
    return result
