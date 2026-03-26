# 即梦AI对接配置指南

## 1. 申请即梦AI API密钥

### 步骤1：注册即梦AI账号
- 访问 [即梦AI开放平台](https://www.jimeng.ai/open)
- 使用手机号注册账号并完成实名认证

### 步骤2：创建应用
- 登录即梦AI开发者后台
- 点击"创建应用"
- 填写应用名称（如"大码女装电商系统"）
- 选择应用类型：电商图片生成
- 提交审核（通常1-2个工作日内完成）

### 步骤3：获取API密钥
- 审核通过后，在应用详情页面获取：
  - **API Key**: `your_api_key_here`
  - **API Secret**: `your_api_secret_here`
- 请妥善保管这些密钥，不要泄露给他人

## 2. 配置系统参数

### 编辑 `.env` 文件
在项目根目录下找到 `.env` 文件（如果没有则复制 `.env.example`）：

```bash
# 即梦AI配置
JIMENG_API_KEY=your_actual_api_key_here
JIMENG_API_SECRET=your_actual_api_secret_here
```

### 配置说明
- `JIMENG_API_KEY`: 从即梦AI后台获取的API Key
- `JIMENG_API_SECRET`: 从即梦AI后台获取的API Secret
- 这些配置会自动加载，无需修改代码

## 3. 使用AI模特图生成功能

### 3.1 通过Web界面使用（推荐）
1. 启动系统：`./run_web.sh`
2. 访问 `http://localhost:8501`
3. 导航到"AI素材"页面
4. 上传商品参考图
5. 选择模板类型：
   - **主图白底**: 电商主图标准，白底高清展示
   - **详情场景图**: 生活场景展示，增强购买欲望  
   - **多色SKU图**: 统一模特和场景，仅更换裤子颜色
6. 填写商品型号（如237、238）
7. 选择颜色、姿势、背景（根据模板类型）
8. 点击"生成图片"

### 3.2 通过API使用
#### 生成单张图片
```bash
curl -X POST "http://localhost:8000/api/ai/generate/single" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "reference_image=@/path/to/your/product.jpg" \
  -F "template_type=main_product" \
  -F "product_model=237" \
  -F "color=黑"
```

#### 批量生成（换色）
```bash
curl -X POST "http://localhost:8000/api/ai/generate/batch" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "reference_image=@/path/to/your/product.jpg" \
  -F "template_type=multi_color" \
  -F "product_model=237" \
  -F "colors=[\"黑\",\"蓝\",\"红\"]" \
  -F "pose=正面站立" \
  -F "background=白底背景"
```

## 4. 输出文件管理

### 文件命名规则
生成的图片会自动按以下格式命名：
```
{商品型号}-{颜色}-{模板类型}-{时间戳}.jpg
```

例如：
- `237-黑-main_product-20260326_143022.jpg`
- `237-蓝-multi_color-20260326_143023.jpg`

### 输出目录
- 默认输出目录：`./output/ai_images/`
- 修改输出目录：在生成时指定 `output_dir` 参数

## 5. 常见问题排查

### Q1: API调用返回"认证失败"
**解决方案**：
- 检查 `.env` 文件中的 `JIMENG_API_KEY` 和 `JIMENG_API_SECRET` 是否正确
- 确认即梦AI应用是否已通过审核
- 检查API密钥是否被停用或过期

### Q2: 图片生成质量不符合预期
**解决方案**：
- 确保参考商品图清晰、光线充足
- 尝试不同的提示词模板
- 调整姿势和背景参数
- 联系即梦AI技术支持优化模型效果

### Q3: 批量生成部分失败
**解决方案**：
- 系统会自动重试失败的请求（最多3次）
- 检查网络连接是否稳定
- 确认即梦AI账户余额是否充足
- 查看日志文件获取详细错误信息

## 6. 费用说明

- 即梦AI按生成图片数量计费
- 具体价格请参考即梦AI官方定价页面
- 系统会在生成失败时自动停止，避免无效扣费
- 建议先用少量图片测试效果，再进行批量生成

## 7. 技术支持

如果遇到技术问题，请提供以下信息：
- 错误日志（位于 `logs/` 目录）
- 使用的API参数
- 参考图片示例
- 即梦AI账户信息（不包含密钥）

联系邮箱：support@yourbusiness.com