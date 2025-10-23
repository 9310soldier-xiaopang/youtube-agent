"""
YouTube Crawler Agent - YouTube视频元数据获取Agent

使用YouTube Data API v3获取视频元数据
支持:
1. 按关键词搜索高访问量视频
2. 按频道搜索视频
3. 按观看量、时长、发布时间筛选
"""

from typing import Dict, Any, List
from googleapiclient.discovery import build
from datetime import datetime, timedelta
import isodate
import logging

logger = logging.getLogger(__name__)


class YouTubeCrawlerAgent:
    """YouTube视频元数据获取Agent"""
    
    def __init__(self, api_key: str):
        """
        初始化YouTube Data API客户端
        
        Args:
            api_key: YouTube Data API密钥
        """
        self.youtube = build('youtube', 'v3', developerKey=api_key)
        logger.info("[YouTube Crawler] YouTube Data API客户端初始化成功")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行视频搜索
        
        根据Orchestrator规划的策略选择不同的搜索方法
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态（包含video_list）
        """
        logger.info("[YouTube Crawler] 开始搜索视频...")
        
        # 确保必需的字段存在
        if "logs" not in state:
            state["logs"] = []
        if "error_messages" not in state:
            state["error_messages"] = []
        
        search_strategy = state.get("search_strategy")
        
        try:
            if search_strategy == "by_channel":
                # 频道搜索
                videos = await self.search_by_channel(
                    channel_name=state.get("target_channel", ""),
                    top_n=state.get("top_n", 50)
                )
            else:
                # 关键词搜索
                videos = await self.search_trending_videos(
                    keywords=state.get("search_keywords", []),
                    top_n=state.get("top_n", 50),
                    max_search_results=state.get("max_search_results", 150),
                    page_size=state.get("page_size", 50),
                    time_range=state.get("time_range", "week"),
                    min_views=state.get("min_views", 10000)
                )
            
            state["video_list"] = videos
            state["logs"].append(f"[YouTube Crawler] 找到 {len(videos)} 个符合条件的视频")
            logger.info(f"[YouTube Crawler] 搜索完成，找到{len(videos)}个视频")
            
        except Exception as e:
            error_msg = f"[YouTube Crawler] 搜索失败: {str(e)}"
            state["logs"].append(error_msg)
            if "error_messages" not in state:
                state["error_messages"] = []
            state["error_messages"].append(error_msg)
            logger.error(error_msg)
            state["video_list"] = []
        
        return state
    
    async def search_trending_videos(
        self,
        keywords: List[str],
        top_n: int,
        max_search_results: int,
        page_size: int,
        time_range: str,
        min_views: int
    ) -> List[Dict[str, Any]]:
        """
        按关键词搜索高访问量视频（支持分页）
        
        Args:
            keywords: 搜索关键词列表
            top_n: 最终筛选后的目标数量
            max_search_results: 第一阶段搜索的最大数量（筛选前）
            page_size: 每页获取数量（最大50）
            time_range: 时间范围 ("today", "week", "month")
            min_views: 最低观看量
            
        Returns:
            视频列表（已筛选）
        """
        published_after = self._get_time_range(time_range)
        query = " ".join(keywords)
        
        logger.info(f"[YouTube Crawler] 关键词搜索: {query}")
        logger.info(f"[YouTube Crawler] 目标: 获取 {max_search_results} 个视频，筛选后保留 {top_n} 个")
        print(f"\n[YouTube Crawler] 搜索配置:")
        print(f"  关键词: {query}")
        print(f"  第一阶段上限: {max_search_results} 个（用于筛选）")
        print(f"  筛选后目标: {top_n} 个")
        print(f"  每页数量: {page_size} 个")
        print(f"  时间范围: {published_after}")
        
        # 🔄 分页获取视频ID
        all_video_ids = []
        next_page_token = None
        page_num = 0
        
        while len(all_video_ids) < max_search_results:
            page_num += 1
            remaining = max_search_results - len(all_video_ids)
            current_page_size = min(page_size, remaining, 50)  # YouTube限制最大50
            
            # 📋 构建API请求参数
            api_params = {
                "part": "snippet",
                "q": query,
                "order": "viewCount",
                "type": "video",
                "maxResults": current_page_size,
                "publishedAfter": published_after,
                "relevanceLanguage": "en"
            }
            
            if next_page_token:
                api_params["pageToken"] = next_page_token
            
            # 📋 记录API请求
            logger.info(f"[YouTube API] 🔵 第{page_num}页 search().list(): maxResults={current_page_size}")
            print(f"\n[YouTube API] 🔵 第{page_num}页 - search().list():")
            print(f"  本页获取: {current_page_size} 个")
            print(f"  已获取: {len(all_video_ids)} 个")
            if next_page_token:
                print(f"  pageToken: {next_page_token[:10]}...")
            
            # 调用API
            request = self.youtube.search().list(**api_params)
            response = request.execute()
            
            # 提取视频ID
            page_video_ids = [item['id']['videoId'] for item in response.get('items', [])]
            all_video_ids.extend(page_video_ids)
            
            logger.info(f"[YouTube API] 🟢 第{page_num}页: +{len(page_video_ids)} 个ID (总计: {len(all_video_ids)})")
            print(f"[YouTube API] 🟢 第{page_num}页: +{len(page_video_ids)} 个ID (总计: {len(all_video_ids)})")
            
            # 检查是否还有下一页
            next_page_token = response.get('nextPageToken')
            if not next_page_token:
                logger.info(f"[YouTube API] ✅ 已到达最后一页，共获取 {len(all_video_ids)} 个视频ID")
                print(f"[YouTube API] ✅ 已到达最后一页")
                break
            
            # 如果已经获取足够的视频，停止分页
            if len(all_video_ids) >= max_search_results:
                logger.info(f"[YouTube API] ✅ 已达到上限 {max_search_results}，停止分页")
                print(f"[YouTube API] ✅ 已达到搜索上限 {max_search_results} 个")
                break
        
        # 截取到目标数量
        all_video_ids = all_video_ids[:max_search_results]
        logger.info(f"[YouTube API] ✅ 分页完成: 共获取 {len(all_video_ids)} 个视频ID")
        print(f"\n[YouTube API] ✅ 分页完成: 共获取 {len(all_video_ids)} 个视频ID")
        
        if not all_video_ids:
            logger.warning("[YouTube Crawler] 未找到任何视频")
            return []
        
        # 获取视频详细信息（分批调用）
        videos = await self._get_video_details(all_video_ids, batch_size=page_size)
        
        # 📋 按最低观看量筛选
        original_count = len(videos)
        print(f"\n[筛选] 开始筛选，最低观看量要求: {min_views:,}")
        videos = [v for v in videos if v['view_count'] >= min_views]  # 使用统一字段名
        filtered_count = len(videos)
        
        logger.info(f"[YouTube Crawler] 筛选: {original_count} → {filtered_count} 个视频（min_views>={min_views}）")
        print(f"[筛选] 结果: {original_count} 个 → {filtered_count} 个（过滤了 {original_count - filtered_count} 个）")
        
        # 返回筛选后的前top_n个
        final_videos = videos[:top_n]
        logger.info(f"[YouTube Crawler] 最终返回: {len(final_videos)} 个视频")
        print(f"\n[YouTube Crawler] ✅ 最终返回: {len(final_videos)} 个视频")
        
        return final_videos
    
    async def search_by_channel(
        self,
        channel_name: str,
        top_n: int
    ) -> List[Dict[str, Any]]:
        """
        按频道名搜索视频
        
        Args:
            channel_name: 频道名或关键人物
            top_n: 获取视频数量
            
        Returns:
            视频列表
        """
        logger.info(f"[YouTube Crawler] 频道搜索: {channel_name}")
        
        # 第一步：搜索频道
        channel_request = self.youtube.search().list(
            part="snippet",
            q=channel_name,
            type="channel",
            maxResults=1
        )
        channel_response = channel_request.execute()
        
        if not channel_response.get('items'):
            logger.warning(f"[YouTube Crawler] 未找到频道: {channel_name}")
            return []
        
        channel_id = channel_response['items'][0]['id']['channelId']
        logger.info(f"[YouTube Crawler] 找到频道ID: {channel_id}")
        
        # 第二步：获取频道视频
        video_request = self.youtube.search().list(
            part="snippet",
            channelId=channel_id,
            order="viewCount",
            type="video",
            maxResults=min(top_n, 50)
        )
        response = video_request.execute()
        
        video_ids = [item['id']['videoId'] for item in response.get('items', [])]
        
        if not video_ids:
            logger.warning(f"[YouTube Crawler] 频道{channel_name}没有视频")
            return []
        
        # 获取视频详细信息
        videos = await self._get_video_details(video_ids)
        
        return videos[:top_n]
    
    async def _get_video_details(self, video_ids: List[str], batch_size: int = 50) -> List[Dict[str, Any]]:
        """
        批量获取视频详细信息（分批调用，避免URL过长）
        
        Args:
            video_ids: 视频ID列表
            batch_size: 每批处理的数量（默认50，YouTube API推荐上限）
            
        Returns:
            视频详细信息列表
        """
        logger.info(f"[YouTube API] 🔵 获取视频详情: 共 {len(video_ids)} 个ID，每批 {batch_size} 个")
        print(f"\n[YouTube API] 🔵 获取视频详情:")
        print(f"  总ID数量: {len(video_ids)}")
        print(f"  批次大小: {batch_size}")
        
        all_videos = []
        total_batches = (len(video_ids) + batch_size - 1) // batch_size
        
        # 🔄 分批获取
        for i in range(0, len(video_ids), batch_size):
            batch_ids = video_ids[i:i + batch_size]
            batch_num = i // batch_size + 1
            
            logger.info(f"[YouTube API] 🔵 第{batch_num}/{total_batches}批: {len(batch_ids)} 个ID")
            print(f"\n  第{batch_num}/{total_batches}批: {len(batch_ids)} 个ID")
            
            # 调用API
            request = self.youtube.videos().list(
                part="snippet,contentDetails,statistics",
                id=",".join(batch_ids)
            )
            response = request.execute()
            
            # 解析本批次的视频
            items = response.get('items', [])
            logger.info(f"[YouTube API] 🟢 第{batch_num}批响应: {len(items)} 个视频")
            print(f"  第{batch_num}批响应: {len(items)} 个视频")
            
            for item in items:
                video_info = {
                    "video_id": item['id'],
                    "title": item['snippet']['title'],
                    "channel_title": item['snippet']['channelTitle'],  # 统一用下划线
                    "description": item['snippet']['description'],
                    "duration": self._parse_duration(item['contentDetails']['duration']),
                    "view_count": int(item['statistics'].get('viewCount', 0)),  # 统一用下划线
                    "like_count": int(item['statistics'].get('likeCount', 0)),  # 统一用下划线
                    "comment_count": int(item['statistics'].get('commentCount', 0)),  # 统一用下划线
                    "thumbnail": item['snippet']['thumbnails']['high']['url'],
                    "published_at": item['snippet']['publishedAt'],
                    "url": f"https://www.youtube.com/watch?v={item['id']}"
                }
                all_videos.append(video_info)
        
        logger.info(f"[YouTube API] ✅ 视频详情获取完成: {len(all_videos)} 个")
        print(f"\n[YouTube API] ✅ 详情获取完成: {len(all_videos)} 个视频")
        
        # 📋 只在视频数量较少时显示详细信息
        if len(all_videos) <= 10:
            for i, video_info in enumerate(all_videos, 1):
                print(f"\n  视频 {i}/{len(all_videos)}:")
                print(f"    ID: {video_info['video_id']}")
                print(f"    标题: {video_info['title'][:60]}")
                print(f"    时长: {video_info['duration']}秒 ({video_info['duration']//60}:{video_info['duration']%60:02d})")
                print(f"    观看: {video_info['view_count']:,}")
                print(f"    URL: {video_info['url']}")
        else:
            # 只显示前3个作为示例
            print(f"\n  示例视频（前3个）:")
            for i, video_info in enumerate(all_videos[:3], 1):
                print(f"    {i}. {video_info['title'][:60]} | 观看: {video_info['view_count']:,}")
        
        return all_videos
    
    def _get_time_range(self, time_range: str) -> str:
        """
        计算时间范围
        
        Args:
            time_range: 时间范围字符串
            
        Returns:
            ISO 8601格式的时间字符串
        """
        now = datetime.utcnow()
        
        if time_range == "today":
            delta = timedelta(days=1)
        elif time_range == "week":
            delta = timedelta(weeks=1)
        elif time_range == "month":
            delta = timedelta(days=30)
        else:
            delta = timedelta(weeks=1)
        
        published_after = (now - delta).isoformat() + "Z"
        return published_after
    
    def _parse_duration(self, duration_str: str) -> int:
        """
        解析ISO 8601时长格式
        
        Args:
            duration_str: ISO 8601格式的时长（如 "PT15M30S"）
            
        Returns:
            时长（秒）
        """
        duration = isodate.parse_duration(duration_str)
        return int(duration.total_seconds())


def youtube_crawler_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    YouTube Crawler Agent的同步包装函数
    
    用于LangGraph节点
    """
    import asyncio
    import yaml
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    api_key = config.get("youtube_api_key")
    
    if not api_key or api_key == "YOUR_YOUTUBE_API_KEY":
        error_msg = "[YouTube Crawler] 错误: 请在config.yaml中配置youtube_api_key"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        if "error_messages" not in state:
            state["error_messages"] = []
        state["error_messages"].append(error_msg)
        state["video_list"] = []
        return state
    
    # 创建Agent并执行
    agent = YouTubeCrawlerAgent(api_key=api_key)
    
    # 运行异步方法
    # 使用nest_asyncio允许嵌套event loop（兼容LangGraph环境）
    import nest_asyncio
    nest_asyncio.apply()
    
    result = asyncio.run(agent.execute(state))
    
    return result

