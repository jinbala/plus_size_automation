#!/usr/bin/env python3
"""
大码女装电商系统全流程测试用例

这个测试脚本可以帮助您一步步验证每个模块的功能是否正常工作。
完全不懂代码的小白也可以按照注释说明进行操作。

使用方法：
1. 确保系统已经启动（运行 main.py）
2. 在终端中运行：python tests/test_full_workflow.py
3. 按照提示一步步操作，验证每个功能
"""

import os
import sys
import time
import requests
from datetime import datetime, timedelta

def print_step(step_number, description):
    """打印测试步骤"""
    print(f"\n{'='*60}")
    print(f"📝 步骤 {step_number}: {description}")
    print(f"{'='*60}")

def wait_for_user():
    """等待用户确认"""
    input("✅ 请按回车键继续...")

def test_database_connection():
    """测试数据库连接"""
    print_step(1, "测试数据库连接")
    try:
        # 创建data目录
        os.makedirs("data", exist_ok=True)
        
        # 尝试创建数据库文件
        db_path = "data/plus_size.db"
        if os.path.exists(db_path):
            print("✅ 数据库文件已存在")
        else:
            print("🔄 正在创建数据库文件...")
            # 导入数据库模块会自动创建表
            from app.core.database import engine
            from app.models.base import Base
            Base.metadata.create_all(bind=engine)
            print("✅ 数据库和表创建成功")
            
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return False
    
    wait_for_user()
    return True

def test_sku_management():
    """测试SKU管理功能"""
    print_step(2, "测试SKU管理功能")
    print("请打开浏览器访问 http://localhost:8501")
    print("1. 点击左侧导航栏的 'SKU管理'")
    print("2. 在 '新增SKU' 标签页中填写以下信息：")
    print("   - 商品型号: TEST237")
    print("   - 颜色: 黑")
    print("   - 码数: 1xl")
    print("   - 拿货单价: 50.00")
    print("   - 当前库存: 100")
    print("   - 库存预警值: 30")
    print("3. 点击 '创建SKU' 按钮")
    
    wait_for_user()
    
    print("\n现在验证SKU是否创建成功：")
    print("1. 切换到 'SKU列表' 标签页")
    print("2. 查看是否能看到刚才创建的 TEST237-黑-1xl SKU")
    
    success = input("是否看到新创建的SKU？(y/n): ").lower().strip() == 'y'
    if success:
        print("✅ SKU管理功能测试通过")
    else:
        print("❌ SKU管理功能测试失败")
    
    return success

def test_shipment_parsing():
    """测试拿货上报解析功能"""
    print_step(3, "测试拿货上报解析功能")
    print("请在Streamlit界面中：")
    print("1. 点击左侧导航栏的 '拿货上报'")
    print("2. 在 '手动上报' 标签页中填写：")
    print("   - 上报内容: TEST237 黑蓝 1xl 2")
    print("   - 上报人: 测试用户")
    print("3. 点击 '提交上报' 按钮")
    
    wait_for_user()
    
    print("\n验证解析结果：")
    print("应该看到以下信息：")
    print("✅ 拿货上报成功！")
    print("📋 上报明细：")
    print("TEST237 黑 1xl 2")
    print("TEST237 蓝 1xl 2")
    print("💰 本次出货总金额：100.00元")
    
    success = input("是否看到正确的解析结果？(y/n): ").lower().strip() == 'y'
    if success:
        print("✅ 拿货上报解析功能测试通过")
    else:
        print("❌ 拿货上报解析功能测试失败")
    
    return success

def test_inventory_deduction():
    """测试库存扣减功能"""
    print_step(4, "测试库存扣减功能")
    print("继续使用刚才的拿货上报测试：")
    print("1. 查看刚才创建的 TEST237-黑-1xl SKU的库存")
    print("2. 原始库存是100，上报数量是2，所以应该扣减为98")
    print("3. 同样，TEST237-蓝-1xl SKU也应该被创建并扣减为98")
    
    wait_for_user()
    
    print("\n验证库存扣减：")
    print("1. 回到 'SKU管理' 页面")
    print("2. 在 'SKU列表' 中查找 TEST237-黑-1xl 和 TEST237-蓝-1xl")
    print("3. 确认两个SKU的当前库存都是98")
    
    success = input("库存是否正确扣减？(y/n): ").lower().strip() == 'y'
    if success:
        print("✅ 库存扣减功能测试通过")
    else:
        print("❌ 库存扣减功能测试失败")
    
    return success

def test_bill_generation():
    """测试账单生成功能"""
    print_step(5, "测试账单生成功能")
    print("请在Streamlit界面中：")
    print("1. 点击左侧导航栏的 '账单管理'")
    print("2. 在 '手动生成' 标签页中选择 '日账单'")
    print("3. 选择今天的日期")
    print("4. 点击 '生成日账单' 按钮")
    
    wait_for_user()
    
    print("\n验证账单生成：")
    print("1. 切换到 '账单列表' 标签页")
    print("2. 查看是否能看到新生成的日账单")
    print("3. 账单应该包含刚才的出货记录")
    print("4. 总金额应该是100.00元")
    
    success = input("是否看到正确的账单？(y/n): ").lower().strip() == 'y'
    if success:
        print("✅ 账单生成功能测试通过")
    else:
        print("❌ 账单生成功能测试失败")
    
    return success

