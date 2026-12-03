"""Chiama un tool MCP di Unreal da riga di comando. Uso: mcp_call.py toolset tool '{json args}'"""
import json, sys, urllib.request
U = 'http://127.0.0.1:8000/mcp'
H = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
def post(body, sid=None):
    h = dict(H); 
    if sid: h['Mcp-Session-Id'] = sid
    r = urllib.request.urlopen(urllib.request.Request(U, json.dumps(body).encode(), h), timeout=600)
    return r.headers.get('Mcp-Session-Id'), r.read().decode()
sid, _ = post({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'cli', 'version': '1'}}})
try: post({'jsonrpc': '2.0', 'method': 'notifications/initialized'}, sid)
except Exception: pass
args = {'tool_name': sys.argv[2], 'arguments': json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}}
if sys.argv[1] != '-': args['toolset_name'] = sys.argv[1]
_, out = post({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': {'name': 'call_tool', 'arguments': args}}, sid)
d = json.loads(out)
for c in d.get('result', {}).get('content', []):
    t = c.get('text', '')
    try:
        j = json.loads(t); v = j.get('returnValue', j)
        print(v if isinstance(v, str) else json.dumps(v)[:20000])
    except Exception: print(t)
if 'error' in d: print('ERR', d['error'])
