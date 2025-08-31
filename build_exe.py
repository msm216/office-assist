import os
import subprocess
import sys
import argparse

def install_pyinstaller():
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "show", "pyinstaller"])
    except subprocess.CalledProcessError:
        print("PyInstaller 未安装，正在自动安装...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("PyInstaller 安装完成！")

def build_exe(target_path, output_dir, onefile=True):
    """
    将目标脚本或文件夹打包为 .exe 文件
    :param target_path: 目标脚本或文件夹路径
    :param output_dir: 输出目录
    :param onefile: 是否打包为单文件
    """
    if not os.path.exists(target_path):
        raise FileNotFoundError(f"目标路径不存在: {target_path}")
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # 构建 PyInstaller 命令
    cmd = [
        "pyinstaller",
        "--onefile" if onefile else "--onedir",
        "--distpath", output_dir,
        "--workpath", os.path.join(output_dir, "build"),
        "--specpath", os.path.join(output_dir, "spec"),
        "--noconfirm",
        target_path
    ]
    
    print(f"正在打包: {target_path} -> {output_dir}")
    subprocess.run(cmd, check=True)
    print(f"打包完成！输出目录: {output_dir}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="将 Python 脚本或文件夹打包为 .exe 文件")
    parser.add_argument("--target", required=True, help="目标脚本或文件夹路径")
    parser.add_argument("--output", default="./dist", help="输出目录（默认: ./dist)")
    parser.add_argument("--onefile", action="store_true", help="打包为单文件（默认: True)")
    parser.add_argument("--onedir", action="store_true", help="打包为文件夹形式")
    
    args = parser.parse_args()
    
    # 安装 PyInstaller
    install_pyinstaller()
    
    # 确定打包模式
    onefile = args.onefile if not args.onedir else False
    
    # 执行打包
    build_exe(args.target, args.output, onefile=onefile)