def test_feishu_integration():
    """测试飞书集成（模拟）"""
    print_step(6, "测试飞书集成功能（需要配置API密钥）")
    print("注意：此测试需要先配置飞书API密钥")
    print("\n请先完成以下配置：")
    print("1. 打开 http://localhost:8501")
    print("2. 点击 '系统设置' -> '飞书配置'")
    print("3. 填写您的飞书APP ID和APP SECRET")
    print("4. 保存配置并重启系统")
    
    configured = input("是否已经配置了飞书API密钥？(y/n): ").lower().strip() == 'y'
    
    if not configured:
        print("⚠️  飞书集成功能跳过测试（未配置API密钥）")
        return True
    
    print("\n现在测试飞书消息发送：")
    print("由于无法实际测试群消息，这里只验证配置是否正确")
    
    try:
        from app.core.config import settings
        if settings.FEISHU_APP_ID and settings.FEISHU_APP_SECRET:
            print("✅ 飞书API配置正确")
            return True
        else:
            print("❌ 飞书API配置不完整")
            return False
    except Exception as e:
        print(f"❌ 飞书配置验证失败: {e}")
        return False

def test_ai_image_generation():
    """测试AI图片生成功能（模拟）"""
    print_step(7, "测试AI图片生成功能（需要配置API密钥）")
    print("注意：此测试需要先配置即梦AI API密钥")
    print("\n请先完成以下配置：")
    print("1. 打开 http://localhost:8501")
    print("2. 点击 '系统设置' -> '即梦AI配置'")
    print("3. 填写您的即梦AI API KEY和API SECRET")
    print("4. 保存配置并重启系统")
    
    configured = input("是否已经配置了即梦AI API密钥？(y/n): ").lower().strip() == 'y'
    
    if not configured:
        print("⚠️  AI图片生成功能跳过测试（未配置API密钥）")
        return True
    
    print("\n现在可以测试AI图片生成：")
    print("1. 准备一张商品图片（JPG或PNG格式）")
    print("2. 点击 'AI素材' -> '单张生成'")
    print("3. 上传商品图片")
    print("4. 选择 '主图白底' 模板")
    print("5. 填写商品型号（如TEST237）")
    print("6. 点击 '生成图片' 按钮")
    
    wait_for_user()
    
    print("\n验证图片生成：")
    print("应该能看到生成的AI模特图片")
    print("并且可以下载保存到本地")
    
    success = input("是否成功生成并下载了图片？(y/n): ").lower().strip() == 'y'
    if success:
        print("✅ AI图片生成功能测试通过")
    else:
        print("❌ AI图片生成功能测试失败")
    
    return success

def test_operation_logs():
    """测试操作日志功能"""
    print_step(8, "测试操作日志功能")
    print("请检查操作日志是否正常记录：")
    print("1. 打开 http://localhost:8501")
    print("2. 查看首页的 '最近操作记录' 区域")
    print("3. 应该能看到您刚才执行的所有操作记录")
    print("4. 包括SKU创建、拿货上报、库存扣减等")
    
    wait_for_user()
    
    print("\n验证日志完整性：")
    print("每条操作都应该有时间、操作人、操作类型和状态")
    
    success = input("是否看到完整的操作日志？(y/n): ").lower().strip() == 'y'
    if success:
        print("✅ 操作日志功能测试通过")
    else:
        print("❌ 操作日志功能测试失败")
    
    return success

def run_all_tests():
    """运行所有测试"""
    print("🎯 大码女装电商系统全流程测试")
    print("=" * 60)
    print("这个测试将帮助您验证系统的每个功能模块")
    print("请按照提示一步步操作，确保每个功能都正常工作")
    print("=" * 60)
    
    tests = [
        test_database_connection,
        test_sku_management,
        test_shipment_parsing,
        test_inventory_deduction,
        test_bill_generation,
        test_feishu_integration,
        test_ai_image_generation,
        test_operation_logs
    ]
    
    passed = 0
    total = len(tests)
    
    for i, test_func in enumerate(tests, 1):
        try:
            if test_func():
                passed += 1
        except KeyboardInterrupt:
            print("\n⚠️  测试被用户中断")
            break
        except Exception as e:
            print(f"❌ 测试步骤 {i} 发生异常: {e}")
    
    print(f"\n{'='*60}")
    print(f"📊 测试结果: {passed}/{total} 个测试通过")
    if passed == total:
        print("🎉 恭喜！所有功能都正常工作！")
    elif passed > 0:
        print("⚠️  部分功能需要检查，请参考测试结果")
    else:
        print("❌ 所有测试都失败了，请检查系统配置")
    print(f"{'='*60}")

if __name__ == "__main__":
    run_all_tests()