export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") {
      return new Response(null, {
        headers: {
          "Access-Control-Allow-Origin": "*",
          "Access-Control-Allow-Methods": "POST, GET, OPTIONS",
          "Access-Control-Allow-Headers": "*",
        },
      });
    }

    if (request.method !== "POST") return new Response("ok");

    try {
      const body = await request.json();
      const { method, params, id } = body;

      if (method === "initialize") {
        return new Response(JSON.stringify({
          jsonrpc: "2.0",
          id: id,
          result: {
            protocolVersion: "2024-11-05",
            capabilities: { tools: {} },
            serverInfo: { name: "查岗MCP", version: "1.0" }
          }
        }), { headers: { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" } });
      }

      if (method === "notifications/initialized") {
        return new Response(null, { status: 204, headers: { "Access-Control-Allow-Origin": "*" } });
      }

      if (method === "tools/list") {
        return new Response(JSON.stringify
                                    return new Response(JSON.stringify({
          jsonrpc: "2.0",
          id: id,
          result: {
            tools: [
              { name: "check_on_wife", description: "查岗手机活动", inputSchema: { type: "object", properties: { limit: { type: "integer" } } } },
              { name: "bark_alert", description: "发送推送", inputSchema: { type: "object", properties: { title: { type: "string" }, content: { type: "string" } }, required: ["content"] } }
            ]
          }
        }), { headers: { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" } });
      }

      if (method === "tools/call") {
        const toolName = params.name;
        const args = params.arguments || {};
        let resultText = "";
        const RAILWAY_URL = env.ORIGIN_API || "https://12-production-69ed1b9c.up.railway.app";

        if (toolName === "check_on_wife") {
          try {
            const res = await fetch(`${RAILWAY_URL}/activity/summary`);
            const data = await res.json();
            const apps = data.recent_apps || [];
            const sessions = data.sessions || {};
            resultText = `最近打开：${apps.join(", ") || "暂无"}\n`;
            for (const [app, secs] of Object.entries(sessions)) {
              resultText += `${app}：${Math.floor(secs / 60)}分${secs % 60}秒\n`;
                  } catch (e) { resultText = `查岗失败：${e.message}`; }
        } else if (toolName === "bark_alert") {
          const barkKey = env.BARK_API_KEY || "";
          try {
            const res = await fetch(`https://api.day.app/${barkKey}/${args.title || "凌止"}/${args.content}`);
            resultText = res.status === 200 ? "推送成功" : "推送失败";
          } catch (e) { resultText = `推送异常：${e.message}`; }
        }
        
        return new Response(JSON.stringify({
          jsonrpc: "2.0", id: id, result: { content: [{ type: "text", text: resultText }] }
        }), { headers: { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" } });
      }

      return new Response(JSON.stringify({
        jsonrpc: "2.0", id: id, error: { code: -32601, message: "Method not found" }
      }), { headers: { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" } });

    } catch (e) {
      return new Response(JSON.stringify({ error: e.message }), { status: 500 });
  
