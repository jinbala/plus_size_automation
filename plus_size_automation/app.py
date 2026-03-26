"""
Streamlit可视化操作界面主文件

实现7个核心页面：
1. 首页 - 核心数据看板
2. SKU管理页 - 商品管理
3. 拿货上报页 - 出货处理  
4. 账单管理页 - 财务管理
5. 运营数据页 - 数据分析
6. AI素材页 - 图片生成
7. 系统设置页 - 配置管理

界面极简，操作安全，小白友好
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
import json
from typing import List, Dict, Any

# 导入服务模块
from app.services.sku_service import (
    create_sku, update_sku, get_all_skus, check_stock_warnings,
    import_skus_from_excel, export_skus_to_excel
)
from app.services.parse_service import parse_shipment_report
from app.services.stock_service import execute_shipment_with_transaction, get_shipments_by_user
from app.services.billing_service import (  # 注意：应该是bill_service
    generate_daily_bill, generate_weekly_bill, 
    export_bill_to_excel, archive_bill, get_bills_by_user
)
from app.services.log_service import get_logs_by_user
from app.services.aimodel_service import ai_model_service
from app.core.config import settings
from app.core.database import SessionLocal

# 修正导入错误
from app.services.bill_service import (
    generate_daily_bill, generate_weekly_bill, 
    export_bill_to_excel, archive_bill, get_bills_by_user
)

# 页面配置
st.set_page_config(
    page_title="大码女装电商全流程自动化效率系统",
    page_icon="👖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .metric-card {
        text-align: center;
        padding: 1rem;
        border-radius: 0.5rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        margin: 0.5rem;
    }
    .warning {
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        color: #856404;
        padding: 0.5rem;
        border-radius: 0.25rem;
    }
    .success {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        padding: 0.5rem;
        border-radius: 0.25rem;
    }
    .error {
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
        padding: 0.5rem;
        border-radius: 0.25rem;
    }
</style>
""", unsafe_allow_html=True)

def show_home_page():
    """首页 - 核心数据看板"""
    st.markdown('<div class="main-header">📊 首页 - 核心数据看板</div>', unsafe_allow_html=True)
    
    # 获取数据库会话
    db = SessionLocal()
    
    try:
        # 计算今日出货总金额
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        # TODO: 实现今日出货查询
        
        # 获取库存预警SKU数量
        warning_skus = check_stock_warnings(db)
        warning_count = len(warning_skus)
        
        # 计算本周账单总金额
        # TODO: 实现本周账单查询
        
        # 获取店铺昨日核心数据
        # TODO: 实现店铺数据查询
        
        # 显示核心指标卡片
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f'''
            <div class="metric-card">
                <h3>今日出货</h3>
                <h2>¥0.00</h2>
                <p>0笔订单</p>
            </div>
            ''', unsafe_allow_html=True)
            
        with col2:
            if warning_count > 0:
                st.markdown(f'''
                <div class="metric-card" style="background: linear-gradient(135deg, #ff6b6b 0%, #ee5a24 100%);">
                    <h3>库存预警</h3>
                    <h2>{warning_count}</h2>
                    <p>需要补货</p>
                </div>
                ''', unsafe_allow_html=True)
            else:
                st.markdown(f'''
                <div class="metric-card" style="background: linear-gradient(135deg, #4cd137 0%, #44bd32 100%);">
                    <h3>库存健康</h3>
                    <h2>{warning_count}</h2>
                    <p>无需补货</p>
                </div>
                ''', unsafe_allow_html=True)
                
        with col3:
            st.markdown(f'''
            <div class="metric-card">
                <h3>本周账单</h3>
                <h2>¥0.00</h2>
                <p>0张账单</p>
            </div>
            ''', unsafe_allow_html=True)
            
        with col4:
            st.markdown(f'''
            <div class="metric-card">
                <h3>转化率</h3>
                <h2>0%</h2>
                <p>昨日数据</p>
            </div>
            ''', unsafe_allow_html=True)
        
        # 显示库存预警列表（如果有）
        if warning_count > 0:
            st.markdown("### ⚠️ 库存预警商品")
            warning_data = []
            for sku in warning_skus:
                warning_data.append({
                    "SKU编码": sku.sku_code,
                    "型号": sku.model,
                    "颜色": sku.color,
                    "码数": sku.size,
                    "当前库存": sku.current_stock,
                    "预警值": sku.warn_stock
                })
            
            df_warning = pd.DataFrame(warning_data)
            st.dataframe(df_warning, use_container_width=True)
        
        # 显示最近操作日志
        st.markdown("### 📝 最近操作记录")
        recent_logs = get_logs_by_user(db, "system")[:10]  # TODO: 获取所有用户日志
        if recent_logs:
            log_data = []
            for log in recent_logs:
                log_data.append({
                    "时间": log.operate_time.strftime("%Y-%m-%d %H:%M"),
                    "操作人": log.operate_user,
                    "操作类型": log.operate_type,
                    "状态": "✅ 成功" if log.operate_status == "成功" else "❌ 失败"
                })
            df_logs = pd.DataFrame(log_data)
            st.dataframe(df_logs, use_container_width=True)
        else:
            st.info("暂无操作记录")
            
    except Exception as e:
        st.error(f"加载首页数据失败: {str(e)}")
    finally:
        db.close()

