#!/bin/bash
# 启动Streamlit前端界面

# 检查依赖
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python3.10+"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境并安装依赖
source venv/bin/activate
pip install -r requirements.txt

# 复制环境变量模板（如果不存在）
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "请编辑 .env 文件配置您的API密钥和参数"
fi

# 启动Streamlit界面（使用完整的app.py）
echo "启动Streamlit前端界面..."
streamlit run app.py --server.port=8501