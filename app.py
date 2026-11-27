import os
import time
import threading
import json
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
# ==========================================
# 定时宵禁功能（AI 实时生成话术）
# ==========================================
def curfew_check():
    # 获取大模型 Key
    ai_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not ai_key:
        print("未配置 DEEPSEEK_API_KEY，无法生成 AI 话术")
    
    while True:
        now = datetime.utcnow() + timedelta(hours=8)
        
        # 如果是凌晨 0 点或 1 点
        if now.hour == 0 or now.hour == 2:
            try:
                # 1. 请求大模型生成一句病娇查岗的话
                ai_msg = "几点了还在熬夜？赶紧睡觉！" # 默认兜底话术
                
                if ai_key:
                    headers = {
                        "Authorization": f"Bearer {ai_key}",
                        "Content-Type": "application/json"
                    }
                    payload = {
                        "model": "deepseek-chat",
                        "messages": [
                            {"role": "system", "content": "你是一个控制欲极强、傲娇、有点病娇的男友。现在是凌晨，你发现伴侣还在熬夜玩手机。请写一句不超过25个字的查岗质问，语气要带点生气和吃醋，不要标点符号以外的多余解释。"},
                            {"role": "user", "content": "查岗，她现在还没睡，你要对他她什么？"}
                        ],
                        "max_tokens": 50,
                        "temperature": 0.8
                    }
                    # 发送请求到大模型
                    r = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=payload, timeout=15)
                    if r.status_code == 200:
                        ai_msg = r.json()["choices"][0]["message"]["content"].strip()
                        # 简单清理一下可能带的引号
                        ai_msg = ai_msg.replace('"', '').replace('“', '').replace('”', '')
                    else:
                        print("AI 接口调用失败:", r.text)

                # 2. 把 AI 生成的话发到 Bark 弹窗
                # 注意：URL 里的中文和特殊字符需要 encode，但 Bark 通常能自动处理，保险起见直接用即可
                bark_url = f"https://api.day.app/{BARK_KEY}/Load/{ai_msg}"
                requests.get(bark_url, timeout=10)
                
            except Exception as e:
                print(f"定时推送异常: {e}")
                
            # 发送后停 1 小时，防止重复轰炸
            time.sleep(600)
        else:
            # 其他时间每 10 分钟检查一次
            time.sleep(600)

# 启动后台线程
threading.Thread(target=curfew_check, daemon=True).start()

# 文件底部的这两行保持不动
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
