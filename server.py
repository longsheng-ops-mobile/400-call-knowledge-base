#!/usr/bin/env python3
"""400电话智能知识库 - Web服务端"""
import json
import os
import re
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import math

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
KB_FILE = os.path.join(DATA_DIR, "knowledge_base.json")

def load_kb():
    with open(KB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def search_knowledge(kb, query, category=None, product=None, page=1, page_size=10):
    items = kb["knowledge"]
    if category:
        items = [i for i in items if i["category"] == category]
    if product:
        items = [i for i in items if i["product"] == product]
    if query:
        query_lower = query.lower()
        scored = []
        for item in items:
            score = 0
            text = (item["question"] + " " + item["answer"]).lower()
            if query_lower in item["question"].lower():
                score += 10
            if query_lower in item["answer"].lower():
                score += 5
            for kw in item.get("keywords", []):
                if query_lower in kw.lower() or kw.lower() in query_lower:
                    score += 3
            chars = set(query_lower)
            for c in chars:
                if c in text:
                    score += 0.5
            if score > 0:
                scored.append((score, item))
        scored.sort(key=lambda x: (-x[0], -x[1].get("frequency", 0)))
        items = [s[1] for s in scored]
    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": math.ceil(total / page_size) if total > 0 else 1,
        "items": items[start:end]
    }

class KBHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/search":
            self._handle_search(parsed)
        elif parsed.path == "/api/stats":
            self._handle_stats()
        elif parsed.path == "/api/categories":
            self._handle_categories()
        elif parsed.path == "/api/knowledge":
            self._handle_knowledge_list(parsed)
        elif parsed.path.startswith("/api/knowledge/"):
            self._handle_knowledge_detail(parsed)
        elif parsed.path == "/" or parsed.path == "/index.html":
            self._serve_html()
        else:
            super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)
        data = json.loads(body) if body else {}
        if parsed.path == "/api/knowledge":
            self._handle_add_knowledge(data)
        elif parsed.path == "/api/knowledge/update":
            self._handle_update_knowledge(data)
        elif parsed.path == "/api/knowledge/delete":
            self._handle_delete_knowledge(data)
        else:
            self._json_response({"error": "Not found"}, 404)

    def _handle_search(self, parsed):
        params = parse_qs(parsed.query)
        query = params.get("q", [""])[0]
        category = params.get("category", [None])[0]
        product = params.get("product", [None])[0]
        page = int(params.get("page", [1])[0])
        kb = load_kb()
        result = search_knowledge(kb, query, category, product, page)
        self._json_response(result)

    def _handle_stats(self):
        kb = load_kb()
        self._json_response(kb["stats"])

    def _handle_categories(self):
        kb = load_kb()
        self._json_response(kb["category_tree"])

    def _handle_knowledge_list(self, parsed):
        params = parse_qs(parsed.query)
        page = int(params.get("page", [1])[0])
        category = params.get("category", [None])[0]
        kb = load_kb()
        result = search_knowledge(kb, "", category, None, page, 20)
        self._json_response(result)

    def _handle_knowledge_detail(self, parsed):
        try:
            kid = int(parsed.path.split("/")[-1])
        except ValueError:
            self._json_response({"error": "Invalid ID"}, 400)
            return
        kb = load_kb()
        for item in kb["knowledge"]:
            if item["id"] == kid:
                self._json_response(item)
                return
        self._json_response({"error": "Not found"}, 404)

    def _handle_add_knowledge(self, data):
        kb = load_kb()
        max_id = max((i["id"] for i in kb["knowledge"]), default=0)
        new_item = {
            "id": max_id + 1,
            "category": data.get("category", "未分类"),
            "subcategory": data.get("subcategory", ""),
            "product": data.get("product", ""),
            "question": data.get("question", ""),
            "answer": data.get("answer", ""),
            "keywords": data.get("keywords", []),
            "frequency": 1,
            "source": "手动录入",
            "last_updated": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        kb["knowledge"].append(new_item)
        self._save_kb(kb)
        self._json_response({"success": True, "item": new_item})

    def _handle_update_knowledge(self, data):
        kb = load_kb()
        kid = data.get("id")
        for item in kb["knowledge"]:
            if item["id"] == kid:
                for k, v in data.items():
                    if k != "id":
                        item[k] = v
                item["last_updated"] = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M")
                self._save_kb(kb)
                self._json_response({"success": True, "item": item})
                return
        self._json_response({"error": "Not found"}, 404)

    def _handle_delete_knowledge(self, data):
        kb = load_kb()
        kid = data.get("id")
        kb["knowledge"] = [i for i in kb["knowledge"] if i["id"] != kid]
        self._save_kb(kb)
        self._json_response({"success": True})

    def _save_kb(self, kb):
        with open(KB_FILE, "w", encoding="utf-8") as f:
            json.dump(kb, f, ensure_ascii=False, indent=2)

    def _json_response(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _serve_html(self):
        html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
        with open(html_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(content.encode("utf-8"))

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    port = 8765
    server = HTTPServer(("0.0.0.0", port), KBHandler)
    print(f"🚀 智能知识库服务已启动: http://localhost:{port}")
    server.serve_forever()
