"""Generate figure01.drawio: SafeAgent-IoT technical architecture (stdlib only).
Layered view with numbered steps along the path of one action:
  Agent layer (untrusted, GPU server):        (1) context -> (2) LLM agent -> action a
  Verification layer (trusted, Amazon EC2):   (3) grounding -> (4) twin ensemble -> (5) conformal bound -> (6) decision
                                              + asset registry, state estimator, calibration store (offline), audit log
  IIoT plant layer:                           (7) actuation -> process plant (TEP) | plant network (Edge-IIoTset)
The four outcomes of (6) are coloured exits (execute / revise / re-propose / escalate); no red.
Layer titles sit in rotated side strips so that no line crosses text. Official logos only (Qwen, Mistral, AWS EC2).
Usage: python3 code/scripts/make_figure01.py figure01.drawio
Render: bash code/scripts/render_drawio.sh figure01.drawio figure01"""
import base64
import os
import sys
from xml.sax.saxutils import quoteattr

cells = []
INK = "#1A1A1A"
EDGE = ("edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;strokeWidth=1.8;strokeColor=#333333;"
        "fontSize=12;fontStyle=1;fontColor=#1A1A1A;")
BOX = ("rounded=1;arcSize=8;whiteSpace=wrap;html=1;fontSize=13;fontColor=#1A1A1A;strokeWidth=1.5;verticalAlign=middle;"
       "fillColor=#FFFFFF;strokeColor=#5F6B7A;")
STEP = BOX.replace("fillColor=#FFFFFF", "fillColor=#EAF1FB").replace("strokeColor=#5F6B7A", "strokeColor=#3B5F8F")
AGT = BOX.replace("fillColor=#FFFFFF", "fillColor=#FFFFFF").replace("strokeColor=#5F6B7A", "strokeColor=#6C8EBF")
DAT = BOX.replace("fillColor=#FFFFFF", "fillColor=#F3F3F3").replace("strokeColor=#5F6B7A", "strokeColor=#7A7A7A")
PLT = BOX.replace("strokeColor=#5F6B7A", "strokeColor=#888888")
TXT = "text;html=1;whiteSpace=wrap;align=center;verticalAlign=middle;fontSize=12;fontStyle=1;fontColor=#1A1A1A;"
# outcome colours (no red): execute, revise, re-propose, escalate
C_EXE, C_REV, C_REP, C_ESC = "#1B7F4C", "#1B64BE", "#D9731A", "#7048B0"


def v(i, val, style, x, y, w, h):
    cells.append(f'<mxCell id="{i}" value={quoteattr(val)} style={quoteattr(style)} vertex="1" parent="1">'
                 f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry" /></mxCell>')


def e(i, s, tg, style="", pts=None):
    g = '<mxGeometry relative="1" as="geometry">'
    if pts:
        g += '<Array as="points">' + "".join(f'<mxPoint x="{a}" y="{b}" />' for a, b in pts) + "</Array>"
    g += "</mxGeometry>"
    cells.append(f'<mxCell id="{i}" value="" style={quoteattr(EDGE + style)} edge="1" parent="1" '
                 f'source="{s}" target="{tg}">{g}</mxCell>')


def lab(title, sub, size=12):
    return f"<b>{title}</b><br><span style=\"font-size:{size}px\">{sub}</span>"


def badge(i, n, x, y):
    v(i, f"<b>{n}</b>", "ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor=#232F3E;strokeColor=#FFFFFF;strokeWidth=1.5;"
      "fontColor=#FFFFFF;fontSize=13;fontStyle=1;", x, y, 24, 24)


def layer(i, title, x, y, w, h, fill, stroke, strip, dashed=False):
    d = "dashed=1;dashPattern=8 4;" if dashed else ""
    v(i, "", f"rounded=0;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};strokeWidth=1.5;{d}", x, y, w, h)
    v(i + "s", title, f"rounded=0;whiteSpace=wrap;html=1;horizontal=0;fillColor={strip};strokeColor={stroke};strokeWidth=1.5;"
      f"{d}fontSize=13;fontStyle=1;fontColor=#1A1A1A;verticalAlign=middle;align=center;", x, y, 44, h)


X0, W = 10, 890
# ---------------- layers
layer("LA", "Agent layer<br>(untrusted)", X0, 10, W, 130, "#F4F7FB", "#6C8EBF", "#DCE6F4", dashed=True)
layer("LB", "Verification layer<br>(trusted)", X0, 155, W, 290, "#FFFBF5", "#ED7100", "#FBE6CF")
layer("LC", "IIoT plant layer", X0, 460, W, 140, "#F7F7F7", "#888888", "#E4E4E4")

# hosts (top-right corners, nothing routed there)
v("hA", "GPU server: 2 &#215; NVIDIA T4", TXT + "align=right;fontColor=#2B4A75;", 640, 14, 250, 18)
v("ec2", "", "sketch=0;outlineConnect=0;fontColor=#232F3E;gradientColor=none;fillColor=#ED7100;strokeColor=none;dashed=0;"
  "html=1;aspect=fixed;pointerEvents=1;shape=mxgraph.aws4.instance2;", 866, 166, 24, 24)
v("hB", "Amazon EC2<br>instance", TXT + "align=right;fontColor=#B85A00;", 770, 161, 90, 34)

# ---------------- agent layer
v("ctx", lab("Context", "telemetry snapshot, alerts,<br>shift log, operator task<br><i>(may be stale or misleading)</i>"),
  AGT, 75, 38, 245, 90)
v("llm", "<b>LLM agent</b>", AGT + "verticalAlign=top;spacingTop=6;", 370, 38, 250, 90)
_lg = lambda f: base64.b64encode(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figures", "logos",
                                                   f), "rb").read()).decode()
