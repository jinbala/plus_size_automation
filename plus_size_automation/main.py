#!/usr/bin/env python3
"""
大码女装电商全流程自动化效率系统 - 一键启动入口

这个文件可以同时启动FastAPI后端和Streamlit前端，
也可以单独启动其中一个服务。

使用方法：
1. 直接运行：python main.py （启动完整系统）
2. 启动后端：python main.py --backend-only
3. 启动前端：python main.py --frontend-only
"""

import os
import sys
import subprocess
import signal
import time
from threading import Thread
import argparse

def check_python_version():
    """检查Python版本是否符合要求"""
    if sys.version_info < (3, 10):
        print("❌ 错误：需要Python 3.10或更高版本")
        print(f"   当前版本：{sys.version}")
        print("   请先安装Python 3.10+")
        sys.exit(1)
    else:
        print(f"✅ Python版本检查通过：{sys.version}")

def create_virtual_environment():
    """创建虚拟环境"""
    if not os.path.exists("venv"):
        print("🔄 正在创建虚拟环境...")
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
        print("✅ 虚拟环境创建成功")

def install_dependencies():
    """安装依赖包"""
    print("🔄 正在安装依赖包...")
    pip_path = os.path.join("venv", "bin", "pip") if os.name != "nt" else os.path.join("venv", "Scripts", "pip.exe")
    subprocess.run([pip_path, "install", "-r", "requirements.txt"], check=True)
    print("✅ 依赖包安装成功")

def setup_environment():
    """设置环境变量文件"""
    if not os.path.exists(".env"):
        print("🔄 正在创建环境配置文件...")
        subprocess.run(["cp", ".env.example", ".env"] if os.name != "nt" else ["copy", ".env.example", ".env"], shell=True)
        print("✅ 环境配置文件创建成功，请编辑 .env 文件配置您的API密钥")

def start_backend():
    """启动FastAPI后端"""
    print("🚀 正在启动FastAPI后端服务...")
    python_path = os.path.join("venv", "bin", "python") if os.name != "nt" else os.path.join("venv", "Scripts", "python.exe")
    cmd = [python_path, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
    
    if os.name == "nt":  # Windows
        backend_process = subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    else:  # Unix/Linux/Mac
        backend_process = subprocess.Popen(cmd, preexec_fn=os.setsid)
    
    print("✅ FastAPI后端服务已启动")
    print("   访问地址：http://localhost:8000")
    return backend_process

def start_frontend():
    """启动Streamlit前端"""
    print("🚀 正在启动Streamlit前端界面...")
    python_path = os.path.join("venv", "bin", "python") if os.name != "nt" else os.path.join("venv", "Scripts", "python.exe")
    cmd = [python_path, "-m", "streamlit", "run", "app.py", "--server.port=8501"]
    
    if os.name == "nt":  # Windows
        frontend_process = subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    else:  # Unix/Linux/Mac
        frontend_process = subprocess.Popen(cmd, preexec_fn=os.setsid)
    
    print("✅ Streamlit前端界面已启动")
    print("   访问地址：http://localhost:8501")
    return frontend_process

def signal_handler(signum, frame):
    """处理中断信号"""
    print("\n⚠️  正在关闭系统...")
    sys.exit(0)

def main():
    """主函数"""
    # 设置信号处理器
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="大码女装电商全流程自动化效率系统")
    parser.add_argument("--backend-only", action="store_true", help="仅启动后端服务")
    parser.add_argument("--frontend-only", action="store_true", help="仅启动前端服务")
    args = parser.parse_args()
    
    print("🎯 大码女装电商全流程自动化效率系统")
    print("=" * 50)
    
    # 检查Python版本
    check_python_version()
    
    # 创建虚拟环境
    create_virtual_environment()
    
    # 安装依赖
    install_dependencies()
    
    # 设置环境变量
    setup_environment()
    
    processes = []
    
    try:
        if args.backend_only:
            # 仅启动后端
            backend_proc = start_backend()
            processes.append(backend_proc)
            
        elif args.frontend_only:
            # 仅启动前端
            frontend_proc = start_frontend()
            processes.append(frontend_proc)
            
        else:
            # 启动完整系统
            print("🔄 正在启动完整系统...")
            backend_proc = start_backend()
            time.sleep(3)  # 等待后端启动完成
            frontend_proc = start_frontend()
            processes.extend([backend_proc, frontend_proc])
            
            print("\n🎉 系统启动完成！")
            print("   FastAPI后端：http://localhost:8000")
            print("   Streamlit前端：http://localhost:8501")
            print("\n💡 使用提示：")
            print("   - 在Streamlit界面中配置飞书和即梦AI的API密钥")
            print("   - 配置完成后即可开始使用所有功能")
            print("   - 按 Ctrl+C 停止系统")
        
        # 等待所有进程结束
        for proc in processes:
            proc.wait()
            
    except KeyboardInterrupt:
        print("\n⚠️  用户中断，正在关闭系统...")
    except Exception as e:
        print(f"❌ 系统启动失败：{e}")
        sys.exit(1)
    finally:
        # 清理进程
        for proc in processes:
            if os.name == "nt":  # Windows
                proc.terminate()
            else:  # Unix/Linux/Mac
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            proc.wait()
        print("✅ 系统已完全关闭")

if __name__ == "__main__":
    main()