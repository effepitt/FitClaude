import json, urllib.request, re, time
U = 'http://127.0.0.1:8000/mcp'
H = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
class MCP:
    def __init__(self):
        self.sid = None; self.i = 1
        self.sid, _ = self._post({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'cli', 'version': '1'}}})
        try: self._post({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
        except Exception: pass
    def _post(self, body):
        h = dict(H)
        if self.sid: h['Mcp-Session-Id'] = self.sid
        r = urllib.request.urlopen(urllib.request.Request(U, json.dumps(body).encode(), h), timeout=900)
        return r.headers.get('Mcp-Session-Id') or self.sid, r.read().decode()
    def call(self, toolset, tool, **args):
        self.i += 1
        a = {'tool_name': tool, 'arguments': args}
        if toolset: a['toolset_name'] = toolset
        _, out = self._post({'jsonrpc': '2.0', 'id': self.i, 'method': 'tools/call', 'params': {'name': 'call_tool', 'arguments': a}})
        d = json.loads(out)
        if 'error' in d: raise RuntimeError(d['error'])
        t = d['result']['content'][0].get('text', '') if d['result'].get('content') else ''
        try:
            j = json.loads(t); return j.get('returnValue', j) if isinstance(j, dict) else j
        except Exception: return t
SL = 'SlateInspectorToolset.SlateInspectorToolset'
def snap(m, ref='', depth=60): return m.call(SL, 'Snapshot', ref=ref, maxDepth=depth)
def find(s, pattern):
    return [(mm.group(0), re.search(r'\[ref=(\w+)\]', mm.group(0)).group(1)) for mm in re.finditer(r'^.*' + pattern + r'.*\[ref=\w+\].*$', s, re.M)]
