# 400电话智能知识库系统

基于 400 电话历史数据，通过 AI 完成数据清洗、知识提取、分类沉淀，搭建可快速检索、共享、更新的智能知识库。

## ✨ 功能特性

- 🔍 **智能检索** — 关键词搜索 + 分类筛选，高亮匹配结果
- 📊 **数据看板** — 分类分布、月度趋势、产品线分析、满意度统计 + TOP20 高频问题
- 📂 **分类浏览** — 5大分类体系（产品咨询/售后服务/技术支持/账户与订单/投诉建议）
- ⚙️ **知识管理** — 增删改查，支持手动录入、编辑、删除知识条目

## 📁 项目结构

```
knowledge-base/
├── data/
│   ├── 400_call_history.xlsx    # 原始400电话工单数据（1200条）
│   └── knowledge_base.json      # 结构化知识库（61条提取知识）
├── static/                      # 静态资源
├── templates/                   # 页面模板
├── generate_sample_data.py      # 模拟数据生成脚本
├── kb_engine.py                 # 数据清洗与知识提取引擎
├── server.py                    # Web服务端
├── index.html                   # 前端界面
└── README.md
```

## 🚀 快速开始

### 环境要求

- Python 3.8+
- pip

### 安装依赖

```bash
pip install flask openpyxl pandas
```

### 启动服务

```bash
# 1. 生成模拟数据（可选，已包含示例数据）
python generate_sample_data.py

# 2. 执行知识提取
python kb_engine.py

# 3. 启动Web服务
python server.py
```

服务启动后访问 **http://localhost:8765**

## 📊 数据说明

| 项目 | 说明 |
|------|------|
| 原始数据量 | 1200条400电话工单 |
| 提取知识条目 | 61条标准化知识 |
| 分类体系 | 5大一级分类 |
| 覆盖产品线 | 7条 |

## 🔧 技术栈

- **后端**: Python + Flask
- **前端**: HTML + CSS + JavaScript (原生)
- **数据处理**: pandas + openpyxl
- **存储**: JSON 文件存储

## 📄 License

MIT
