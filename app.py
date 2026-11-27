import os
import time
import threading
from datetime import datetime, timedelta
import requests
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import uvicorn


ORIGIN = os.environ.get("ORIGIN_API", "")
BARK_KEY = os.environ.get("BARK_API_KEY", "")

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.post("/mcp")
async def mcp(req: Request):
    b = await req.json()
    m = b.get("method")
    p = b.get("params") or {}
    r = b.get("id")
    if m == "initialize": return {"jsonrpc": "2.0", "id": r, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "MCP", "version": "1.0"}}}
    if m == "tools/list": return {"jsonrpc": "2.0", "id": r, "result": {"tools": [{"name": "check_on_wife", "description": "查岗", "inputSchema": {"type": "object"}}, {"name": "bark_alert", "description": "推送", "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}, "content": {"type": "string"}}, "required": ["content"]}}]}}
    if m != "tools/call": return {"jsonrpc": "2.0", "id": r, "error": {"code": -32601, "message": "Method not found"}}
    n = p.get("name")
    a = p.get("arguments") or {}
    res = ""
    if n == "check_on_wife":
        try:
            d = requests.get(ORIGIN + "/activity/summary", timeout=10).json()
            res = "最近打开：" + (", ".join(d.get("recent_apps", [])) or "暂无") + "\n"
            for k, v in (d.get("sessions") or {}).items(): res += k + "：" + str(v // 60) + "分" + str(v % 60) + "秒\n"
        except Exception as e: res = "查岗失败：" + str(e)
    elif n == "bark_alert":
        try:
            url = "https://api.day.app/" + BARK_KEY + "/" + str(a.get("title", "Load")) + "/" + str(a.get("content"))
            res = "推送成功" if requests.get(url, timeout=10).status_code == 200 else "推送失败"
        except Exception as e: res = "推送异常：" + str(e)
    return {"jsonrpc": "2.0", "id": r, "result": {"content": [{"type": "text", "text": res}]}}

# ==========================================
# 定时宵禁功能（0点-2点触发）
# ==========================================
def curfew_check():
    while True:
        # 获取中国时间（UTC +8）
        now = datetime.utcnow() + timedelta(hours=8)
        
        # 如果是凌晨 0 点或 1 点
        if True:
            try:
                url = f"https://api.day.app/{BARK_KEY}/Load/几点了还在熬夜？赶紧睡觉！"
                requests.get(url, timeout=10)
            except Exception:
                pass
            # 发送后停 1 小时，防止同一小时内重复发送
            time.sleep(3600)
        else:
            # 其他时间每 10 分钟检查一次
            time.sleep(600)

# 启动后台线程来跑这个死循环
threading.Thread(target=curfew_check, daemon=True).start()

# ⬇️ 注意：这最后两行必须在文件的最下面！
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
