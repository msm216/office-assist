import os
import sys
import shutil
import logging
from datetime import datetime
import concurrent.futures
from threading import Lock

# 配置项
CONFIG = {
    "log_file": "photo_organizer.log",
    "cache_dir": "cache"
}

# 初始化日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(CONFIG["log_file"], encoding="utf-8"),
        logging.StreamHandler(stream=open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1))
    ]
)
logger = logging.getLogger(__name__)

def validate_path(path: str, is_dir: bool = True) -> bool:
    """验证路径是否存在且可访问"""
    try:
        if is_dir:
            return os.path.isdir(path)
        return os.path.isfile(path)
    except Exception as e:
        logger.error(f"Path validation failed: {e}")
        return False

# 线程锁，用于保护计数器
counter_lock = Lock()

def process_file(filename: str, source_dir: str, target_dir: str, cache_dir: str, success_count: list, skip_count: list, failed_count: list) -> None:
    """处理单个文件的复制任务"""
    # 跳过 desktop.ini 文件
    if filename.lower() == "desktop.ini":
        return
        
    source_file = os.path.join(source_dir, filename)
    if not validate_path(source_file, is_dir=False):
        logger.warning(f"Skipping invalid file: {filename}")
        with counter_lock:
            failed_count[0] += 1
        return

    # 获取文件修改时间
    file_stat = os.stat(source_file)
    mod_time = datetime.fromtimestamp(file_stat.st_mtime)
    year = mod_time.strftime("%Y")
    month = mod_time.strftime("%m")

    # 创建目标子目录（按年和月）
    dest_subdir = os.path.join(target_dir, year, month)
    os.makedirs(dest_subdir, exist_ok=True)

    # 检查目标文件是否已存在
    dest_file = os.path.join(dest_subdir, filename)
    if os.path.exists(dest_file):
        logger.warning(f"Skipping existing file: {filename}")
        with counter_lock:
            skip_count[0] += 1
        # 将跳过文件移动到 cache 目录
        cache_file = os.path.join(cache_dir, filename)
        shutil.copy2(source_file, cache_file)
        return

    # 复制文件到目标目录
    try:
        shutil.copy2(source_file, dest_file)
        logger.info(f"Copied: {filename} to {dest_subdir}")
        with counter_lock:
            success_count[0] += 1
    except Exception as e:
        logger.error(f"Failed to copy {filename}: {e}")
        with counter_lock:
            failed_count[0] += 1

def copy_files(source_dir: str, target_dir: str) -> None:
    """从源目录复制文件到目标目录，并按年和月分组"""
    logger.info(f"Task started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 检查目标目录是否存在
    if not validate_path(target_dir):
        logger.error("Target directory not available.")
        return

    # 创建 cache 目录
    cache_dir = os.path.join(target_dir, CONFIG["cache_dir"])
    os.makedirs(cache_dir, exist_ok=True)

    # 初始化统计计数器（使用列表以支持线程安全修改）
    success_count = [0]
    skip_count = [0]
    failed_count = [0]

    # 使用线程池处理文件
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = []
        for filename in os.listdir(source_dir):
            futures.append(
                executor.submit(
                    process_file,
                    filename,
                    source_dir,
                    target_dir,
                    cache_dir,
                    success_count,
                    skip_count,
                    failed_count
                )
            )
        # 等待所有任务完成
        concurrent.futures.wait(futures)

    # 检查并删除空的 cache 目录
    if os.path.exists(cache_dir) and not os.listdir(cache_dir):
        os.rmdir(cache_dir)
        logger.info("Cache directory deleted as it is empty.")

    # 输出统计结果
    logger.info(f"Task completed. Success: {success_count[0]}, Skipped: {skip_count[0]}, Failed: {failed_count[0]}")

if __name__ == "__main__":
    # 写死的源目录和目标目录路径
    #source_dir = r"C:\\Users\\msm21\\Pictures\\iCloud Photos\\iCloud_local"
    source_dir = r"C:\\Users\\msm21\\Pictures\\iCloud Photos\\Photos"
    #target_dir = r"O:\\target_dir"
    target_dir = r"O:\\08_照片存档"
    copy_files(source_dir, target_dir)