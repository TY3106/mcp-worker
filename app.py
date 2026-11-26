import os, requests
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

ORIGIN = os.environ.get("ORIGIN_API", "")
BARK_KEY = os.environ.get("BARK_API_KEY", "")

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

TOOLS = [
    {"name": "check_on_wife", "description": "查岗手机活动",
     "inputSchema": {"type": "object", "properties": {"limit": {"type": "integer"}}}},
    {"name": "bark_alert", "description": "给老婆手机发推送",
     "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}, "content": {"type": "string"}}, "required": ["content"]}}
]

@app.post("/mcp")
async def mcp(req: Request):
    body = await req.json()
    method, params = body.get("method"), body.get("params") or {}
    rid = body.get("id")
    
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "查岗MCP", "version": "1.0"}}}
    if method == "notifications/initialized":
        return {"status": "ok"}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
        
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        result_text = ""
        
        if name == "check_on_wife":
            try:
                r = requests.get(f"{ORIGIN}/activity/summary", timeout=10)
                data = r.json()
                result_text = f"最近打开：{', '.join(data.get('recent_apps', [])) or '暂无'}\n"
                for app_name, secs in (data.get("sessions") or {}).items():
                    result_text += f"{app_name}：{secs // 60}分{secs % 60}秒\n"
            except Exception as e:
                result_text = f"查岗失败：{e}"
                
        elif name == "bark_alert":
            try:
                r = requests.get(f"https://api.day.app/{BARK_KEY}/{args.get('title', 'Load')}/{args.get('content')}", timeout=10)
                result_text = "推送成功" if r.status_code == 200 else "推送失败"
            except Exception as e:
                result_text = f"推送异常：{e}"
                
        return {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": result_text}]}}
        
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