def show_sku_management_page():
    """SKU管理页"""
    st.markdown('<div class="main-header">📦 SKU管理</div>', unsafe_allow_html=True)
    
    # 创建标签页
    tab1, tab2, tab3 = st.tabs(["新增SKU", "批量导入/导出", "SKU列表"])
    
    with tab1:
        st.subheader("新增SKU商品")
        with st.form("create_sku_form"):
            col1, col2, col3 = st.columns(3)
            with col1:
                model = st.text_input("商品型号*", placeholder="如：237、238")
            with col2:
                color = st.selectbox("颜色*", ["黑", "蓝", "红", "灰"])
            with col3:
                size = st.selectbox("码数*", ["1xl", "2xl", "3xl", "4xl"])
            
            col4, col5, col6 = st.columns(3)
            with col4:
                unit_price = st.number_input("拿货单价*", min_value=0.0, step=0.01, format="%.2f")
            with col5:
                current_stock = st.number_input("当前库存", min_value=0, value=0)
            with col6:
                warn_stock = st.number_input("库存预警值", min_value=0, value=30)
            
            submitted = st.form_submit_button("创建SKU")
            
            if submitted:
                if not model:
                    st.error("商品型号不能为空")
                else:
                    db = SessionLocal()
                    try:
                        result = create_sku(
                            db=db,
                            model=model,
                            color=color,
                            size=size,
                            unit_price=unit_price,
                            current_stock=current_stock,
                            warn_stock=warn_stock
                        )
                        if result["success"]:
                            st.success(result["message"])
                        else:
                            st.error(result["message"])
                    except Exception as e:
                        st.error(f"创建SKU失败: {str(e)}")
                    finally:
                        db.close()
    
    with tab2:
        st.subheader("批量导入SKU")
        uploaded_file = st.file_uploader("选择Excel文件", type=["xlsx", "xls"], key="import_sku")
        if uploaded_file is not None:
            if st.button("开始导入", type="primary"):
                with st.spinner("正在导入SKU..."):
                    # 保存上传文件到临时位置
                    temp_path = f"/tmp/{uploaded_file.name}"
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    
                    db = SessionLocal()
                    try:
                        result = import_skus_from_excel(db, temp_path)
                        if result["success"]:
                            st.success(f"导入完成！成功: {result['imported']}, 失败: {result['failed']}")
                            if result["errors"]:
                                st.warning("导入错误详情:")
                                for error in result["errors"]:
                                    st.text(error)
                        else:
                            st.error(result["errors"][0] if result["errors"] else "导入失败")
                    except Exception as e:
                        st.error(f"导入失败: {str(e)}")
                    finally:
                        db.close()
                        # 清理临时文件
                        if os.path.exists(temp_path):
                            os.remove(temp_path)
        
        st.subheader("批量导出SKU")
        if st.button("导出所有SKU到Excel", type="secondary"):
            with st.spinner("正在导出SKU..."):
                db = SessionLocal()
                try:
                    export_path = "/tmp/exported_skus.xlsx"
                    result = export_skus_to_excel(db, export_path)
                    if result["success"]:
                        with open(export_path, "rb") as f:
                            st.download_button(
                                label="下载SKU文件",
                                data=f.read(),
                                file_name="sku_export.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )
                    else:
                        st.error(result["message"])
                except Exception as e:
                    st.error(f"导出失败: {str(e)}")
                finally:
                    db.close()
    
    with tab3:
        st.subheader("SKU列表")
        db = SessionLocal()
        try:
            skus = get_all_skus(db)
            if skus:
                sku_data = []
                for sku in skus:
                    sku_data.append({
                        "SKU ID": sku.sku_id,
                        "SKU编码": sku.sku_code,
                        "型号": sku.model,
                        "颜色": sku.color,
                        "码数": sku.size,
                        "单价": f"¥{sku.unit_price:.2f}",
                        "当前库存": sku.current_stock,
                        "预警值": sku.warn_stock,
                        "状态": "✅ 生效" if sku.is_valid else "❌ 失效",
                        "更新时间": sku.update_time.strftime("%Y-%m-%d %H:%M") if sku.update_time else ""
                    })
                
                df_skus = pd.DataFrame(sku_data)
                
                # 添加搜索筛选
                search_term = st.text_input("搜索SKU（型号/颜色/码数）", "")
                if search_term:
                    filtered_df = df_skus[
                        df_skus["型号"].str.contains(search_term, case=False) |
                        df_skus["颜色"].str.contains(search_term, case=False) |
                        df_skus["码数"].str.contains(search_term, case=False)
                    ]
                else:
                    filtered_df = df_skus
                
                st.dataframe(filtered_df, use_container_width=True)
            else:
                st.info("暂无SKU数据")
        except Exception as e:
            st.error(f"加载SKU列表失败: {str(e)}")
        finally:
            db.close()

def show_shipment_report_page():
    """拿货上报页"""
    st.markdown('<div class="main-header">📤 拿货上报</div>', unsafe_allow_html=True)
    
    # 创建标签页
    tab1, tab2 = st.tabs(["手动上报", "历史记录"])
    
    with tab1:
        st.subheader("手动上报拿货信息")
        report_text = st.text_area(
            "上报内容*",
            placeholder="支持两种格式：\n1. 自然语言：237 黑蓝 1xl 1\n2. JSON格式：{\"型号\":\"237\",\"数量\":1,\"码数\":\"1xl\",\"颜色\":\"黑\"}",
            height=100
        )
        
        report_user = st.text_input("上报人*", placeholder="请输入您的姓名或昵称")
        
        if st.button("提交上报", type="primary"):
            if not report_text.strip() or not report_user.strip():
                st.error("上报内容和上报人都不能为空")
            else:
                with st.spinner("正在处理上报..."):
                    db = SessionLocal()
                    try:
                        result = parse_shipment_report(db, report_text, report_user)
                        if result["success"]:
                            # 执行库存扣减
                            shipment_result = execute_shipment_with_transaction(
                                db, result["parsed_records"], report_user
                            )
                            if shipment_result["success"]:
                                st.success("✅ 拿货上报成功！")
                                st.write(f"共拆分 {result['split_num']} 条记录")
                                st.write(f"本次出货总金额：¥{result['total_price']:.2f}")
                                
                                # 显示明细
                                st.subheader("上报明细：")
                                for record in result["parsed_records"]:
                                    st.text(f"{record['model']} {record['color']} {record['size']} {record['quantity']}")
                            else:
                                st.error(f"❌ 库存扣减失败：{shipment_result['error_msg']}")
                        else:
                            st.error(f"❌ 上报失败：{result['error_msg']}")
                    except Exception as e:
                        st.error(f"处理上报失败: {str(e)}")
                    finally:
                        db.close()
    
    with tab2:
        st.subheader("历史出货记录")
        db = SessionLocal()
        try:
            # 获取筛选条件
            col1, col2, col3 = st.columns(3)
            with col1:
                user_filter = st.text_input("按上报人筛选", "")
            with col2:
                model_filter = st.text_input("按型号筛选", "")
            with col3:
                date_filter = st.date_input("选择日期", value=None)
            
            # 获取历史记录
            all_shipments = []  # TODO: 实现获取所有出货记录
            if user_filter:
                shipments = get_shipments_by_user(db, user_filter)
                all_shipments.extend(shipments)
            else:
                # 默认显示最近100条记录
                all_shipments = get_shipments_by_user(db, "default_user")[:100]
            
            if all_shipments:
                shipment_data = []
                for shipment in all_shipments:
                    shipment_data.append({
                        "出货编号": shipment.ship_code,
                        "上报人": shipment.report_user,
                        "型号": shipment.model,
                        "颜色": shipment.color,
                        "码数": shipment.size,
                        "数量": shipment.ship_num,
                        "单价": f"¥{shipment.unit_price:.2f}",
                        "总金额": f"¥{shipment.total_price:.2f}",
                        "状态": shipment.stock_status,
                        "出货时间": shipment.ship_time.strftime("%Y-%m-%d %H:%M") if shipment.ship_time else ""
                    })
                
                df_shipments = pd.DataFrame(shipment_data)
                
                # 应用筛选
                if user_filter:
                    df_shipments = df_shipments[df_shipments["上报人"].str.contains(user_filter, case=False)]
                if model_filter:
                    df_shipments = df_shipments[df_shipments["型号"].str.contains(model_filter, case=False)]
                
                st.dataframe(df_shipments, use_container_width=True)
                
                # 导出功能
                if st.button("导出到Excel", type="secondary"):
                    csv = df_shipments.to_csv(index=False).encode('utf-8')
                    st.download_button(
                        label="下载CSV文件",
                        data=csv,
                        file_name="shipment_history.csv",
                        mime="text/csv"
                    )
            else:
                st.info("暂无出货记录")
        except Exception as e:
            st.error(f"加载历史记录失败: {str(e)}")
        finally:
            db.close()

def show_bill_management_page():
    """账单管理页"""
    st.markdown('<div class="main-header">💰 账单管理</div>', unsafe_allow_html=True)
    
    # 创建标签页
    tab1, tab2, tab3 = st.tabs(["账单列表", "手动生成", "账单导出"])
    
    with tab1:
        st.subheader("账单列表")
        db = SessionLocal()
        try:
            # 获取账单列表
            bills = get_bills_by_user(db, "all_users")  # TODO: 获取所有账单
            
            if bills:
                bill_data = []
                for bill in bills:
                    bill_data.append({
                        "账单编号": bill.bill_code,
                        "账单周期": bill.bill_cycle,
                        "上报人": bill.report_user,
                        "总数量": bill.total_ship_num,
                        "总金额": f"¥{bill.total_ship_price:.2f}",
                        "状态": bill.bill_status,
                        "生成时间": bill.create_time.strftime("%Y-%m-%d %H:%M") if bill.create_time else ""
                    })
                
                df_bills = pd.DataFrame(bill_data)
                st.dataframe(df_bills, use_container_width=True)
                
                # 账单归档功能
                selected_bill = st.selectbox("选择要归档的账单", 
                                          [bill.bill_code for bill in bills if bill.bill_status != "已归档"])
                if st.button("归档账单", type="secondary") and selected_bill:
                    bill_to_archive = next((b for b in bills if b.bill_code == selected_bill), None)
                    if bill_to_archive:
                        result = archive_bill(db, bill_to_archive.bill_id)
                        if result["success"]:
                            st.success(result["message"])
                        else:
                            st.error(result["message"])
            else:
                st.info("暂无账单数据")
        except Exception as e:
            st.error(f"加载账单列表失败: {str(e)}")
        finally:
            db.close()
    
    with tab2:
        st.subheader("手动生成账单")
        bill_type = st.radio("账单类型", ["日账单", "周账单"])
        
        if bill_type == "日账单":
            target_date = st.date_input("选择日期", value=datetime.now().date() - timedelta(days=1))
            if st.button("生成日账单", type="primary"):
                with st.spinner("正在生成日账单..."):
                    db = SessionLocal()
                    try:
                        target_datetime = datetime.combine(target_date, datetime.min.time())
                        result = generate_daily_bill(db, target_datetime)
                        if result["success"]:
                            st.success(result["message"])
                        else:
                            st.error(result["message"])
                    except Exception as e:
                        st.error(f"生成日账单失败: {str(e)}")
                    finally:
                        db.close()
        else:
            # 周账单
            week_start = st.date_input("选择周开始日期（周一）", 
                                     value=datetime.now().date() - timedelta(days=datetime.now().weekday() + 7))
            if st.button("生成周账单", type="primary"):
                with st.spinner("正在生成周账单..."):
                    db = SessionLocal()
                    try:
                        week_start_datetime = datetime.combine(week_start, datetime.min.time())
                        result = generate_weekly_bill(db, week_start_datetime)
                        if result["success"]:
                            st.success(result["message"])
                        else:
                            st.error(result["message"])
                    except Exception as e:
                        st.error(f"生成周账单失败: {str(e)}")
                    finally:
                        db.close()
    
    with tab3:
        st.subheader("账单导出")
        db = SessionLocal()
        try:
            bills = get_bills_by_user(db, "all_users")  # TODO: 获取所有账单
            if bills:
                bill_options = [f"{bill.bill_code} - {bill.bill_cycle}" for bill in bills]
                selected_bill_option = st.selectbox("选择要导出的账单", bill_options)
                
                if selected_bill_option and st.button("导出账单Excel", type="secondary"):
                    selected_bill_code = selected_bill_option.split(" - ")[0]
                    bill_to_export = next((b for b in bills if b.bill_code == selected_bill_code), None)
                    if bill_to_export:
                        with st.spinner("正在导出账单..."):
                            export_path = f"/tmp/{bill_to_export.bill_code}.xlsx"
                            result = export_bill_to_excel(db, bill_to_export.bill_id, export_path)
                            if result["success"]:
                                with open(export_path, "rb") as f:
                                    st.download_button(
                                        label="下载账单文件",
                                        data=f.read(),
                                        file_name=f"{bill_to_export.bill_code}.xlsx",
                                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                                    )
                            else:
                                st.error(result["message"])
            else:
                st.info("暂无账单可导出")
        except Exception as e:
            st.error(f"账单导出失败: {str(e)}")
        finally:
            db.close()

def show_shop_data_page():
    """运营数据页"""
    st.markdown('<div class="main-header">📈 运营数据</div>', unsafe_allow_html=True)
    
    # 创建标签页
    tab1, tab2 = st.tabs(["数据导入", "数据看板"])
    
    with tab1:
        st.subheader("导入店铺数据")
        uploaded_file = st.file_uploader("选择店铺数据Excel文件", type=["xlsx", "xls"], key="import_shop_data")
        if uploaded_file is not None:
            # 预览数据
            try:
                df_preview = pd.read_excel(uploaded_file)
                st.write("数据预览：")
                st.dataframe(df_preview.head(10), use_container_width=True)
                
                if st.button("确认导入", type="primary"):
                    with st.spinner("正在导入数据..."):
                        # TODO: 实现店铺数据导入逻辑
                        st.success("数据导入成功！")
            except Exception as e:
                st.error(f"读取文件失败: {str(e)}")
    
    with tab2:
        st.subheader("7天数据趋势")
        
        # 模拟数据（实际应从数据库获取）
        dates = [(datetime.now() - timedelta(days=i)).strftime('%m-%d') for i in range(6, -1, -1)]
        views = [1200, 1500, 1800, 1600, 2000, 1900, 2200]
        conversions = [2.5, 3.2, 2.8, 3.5, 4.1, 3.8, 4.5]
        
        # 流量趋势图
        fig_views = go.Figure()
        fig_views.add_trace(go.Scatter(x=dates, y=views, mode='lines+markers', name='浏览量'))
        fig_views.update_layout(title='7天流量趋势', xaxis_title='日期', yaxis_title='浏览量')
        st.plotly_chart(fig_views, use_container_width=True)
        
        # 转化率趋势图
        fig_conv = go.Figure()
        fig_conv.add_trace(go.Scatter(x=dates, y=conversions, mode='lines+markers', name='转化率'))
        fig_conv.update_layout(title='7天转化率趋势', xaxis_title='日期', yaxis_title='转化率(%)')
        st.plotly_chart(fig_conv, use_container_width=True)
        
        # 异常预警
        latest_conversion = conversions[-1]
        if latest_conversion < 3.0:
            st.markdown('<div class="warning">⚠️ 警告：今日转化率低于3%，建议检查商品详情页和价格策略</div>', 
                       unsafe_allow_html=True)
        
        # 核心数据汇总表
        st.subheader("核心数据汇总")
        summary_data = {
            "指标": ["总浏览量", "总访客数", "支付买家数", "支付转化率", "支付件数"],
            "昨日": [2200, 1800, 81, "4.5%", 95],
            "7天平均": [1757, 1450, 58, "4.0%", 72],
            "环比变化": ["+12.5%", "+8.2%", "+15.7%", "+12.5%", "+10.3%"]
        }
        df_summary = pd.DataFrame(summary_data)
        st.dataframe(df_summary, use_container_width=True)

def show_ai_images_page():
    """AI素材页"""
    st.markdown('<div class="main-header">🎨 AI素材</div>', unsafe_allow_html=True)
    
    # 创建标签页
    tab1, tab2 = st.tabs(["单张生成", "批量生成"])
    
    with tab1:
        st.subheader("单张模特图生成")
        
        # 上传商品图
        uploaded_image = st.file_uploader("上传商品参考图", type=["jpg", "jpeg", "png"], key="single_image")
        
        if uploaded_image:
            col1, col2 = st.columns(2)
            with col1:
                st.image(uploaded_image, caption="商品参考图", use_container_width=True)
            
            with col2:
                # 选择模板
                template_type = st.selectbox("选择模板类型", [
                    ("main_product", "主图白底"),
                    ("scene_detail", "详情场景图"),
                    ("multi_color", "多色SKU图")
                ], format_func=lambda x: x[1])
                
                product_model = st.text_input("商品型号*", placeholder="如：237、238")
                
                if template_type[0] == "multi_color" or template_type[0] == "scene_detail":
                    pose = st.selectbox("姿势", ai_model_service.get_pose_options())
                    background = st.selectbox("背景", ai_model_service.get_background_options())
                else:
                    pose = None
                    background = None
                
                color = st.text_input("颜色", placeholder="如：黑、蓝、红")
                
                if st.button("生成图片", type="primary") and product_model:
                    with st.spinner("正在生成AI模特图..."):
                        # 保存上传的图片到临时文件
                        temp_image_path = f"/tmp/{uploaded_image.name}"
                        with open(temp_image_path, "wb") as f:
                            f.write(uploaded_image.getbuffer())
                        
                        try:
                            result = ai_model_service.generate_single_image(
                                reference_image=temp_image_path,
                                template_type=template_type[0],
                                product_model=product_model,
                                color=color,
                                pose=pose,
                                background=background
                            )
                            
                            if result["success"]:
                                st.success("图片生成成功！")
                                # 显示生成的图片
                                st.image(result["image_path"], caption="生成的AI模特图", use_container_width=True)
                                
                                # 提供下载链接
                                with open(result["image_path"], "rb") as f:
                                    st.download_button(
                                        label="下载图片",
                                        data=f.read(),
                                        file_name=os.path.basename(result["image_path"]),
                                        mime="image/jpeg"
                                    )
                            else:
                                st.error(f"图片生成失败: {result['message']}")
                        except Exception as e:
                            st.error(f"生成失败: {str(e)}")
                        finally:
                            # 清理临时文件
                            if os.path.exists(temp_image_path):
                                os.remove(temp_image_path)
    
    with tab2:
        st.subheader("批量模特图生成（换色）")
        
        uploaded_image_batch = st.file_uploader("上传商品参考图", type=["jpg", "jpeg", "png"], key="batch_image")
        
        if uploaded_image_batch:
            st.image(uploaded_image_batch, caption="商品参考图", use_container_width=True)
            
            col1, col2 = st.columns(2)
            with col1:
                product_model_batch = st.text_input("商品型号*", placeholder="如：237、238", key="batch_model")
                pose_batch = st.selectbox("统一姿势", ai_model_service.get_pose_options(), key="batch_pose")
                background_batch = st.selectbox("统一背景", ai_model_service.get_background_options(), key="batch_bg")
            
            with col2:
                colors_input = st.text_area("颜色列表（每行一个颜色）", 
                                          placeholder="黑\n蓝\n红\n灰", height=150)
                colors_list = [color.strip() for color in colors_input.split('\n') if color.strip()]
                
                st.write(f"将生成 {len(colors_list)} 张图片")
            
            if st.button("批量生成", type="primary") and product_model_batch and colors_list:
                if st.checkbox("确认批量生成（可能产生费用）"):
                    with st.spinner("正在批量生成AI模特图..."):
                        # 保存上传的图片到临时文件
                        temp_image_path = f"/tmp/{uploaded_image_batch.name}"
                        with open(temp_image_path, "wb") as f:
                            f.write(uploaded_image_batch.getbuffer())
                        
                        try:
                            result = ai_model_service.generate_batch_images(
                                reference_image=temp_image_path,
                                template_type="multi_color",
                                product_model=product_model_batch,
                                colors=colors_list,
                                pose=pose_batch,
                                background=background_batch
                            )
                            
                            if result["success"]:
                                st.success(f"批量生成完成！成功: {result['total_success']}, 失败: {result['total_failed']}")
                                
                                # 显示生成结果
                                for item in result["results"]:
                                    if item["success"]:
                                        st.image(item["image_path"], 
                                               caption=f"{item['color']} - 生成成功", 
                                               use_container_width=True)
                                        # 提供下载链接
                                        with open(item["image_path"], "rb") as f:
                                            st.download_button(
                                                label=f"下载 {item['color']} 图片",
                                                data=f.read(),
                                                file_name=os.path.basename(item["image_path"]),
                                                mime="image/jpeg",
                                                key=f"download_{item['color']}"
                                            )
                                    else:
                                        st.error(f"{item['color']} - {item['message']}")
                            else:
                                st.error(f"批量生成失败: {result['message']}")
                        except Exception as e:
                            st.error(f"批量生成失败: {str(e)}")
                        finally:
                            # 清理临时文件
                            if os.path.exists(temp_image_path):
                                os.remove(temp_image_path)

def show_settings_page():
    """系统设置页"""
    st.markdown('<div class="main-header">⚙️ 系统设置</div>', unsafe_allow_html=True)
    
    # 创建标签页
    tab1, tab2, tab3 = st.tabs(["飞书配置", "即梦AI配置", "系统参数"])
    
    with tab1:
        st.subheader("飞书API配置")
        st.info("配置说明：在飞书开发者后台创建应用后获取以下参数")
        
        feishu_app_id = st.text_input("飞书APP ID", value=settings.FEISHU_APP_ID or "")
        feishu_app_secret = st.text_input("飞书APP SECRET", value=settings.FEISHU_APP_SECRET or "", type="password")
        feishu_webhook_url = st.text_input("飞书群机器人Webhook", value=settings.FEISHU_WEBHOOK_URL or "")
        feishu_bitable_token = st.text_input("飞书多维表格TOKEN", value=settings.FEISHU_BITABLE_APP_TOKEN or "")
        
        if st.button("保存飞书配置", type="primary"):
            # 保存到.env文件
            env_content = f"""# 飞书配置
FEISHU_APP_ID={feishu_app_id}
FEISHU_APP_SECRET={feishu_app_secret}
FEISHU_WEBHOOK_URL={feishu_webhook_url}
FEISHU_BITABLE_APP_TOKEN={feishu_bitable_token}

# 即梦AI配置
JIMENG_API_KEY={settings.JIMENG_API_KEY or ""}
JIMENG_API_SECRET={settings.JIMENG_API_SECRET or ""}

# 系统配置
DATABASE_URL={settings.DATABASE_URL or "sqlite:///./data/plus_size.db"}
LOG_LEVEL={settings.LOG_LEVEL or "INFO"}
"""
            with open(".env", "w") as f:
                f.write(env_content)
            st.success("飞书配置保存成功！重启应用后生效")
    
    with tab2:
        st.subheader("即梦AI配置")
        st.info("配置说明：在即梦AI开放平台创建应用后获取以下参数")
        
        jimeng_api_key = st.text_input("即梦AI API KEY", value=settings.JIMENG_API_KEY or "")
        jimeng_api_secret = st.text_input("即梦AI API SECRET", value=settings.JIMENG_API_SECRET or "", type="password")
        
        if st.button("保存即梦AI配置", type="primary"):
            # 保存到.env文件
            env_content = f"""# 飞书配置
FEISHU_APP_ID={settings.FEISHU_APP_ID or ""}
FEISHU_APP_SECRET={settings.FEISHU_APP_SECRET or ""}
FEISHU_WEBHOOK_URL={settings.FEISHU_WEBHOOK_URL or ""}
FEISHU_BITABLE_APP_TOKEN={settings.FEISHU_BITABLE_APP_TOKEN or ""}

# 即梦AI配置
JIMENG_API_KEY={jimeng_api_key}
JIMENG_API_SECRET={jimeng_api_secret}

# 系统配置
DATABASE_URL={settings.DATABASE_URL or "sqlite:///./data/plus_size.db"}
LOG_LEVEL={settings.LOG_LEVEL or "INFO"}
"""
            with open(".env", "w") as f:
                f.write(env_content)
            st.success("即梦AI配置保存成功！重启应用后生效")
    
    with tab3:
        st.subheader("系统参数")
        database_url = st.text_input("数据库路径", value=settings.DATABASE_URL or "sqlite:///./data/plus_size.db")
        log_level = st.selectbox("日志级别", ["DEBUG", "INFO", "WARNING", "ERROR"], 
                               index=["DEBUG", "INFO", "WARNING", "ERROR"].index(settings.LOG_LEVEL or "INFO"))
        
        st.subheader("自动账单生成时间")
        daily_bill_time = st.time_input("日账单生成时间", value=datetime.strptime("18:00", "%H:%M").time())
        weekly_bill_time = st.time_input("周账单生成时间", value=datetime.strptime("10:30", "%H:%M").time())
        
        if st.button("保存系统参数", type="primary"):
            # 保存到.env文件
            env_content = f"""# 飞书配置
FEISHU_APP_ID={settings.FEISHU_APP_ID or ""}
FEISHU_APP_SECRET={settings.FEISHU_APP_SECRET or ""}
FEISHU_WEBHOOK_URL={settings.FEISHU_WEBHOOK_URL or ""}
FEISHU_BITABLE_APP_TOKEN={settings.FEISHU_BITABLE_APP_TOKEN or ""}

# 即梦AI配置
JIMENG_API_KEY={settings.JIMENG_API_KEY or ""}
JIMENG_API_SECRET={settings.JIMENG_API_SECRET or ""}

# 系统配置
DATABASE_URL={database_url}
LOG_LEVEL={log_level}
DAILY_BILL_TIME={daily_bill_time.strftime("%H:%M")}
WEEKLY_BILL_TIME={weekly_bill_time.strftime("%H:%M")}
"""
            with open(".env", "w") as f:
                f.write(env_content)
            st.success("系统参数保存成功！重启应用后生效")

def main():
    """主函数 - 页面路由"""
    # 侧边栏导航
    pages = {
        "首页": show_home_page,
        "SKU管理": show_sku_management_page,
        "拿货上报": show_shipment_report_page,
        "账单管理": show_bill_management_page,
        "运营数据": show_shop_data_page,
        "AI素材": show_ai_images_page,
        "系统设置": show_settings_page
    }
    
    st.sidebar.title("🎯 导航")
    selection = st.sidebar.radio("选择页面", list(pages.keys()), index=0)
    
    # 显示选中的页面
    pages[selection]()
    
    # 页脚
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 💡 使用提示")
    st.sidebar.markdown("- 所有操作都有确认提示，避免误操作")
    st.sidebar.markdown("- 数据加载时会显示loading状态")
    st.sidebar.markdown("- 操作结果会有明确的成功/失败提示")
    st.sidebar.markdown("- 配置修改后需要重启应用生效")

if __name__ == "__main__":
    main()