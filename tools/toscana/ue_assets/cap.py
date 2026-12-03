"""Cattura viewport: cap.py out.png x y z pitch yaw"""
import sys, base64, json
from mcp_lib import *
m = MCP()
x, y, z, p, yw = map(float, sys.argv[2:7])
r = m.call('EditorToolset.EditorAppToolset', 'CaptureViewport', captureTransform={'location': {'x': x, 'y': y, 'z': z}, 'rotation': {'pitch': p, 'yaw': yw, 'roll': 0}, 'scale': {'x': 1, 'y': 1, 'z': 1}}, annotations={'gridSpacing': 0, 'gridExtent': 0, 'gridHeight': 0, 'maxLabelDistance': 0, 'classFilter': None, 'maxLabels': 0}, bShowUI=False)
img = r['image'] if 'image' in r else r
open(sys.argv[1], 'wb').write(base64.b64decode(img['data']))
print('ok', r.get('cameraFOV'))
