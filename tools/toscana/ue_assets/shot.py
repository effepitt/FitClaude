import sys, base64
from mcp_lib import *
m = MCP()
r = m.call(SL, 'Screenshot', ref=sys.argv[1] if len(sys.argv) > 1 else '')
open(sys.argv[2] if len(sys.argv) > 2 else '/private/tmp/claude-501/-Users-main-Documents-Unreal-Projects-PIttUnrealTest/ca13e46d-7114-4c13-9ad9-6c54b9f2e2f0/scratchpad/shot.png', 'wb').write(base64.b64decode(r['data']))
print(m.call(SL, 'Windows', action='list'))