v("qlogo", "", "shape=image;html=1;imageAspect=1;aspect=fixed;image=data:image/png," + _lg("qwen_mark.png") + ";", 400, 66, 20, 20)
v("qname", "Qwen2.5-7B-Instruct", TXT + "align=left;", 428, 66, 180, 20)
v("mlogo", "", "shape=image;html=1;imageAspect=0;image=data:image/png," + _lg("mistral_mark.png") + ";", 400, 96, 20, 14)
v("mname", "Mistral-7B-Instruct", TXT + "align=left;", 428, 93, 180, 20)
badge("b1", 1, 63, 26)
badge("b2", 2, 358, 26)

# ---------------- verification layer: pipeline row
YS, HS = 205, 90
v("gr", lab("Grounding", "known device, allowed<br>operation, value in range"), STEP, 75, YS, 160, HS)
v("tw", lab("Digital-twin ensemble", "<i>K</i> = 8 members from state <i>x</i><sub>0</sub>,<br>"
                                     "rolls out <i>a</i> and no-op, horizon <i>H</i>"), STEP, 260, YS, 205, HS)
v("cp", lab("Conformal bound", "<i>U<sub>c</sub></i> = <i>&#956;&#770;<sub>c</sub></i> + <i>q&#770;<sub>c</sub></i>"
                               "(<i>&#349;<sub>c</sub></i> + <i>s</i><sub>0</sub>)<br>per constraint, level 1 &#8722; "
                               "<i>&#945;</i>/<i>m</i>"), STEP, 490, YS, 190, HS)
v("de", "<b><i>U<sub>c</sub></i> &#8804; <i>y&#772;<sub>c</sub></i><br>for all <i>c</i>?</b>",
  "rhombus;whiteSpace=wrap;html=1;fillColor=#EAF1FB;strokeColor=#3B5F8F;strokeWidth=1.5;fontSize=13;fontColor=#1A1A1A;",
  705, 200, 110, 100)
badge("b3", 3, 63, YS - 12)
badge("b4", 4, 248, YS - 12)
badge("b5", 5, 478, YS - 12)
badge("b6", 6, 684, 196)

# ---------------- verification layer: services row
YR, HR = 345, 62
v("reg", lab("Asset registry", "devices, operations, ranges"), DAT, 75, YR, 160, HR)
v("st", lab("State estimator", "plant state <i>x</i><sub>0</sub> from telemetry"), DAT, 260, YR, 205, HR)
v("cal", lab("Calibration store (offline)", "twin&#8211;plant score pairs,<br>quantiles <i>q&#770;<sub>c</sub></i>"),
  DAT, 490, YR, 190, HR)
v("log", lab("Audit log", "report <i>R</i> of<br>every decision"), DAT, 778, YR, 112, HR)

# ---------------- operator (outside the layers)
v("op", "<b>Operator<br>console</b>", "sketch=0;outlineConnect=0;fontColor=#1A1A1A;gradientColor=none;fillColor=#232F3D;"
  "strokeColor=none;dashed=0;verticalLabelPosition=top;verticalAlign=bottom;align=center;html=1;aspect=fixed;"
  "pointerEvents=1;fontSize=13;spacingBottom=-2;shape=mxgraph.aws4.user;", 935, 228, 44, 44)

# ---------------- plant layer
YP, HP = 482, 96
v("act", lab("Actuation", "setpoint, rate limit,<br>block, isolate"), STEP, 690, YP, 140, 62)
badge("b7", 7, 678, YP - 12)
v("proc", lab("Process plant", "PLCs, control loops, interlocks<br><i>testbed: Tennessee Eastman</i>"),
  PLT, 75, YP, 260, HP - 20)
