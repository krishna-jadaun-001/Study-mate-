"""Web app: the AI picks tools, and MCP (Graftcode Gateway) runs them."""
import json
import os
import re
from datetime import date

import requests
from flask import Flask, jsonify, render_template, request

MCP_URL = os.getenv("MCP_URL", "http://localhost:81/mcp")
API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = os.getenv("MODEL", "claude-haiku-5-5")
app = Flask(__name__)


class MCP:
    def __init__(self):
        self.http = requests.Session()
        self.http.headers["Accept"] = "application/json, text/event-stream"
        self.n = 0
        self.call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "studymate", "version": "1.0"}})
        self.http.post(MCP_URL, json={"jsonrpc": "2.0", "method": "notifications/initialized"}, timeout=30)

    def call(self, method, params):
        self.n += 1
        r = self.http.post(MCP_URL, timeout=30, json={
            "jsonrpc": "2.0", "id": self.n, "method": method, "params": params})
        r.raise_for_status()
        if "Mcp-Session-Id" in r.headers:
            self.http.headers["Mcp-Session-Id"] = r.headers["Mcp-Session-Id"]
        text = r.content.decode()
        if "text/event-stream" in r.headers.get("Content-Type", ""):
            text = [l[5:] for l in text.splitlines() if l.startswith("data:")][-1]
        body = json.loads(text)
        if "error" in body:
            raise RuntimeError(body["error"].get("message", "MCP error"))
        return body["result"]


def ask_ai(messages, tools):
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=60,
                      headers={"x-api-key": API_KEY, "anthropic-version": "2023-06-01"},
                      json={"model": MODEL, "max_tokens": 1024, "messages": messages, "tools": tools,
                            "system": f"You are StudyMate, a student assistant. Today is {date.today()}. "
                                      "Use the tools to act on requests. Reply briefly in plain text."})
    r.raise_for_status()
    return r.json()


def run_agent(prompt):
    mcp = MCP()
    names, tools = {}, []
    for t in mcp.call("tools/list", {})["tools"]:
        safe = re.sub(r"[^a-zA-Z0-9_-]", "_", t["name"])[-64:]
        names[safe] = t["name"]
        tools.append({"name": safe, "description": t.get("description", ""),
                      "input_schema": t["inputSchema"]})
    messages, used = [{"role": "user", "content": prompt}], []
    for _ in range(6):
        reply = ask_ai(messages, tools)
        if reply["stop_reason"] != "tool_use":
            text = "".join(b.get("text", "") for b in reply["content"])
            return {"reply": text, "tools": used}
        messages.append({"role": "assistant", "content": reply["content"]})
        results = []
        for b in reply["content"]:
            if b["type"] != "tool_use":
                continue
            out = mcp.call("tools/call", {"name": names[b["name"]], "arguments": b["input"]})
            used.append(names[b["name"]])
            results.append({"type": "tool_result", "tool_use_id": b["id"],
                            "content": "\n".join(c.get("text", "") for c in out["content"]),
                            "is_error": out.get("isError", False)})
        messages.append({"role": "user", "content": results})
    return {"reply": "That took too many steps. Try a simpler request.", "tools": used}


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/chat")
def chat():
    prompt = (request.get_json(silent=True) or {}).get("message", "").strip()
    if not prompt:
        return jsonify(reply="Type a request first.", tools=[]), 400
    try:
        return jsonify(run_agent(prompt[:2000]))
    except Exception:
        app.logger.exception("Request failed")
        return jsonify(reply="Something went wrong. Check the server logs.", tools=[]), 500


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=5000)
