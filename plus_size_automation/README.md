# 👖 大码女装电商全流程自动化效率系统

**为Temu平台大码女装（裤子为主）单人运营商家量身定制的全流程自动化解决方案**

---

## 🎯 系统简介

这个系统帮助您实现**拿货对账、库存管理、财务账单、运营数据复盘、AI素材生成**的全流程自动化，完全替代手动操作，降低出错率，提升单人运营效率。

### 核心特点：
- ✅ **小白友好**：无需编程基础，一键启动，图形化界面操作
- ✅ **本地部署**：所有数据保存在本地，安全可靠
- ✅ **轻量化架构**：无需复杂服务器，普通电脑即可运行
- ✅ **飞书集成**：支持群机器人上报、多维表格同步
- ✅ **AI赋能**：内置即梦AI模特图批量生成功能

---

## 📦 系统架构

```
plus_size_automation/
├── main.py                 # 一键启动入口
├── app.py                  # Streamlit前端主文件
├── requirements.txt        # Python依赖包
├── .env.example           # 配置文件模板
├── run_api.sh             # 启动后端脚本
├── run_web.sh             # 启动前端脚本
├── app/                   # FastAPI后端核心
│   ├── main.py           # API入口
│   ├── core/             # 核心配置
│   ├── models/           # 数据库模型
│   ├── services/         # 业务逻辑服务
│   └── api/              # API路由
├── data/                  # 数据库文件目录
├── output/                # AI生成图片输出目录
├── tests/                 # 测试用例
└── docs/                  # 使用文档
    ├── 小白分步运行指南.md
    └── 常见问题排查手册.md
```

---

## 🚀 快速开始

### 1. 环境要求
- **操作系统**：Windows 10/11, Mac OS 12+, Ubuntu 20.04+
- **Python版本**：3.10 或更高版本
- **内存**：至少4GB RAM

### 2. 一键启动
```bash
# 克隆项目（如果还没有）
git clone https://your-repo-url.git plus_size_automation
cd plus_size_automation

# 一键启动完整系统
python main.py
```

### 3. 访问界面
- **Streamlit前端**：http://localhost:8501
- **FastAPI后端**：http://localhost:8000

---

## 📱 功能模块

### 1. 首页 - 核心数据看板
- 今日出货总金额
- 库存预警SKU数量  
- 本周账单总金额
- 店铺昨日核心数据

### 2. SKU管理
- 商品SKU新增/编辑
- Excel批量导入导出
- 库存预警监控
- 搜索筛选功能

### 3. 拿货上报
- 自然语言格式解析（如：237 黑蓝 1xl 1）
- JSON格式支持
- 多颜色自动拆分
- 实时库存校验

### 4. 账单管理
- 日/周账单自动生成
- 账单归档管理
- Excel导出（含明细）
- 手动生成支持

### 5. 运营数据
- 店铺数据Excel导入
- 7天流量趋势图
- 转化率分析
- 异常数据预警

### 6. AI素材
- 3套内置提示词模板
- 批量换色功能
- 统一模特/姿势/背景
- 一键下载生成图片

### 7. 系统设置
- 飞书API配置
- 即梦AI API配置
- 系统参数调整
- 可视化配置界面

---

## 🔧 配置说明

### 飞书集成配置
1. 在飞书开发者后台创建应用
2. 获取APP ID和APP SECRET
3. 配置群机器人Webhook
4. 在系统设置页面填写配置

### 即梦AI配置
1. 在即梦AI开放平台注册账号
2. 创建应用并获取API密钥
3. 在系统设置页面填写API KEY和SECRET

### 环境变量文件 (.env)
```bash
# 飞书配置
FEISHU_APP_ID=your_app_id
FEISHU_APP_SECRET=your_app_secret
FEISHU_WEBHOOK_URL=your_webhook_url
FEISHU_BITABLE_APP_TOKEN=your_bitable_token

# 即梦AI配置  
JIMENG_API_KEY=your_api_key
JIMENG_API_SECRET=your_api_secret

# 系统配置
DATABASE_URL=sqlite:///./data/plus_size.db
LOG_LEVEL=INFO
```

---

## 🧪 测试验证

运行全流程测试用例：
```bash
python tests/test_full_workflow.py
```

测试内容包括：
- 数据库连接
- SKU管理功能
- 拿货上报解析
- 库存扣减
- 账单生成
- API集成
- AI图片生成

---

## 📚 详细文档

- **[小白分步运行指南.md](docs/小白分步运行指南.md)** - 从零开始的完整安装使用教程
- **[常见问题排查手册.md](docs/常见问题排查手册.md)** - 各类问题的解决方案

---

## 💡 使用建议

### 数据安全
- 定期备份整个项目文件夹
- 不要直接编辑数据库文件
- 敏感配置信息不要泄露

### 性能优化
- AI图片生成功能较耗资源，建议空闲时使用
- 如果只需要部分功能，可以单独启动后端或前端
- 定期清理output目录中的生成图片

### 最佳实践
- 先用测试数据熟悉系统功能
- 配置完成后先小批量试用
- 建立定期的数据备份习惯

---

## 🆘 技术支持

遇到问题请参考 **[常见问题排查手册](docs/常见问题排查手册.md)**

如需技术支持，请提供：
- 操作系统版本
- Python版本  
- 错误截图
- 操作步骤描述

联系邮箱：support@yourbusiness.com

---

## 📝 版权说明

本系统专为Temu大码女装裤装卖家设计，版权归作者所有。
未经授权不得用于商业用途。

**版本：1.0.0**
**最后更新：2026年3月26日**