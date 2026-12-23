import json
import sys
from pathlib import Path

from app.agent import run_agent

url = sys.argv[1] if len(sys.argv) > 1 else "https://www.anthropic.com"
for event in run_agent(url):
    print(f"[{event['step']}/6] {event['name']}")
Path("agent_result.json").write_text(json.dumps(event, indent=2), encoding="utf-8")
print("Saved agent_result.json", event["metrics"])
