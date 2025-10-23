#!/usr/bin/env python3
"""
配置加载工具
从 config.yaml 加载配置
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any


def load_config(config_path: str = "config/config.yaml") -> Dict[str, Any]:
    """
    加载配置文件
    
    Args:
        config_path: 配置文件路径，默认为 config/config.yaml
        
    Returns:
        配置字典
        
    Raises:
        FileNotFoundError: 配置文件不存在
        yaml.YAMLError: 配置文件格式错误
    """
    # 获取项目根目录
    if not os.path.isabs(config_path):
        # 如果是相对路径，从当前工作目录或脚本所在目录查找
        if os.path.exists(config_path):
            full_path = config_path
        else:
            # 尝试从项目根目录查找
            script_dir = Path(__file__).parent.parent
            full_path = script_dir / config_path
    else:
        full_path = config_path
    
    # 检查文件是否存在
    if not os.path.exists(full_path):
        raise FileNotFoundError(
            f"配置文件不存在: {full_path}\n"
            f"请确保 config/config.yaml 文件存在，或从 config.yaml.example 复制"
        )
    
    # 加载YAML配置
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            raw_config = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"配置文件格式错误: {e}")
    
    # 扁平化配置（将嵌套的配置项提取到顶层）
    config = {}
    
    # 复制顶层配置
    for key, value in raw_config.items():
        if not isinstance(value, dict):
            config[key] = value
    
    # 扁平化 search_config
    if 'search_config' in raw_config:
        for key, value in raw_config['search_config'].items():
            config[key] = value
    
    # 扁平化 processing_config
    if 'processing_config' in raw_config:
        for key, value in raw_config['processing_config'].items():
            config[key] = value
    
    # 扁平化 output_dirs
    if 'output_dirs' in raw_config:
        config['download_dir'] = raw_config['output_dirs'].get('downloads', './downloads')
        config['edited_dir'] = raw_config['output_dirs'].get('edited', './edited')
        config['thumbnails_dir'] = raw_config['output_dirs'].get('thumbnails', './thumbnails')
    
    # 扁平化 whisper
    if 'whisper' in raw_config:
        config['whisper_model'] = raw_config['whisper'].get('model', 'base')
        config['whisper_device'] = raw_config['whisper'].get('device', 'cpu')
    
    # 扁平化 platform_specific
    if 'platform_specific' in raw_config:
        config['platform_specific'] = raw_config['platform_specific']
    
    # 验证必需的配置项
    required_keys = ['youtube_api_key', 'deepseek_api_key', 'keywords']
    missing_keys = [key for key in required_keys if key not in config]
    
    if missing_keys:
        raise ValueError(
            f"配置文件缺少必需项: {', '.join(missing_keys)}\n"
            f"请检查 {full_path}"
        )
    
    # 设置默认值
    config.setdefault('top_n', 10)
    config.setdefault('max_search_results', 200)
    config.setdefault('page_size', 50)
    config.setdefault('min_views', 500)
    config.setdefault('max_duration', 600)
    config.setdefault('download_dir', './downloads')
    config.setdefault('video_quality', 'best')
    config.setdefault('deepseek_model', 'deepseek-chat')
    config.setdefault('deepseek_api_base', raw_config.get('deepseek_base_url', 'https://api.deepseek.com/v1'))
    config.setdefault('whisper_model', 'base')
    config.setdefault('whisper_device', 'cpu')
    
    # 🔥 Cookie Manager 配置
    config.setdefault('cookies_file', './downloads/youtube_cookies.txt')
    config.setdefault('browser_user_data_dir', './browser_data')
    config.setdefault('cookie_implementation', 'persistent_context')
    
    return config


def save_config(config: Dict[str, Any], config_path: str = "config/config.yaml") -> None:
    """
    保存配置到文件
    
    Args:
        config: 配置字典
        config_path: 配置文件路径
    """
    # 获取完整路径
    if not os.path.isabs(config_path):
        script_dir = Path(__file__).parent.parent
        full_path = script_dir / config_path
    else:
        full_path = config_path
    
    # 确保目录存在
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    
    # 保存YAML
    with open(full_path, 'w', encoding='utf-8') as f:
        yaml.safe_dump(config, f, allow_unicode=True, default_flow_style=False)


def get_config_value(key: str, default: Any = None, config_path: str = "config/config.yaml") -> Any:
    """
    获取单个配置值
    
    Args:
        key: 配置键名
        default: 默认值
        config_path: 配置文件路径
        
    Returns:
        配置值
    """
    try:
        config = load_config(config_path)
        return config.get(key, default)
    except Exception:
        return default


if __name__ == "__main__":
    # 测试配置加载
    try:
        config = load_config()
        print("✅ 配置加载成功")
        print(f"YouTube API Key: {config['youtube_api_key'][:10]}...")
        print(f"DeepSeek API Key: {config['deepseek_api_key'][:10]}...")
        print(f"关键词: {config['keywords']}")
        print(f"top_n: {config['top_n']}")
        print(f"max_search_results: {config['max_search_results']}")
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")

