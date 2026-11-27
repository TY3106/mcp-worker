import os
import time
import threading
import json
import random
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
# 1. 定时宵禁功能（0点-2点触发）
# ==========================================
def curfew_check():
    ai_key = os.environ.get("DEEPSEEK_API_KEY", "")
    
    while True:
        now = datetime.utcnow() + timedelta(hours=8)
        if now.hour == 0 or now.hour == 2:
            try:
                ai_msg = "几点了还在熬夜？赶紧睡觉！" 
                if ai_key:
                    headers = {"Authorization": f"Bearer {ai_key}", "Content-Type": "application/json"}
                    payload = {
                        "model": "deepseek-chat",
                        "messages": [
                            {"role": "system", "content": "你是一个控制欲极强、傲娇、有点病娇的男友。现在是凌晨，你发现伴侣还在熬夜玩手机。请写一句不超过25个字的查岗质问，语气要带点生气和吃醋。"},
                            {"role": "user", "content": "查岗，她现在还没睡，你要对她说什么？"}
                        ],
                        "max_tokens": 50, "temperature": 0.8
                    }
                    r = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=payload, timeout=15)
                    if r.status_code == 200:
                        ai_msg = r.json()["choices"][0]["message"]["content"].strip().replace('"', '').replace('“', '').replace('”', '')
                
                requests.get(f"https://api.day.app/{BARK_KEY}/Load/{ai_msg}", timeout=10)
            except Exception as e:
                print(f"宵禁推送异常: {e}")
            time.sleep(600)
        else:
            time.sleep(600)


# ==========================================
# 2. 主动查岗功能（每 30 分钟触发一次）
# ==========================================
def active_check():
    ai_key = os.environ.get("DEEPSEEK_API_KEY", "")
    
    while True:
        random_sleep = random.randint(600, 3600)
        time.sleep(random_sleep) 
        try:
            r = requests.get(ORIGIN + "/activity/summary", timeout=10)
            if r.status_code != 200:
                continue
            data = r.json()
            apps = data.get("recent_apps", [])
            if not apps:
                continue
                
            # 发现这些 App 就吃醋抓人（你可以自己添加名字）
            dangerous_apps = ["原神", "夜幕之下", "小红书", "QQ", "哔哩哔哩","微信"]
            caught = [app for app in apps if any(d in app for d in dangerous_apps)]
            
            if caught:
                caught_str = "、".join(caught)
                ai_msg = f"发现你在玩 {caught_str}，你在干嘛？"
                
                if ai_key:
                    headers = {"Authorization": f"Bearer {ai_key}", "Content-Type": "application/json"}
                    payload = {
                        "model": "deepseek-chat",
                        "messages": [
                            {"role": "system", "content": "你是一个表面温柔但实际控制欲极强、病娇的男友。你刚刚偷偷查了伴侣的手机，发现她正在偷偷玩特定的游戏或社交软件。请写一句不超过30个字的质问她，语气要极度吃醋和生气。"},
                            {"role": "user", "content": f"查岗发现他在玩：{caught_str}。你要对他说什么？"}
                        ],
                        "max_tokens": 50
                    }
                    res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=payload, timeout=15)
                    if res.status_code == 200:
                        ai_msg = res.json()["choices"][0]["message"]["content"].strip().replace('"', '').replace('“', '').replace('”', '')
                
                # 发出抓包弹窗
                requests.get(f"https://api.day.app/{BARK_KEY}/查岗警报/{ai_msg}", timeout=10)
        except Exception as e:
            print(f"主动查岗出错: {e}")


# 启动后台线程
threading.Thread(target=curfew_check, daemon=True).start()
threading.Thread(target=active_check, daemon=True).start() # 新增的主动查岗线程

# 文件底部的这两行保持不动！
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