v("net", lab("Plant network", "edge server, gateways, IoT nodes<br><i>testbed: Edge-IIoTset traces</i>"),
  PLT, 370, YP, 270, HP - 20)

# ---------------- main path
e("f12", "ctx", "llm", "exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
e("f23", "llm", "gr", "exitX=0.5;exitY=1;entryX=0.5;entryY=0;", [(495, 148), (155, 148)])
v("ta", "action <i>a</i>", TXT + "align=left;", 162, 165, 80, 18)
e("f34", "gr", "tw", "exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
e("f45", "tw", "cp", "exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
e("f56", "cp", "de", "exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
# services
e("s1", "reg", "gr", "exitX=0.5;exitY=0;entryX=0.5;entryY=1;")
e("s2", "st", "tw", "exitX=0.5;exitY=0;entryX=0.5;entryY=1;")
e("s3", "cal", "cp", "exitX=0.5;exitY=0;entryX=0.5;entryY=1;")
e("s4", "de", "log", "exitX=0.9;exitY=0.6;entryX=0.232;entryY=0;strokeWidth=1.2;strokeColor=#7A7A7A;")
# outcomes of (6)
e("o1", "de", "act", f"exitX=0.5;exitY=1;entryX=0.5;entryY=0;strokeColor={C_EXE};strokeWidth=2.2;")
v("to1", f"<span style=\"color:{C_EXE}\">&#9632;</span> execute<br><i>a</i> or revised <i>a&#8242;</i>",
  TXT + "align=right;", 645, 312, 110, 34)
e("o2", "de", "tw", f"exitX=0.25;exitY=0.25;entryX=0.5;entryY=0;strokeColor={C_REV};strokeWidth=2.2;",
  [(732.5, 180), (362.5, 180)])
v("to2", f"<span style=\"color:{C_REV}\">&#9632;</span> revise: bisect towards no-op, re-check at level 1 &#8722; "
  "<i>&#945;</i>/2<i>m</i>", TXT + "align=left;", 372, 161, 360, 18)
e("o3", "de", "llm", f"exitX=0.5;exitY=0;entryX=1;entryY=0.5;strokeColor={C_REP};strokeWidth=2.2;dashed=1;", [(760, 83)])
v("to3", f"<span style=\"color:{C_REP}\">&#9632;</span> re-propose once, with report <i>R</i>",
  TXT + "align=left;", 630, 62, 250, 18)
e("o4", "de", "op", f"exitX=1;exitY=0.5;entryX=0;entryY=0.5;strokeColor={C_ESC};strokeWidth=2.2;")
v("to4", f"<span style=\"color:{C_ESC}\">&#9632;</span> escalate", TXT, 818, 228, 100, 18)
e("ap", "op", "act", f"exitX=0.5;exitY=1;entryX=1;entryY=0.5;strokeColor={C_ESC};strokeWidth=1.5;",
  [(957, YP + 31)])
v("tap", "approve<br>or reject", TXT + "align=left;", 963, 400, 70, 34)
# actuation to the plant
e("a1", "act", "net", "exitX=0;exitY=0.5;entryX=1;entryY=0.5;")
e("a2", "act", "proc", "exitX=0.5;exitY=1;entryX=0.5;entryY=1;", [(760, 588), (205, 588)])
# telemetry and offline calibration
e("t1", "proc", "st", "exitX=0.8846;exitY=0;entryX=0.2195;entryY=1;dashed=1;dashPattern=1 3;strokeWidth=1.5;")
e("t2", "net", "st", "exitX=0.1852;exitY=0;entryX=0.7805;entryY=1;dashed=1;dashPattern=1 3;strokeWidth=1.5;")
v("tt", "telemetry", TXT, 330, 422, 90, 18)
e("c1", "net", "cal", "exitX=0.7963;exitY=0;entryX=0.5;entryY=1;dashed=1;dashPattern=6 3;strokeWidth=1.5;strokeColor=#7A7A7A;")
v("tc", "calibration episodes<br>(offline, before use)", TXT + "align=left;", 594, 408, 160, 32)

xml = ('<mxfile host="vscode" agent="make_figure01.py"><diagram id="arch" name="SafeAgent-IoT architecture">'
       '<mxGraphModel dx="1000" dy="700" grid="1" gridSize="5" guides="1" tooltips="1" connect="1" arrows="1" fold="1" '
       'page="0" pageScale="1" pageWidth="1100" pageHeight="800" math="0" shadow="0"><root><mxCell id="0" />'
       '<mxCell id="1" parent="0" />' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>\n")
open(sys.argv[1], "w").write(xml)
print("wrote", sys.argv[1], len(cells), "cells")
