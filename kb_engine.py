#!/usr/bin/env python3
"""400电话知识库 - 数据清洗与知识提取引擎"""
import pandas as pd
import json
import re
import os
from collections import Counter, defaultdict

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
KB_FILE = os.path.join(DATA_DIR, "knowledge_base.json")

def load_raw_data(filepath=None):
    if filepath is None:
        filepath = os.path.join(DATA_DIR, "400_call_history.xlsx")
    df = pd.read_excel(filepath)
    print(f"[加载] 原始数据 {len(df)} 条")
    return df

def clean_data(df):
    original_count = len(df)
    df = df.dropna(subset=["客户问题", "处理回复"])
    df["客户问题"] = df["客户问题"].astype(str).str.strip()
    df["处理回复"] = df["处理回复"].astype(str).str.strip()
    df = df[df["客户问题"].str.len() > 2]
    df = df[df["处理回复"].str.len() > 2]
    df["客户问题_clean"] = df["客户问题"].apply(lambda x: re.sub(r"（[^）]*）", "", x).replace("...", ""))
    df["处理回复_clean"] = df["处理回复"].apply(lambda x: re.sub(r"（[^）]*）", "", x))
    print(f"[清洗] {original_count} → {len(df)} 条（去除 {original_count - len(df)} 条无效数据）")
    return df

def extract_knowledge(df):
    knowledge_items = []
    seen_qa = set()
    for _, row in df.iterrows():
        q = row["客户问题_clean"]
        a = row["处理回复_clean"]
        qa_key = f"{q}|||{a}"
        if qa_key in seen_qa:
            continue
        seen_qa.add(qa_key)
        item = {
            "id": len(knowledge_items) + 1,
            "category": row["一级分类"],
            "subcategory": row["二级分类"],
            "product": row["涉及产品"],
            "question": q,
            "answer": a,
            "keywords": extract_keywords(q + " " + a),
            "frequency": 1,
            "source": "400电话工单",
            "last_updated": row["来电时间"] if isinstance(row["来电时间"], str) else str(row["来电时间"]),
        }
        knowledge_items.append(item)

    freq_map = Counter()
    for _, row in df.iterrows():
        freq_map[row["客户问题_clean"]] += 1
    for item in knowledge_items:
        item["frequency"] = freq_map.get(item["question"], 1)

    knowledge_items.sort(key=lambda x: x["frequency"], reverse=True)
    print(f"[提取] 去重后提取 {len(knowledge_items)} 条知识条目")
    return knowledge_items

def extract_keywords(text):
    stopwords = {"的", "了", "在", "是", "有", "和", "就", "不", "也", "都", "而", "及", "与", "这", "那", "你", "我", "他", "她", "它",
                 "吗", "呢", "吧", "啊", "么", "把", "被", "让", "给", "到", "从", "对", "为", "以", "要", "会", "能", "可以", "可", "什么",
                 "怎么", "怎样", "如何", "请问", "请", "谢谢", "好的", "嗯", "哦", "啊", "呀", "哈", "哪", "几", "多", "少", "个", "次"}
    words = re.findall(r'[\u4e00-\u9fff]{2,}', text)
    return list(set(w for w in words if w not in stopwords and len(w) >= 2))[:10]

def build_category_tree(knowledge_items):
    tree = defaultdict(lambda: defaultdict(list))
    for item in knowledge_items:
        tree[item["category"]][item["subcategory"]].append(item["id"])
    return {cat: dict(subs) for cat, subs in tree.items()}

def build_stats(df, knowledge_items):
    stats = {
        "total_records": len(df),
        "total_knowledge": len(knowledge_items),
        "category_dist": df["一级分类"].value_counts().to_dict(),
        "product_dist": df["涉及产品"].value_counts().to_dict(),
        "status_dist": df["处理状态"].value_counts().to_dict(),
        "satisfaction_dist": df["客户满意度"].value_counts().to_dict(),
        "top_questions": [{"q": item["question"], "freq": item["frequency"]} for item in knowledge_items[:20]],
        "monthly_trend": df.assign(月份=pd.to_datetime(df["来电时间"]).dt.to_period("M").astype(str)).groupby("月份").size().to_dict(),
    }
    return stats

def save_knowledge_base(knowledge_items, category_tree, stats):
    kb = {
        "version": "1.0",
        "updated_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
        "stats": stats,
        "category_tree": category_tree,
        "knowledge": knowledge_items,
    }
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(KB_FILE, "w", encoding="utf-8") as f:
        json.dump(kb, f, ensure_ascii=False, indent=2)
    print(f"[保存] 知识库已保存 → {KB_FILE}")
    return kb

def run_pipeline(filepath=None):
    df = load_raw_data(filepath)
    df = clean_data(df)
    knowledge_items = extract_knowledge(df)
    category_tree = build_category_tree(knowledge_items)
    stats = build_stats(df, knowledge_items)
    kb = save_knowledge_base(knowledge_items, category_tree, stats)
    print(f"\n✅ 知识库构建完成！")
    print(f"   - 原始工单: {stats['total_records']} 条")
    print(f"   - 知识条目: {stats['total_knowledge']} 条")
    print(f"   - 分类体系: {len(category_tree)} 个一级分类")
    return kb

if __name__ == "__main__":
    run_pipeline()
