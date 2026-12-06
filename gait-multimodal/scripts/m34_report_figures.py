"""Build the combined report's Kuopio agreement chart on its stated 495 rows.

Uses ReportLab's scientific chart axes. SVG is retained alongside the PNG;
PNG conversion uses the Codex bundled Node/sharp runtime by default.
No analysis CSV or earlier Milestone 3 figure is modified.
"""
from pathlib import Path
import json
import os
import subprocess

import numpy as np
import pandas as pd
from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib import colors

ROOT = Path(__file__).resolve().parents[1]


def main():
    df = pd.read_csv(ROOT / 'reports/m3_kuopio_sagittal.csv')
    valid = df[np.isfinite(df['stride_err_pct'])].copy()
    assert len(valid) == 495
    camera = valid.stride_cam_s.to_numpy() * 1000
    reference = valid.stride_ref_s.to_numpy() * 1000
    mean = (camera + reference) / 2
    diff = camera - reference
    bias = float(diff.mean())
    lower, upper = bias - 1.96 * diff.std(), bias + 1.96 * diff.std()
    xmin = np.floor(mean.min() / 200) * 200
    xmax = np.ceil(mean.max() / 200) * 200
    ymin = np.floor(min(diff.min(), lower) / 200) * 200
    ymax = np.ceil(max(diff.max(), upper) / 200) * 200
    d = Drawing(720, 500)
    d.add(Rect(0,0,720,500,fillColor=colors.white,strokeColor=None))
    d.add(String(360, 478, 'Kuopio stride summary agreement', textAnchor='middle', fontName='Helvetica-Bold', fontSize=16))
    d.add(String(360, 458, '495 trials with a finite saved stride percentage error', textAnchor='middle', fontName='Helvetica', fontSize=11))
    p = LinePlot()
    p.x, p.y, p.width, p.height = 90, 88, 590, 330
    p.data = [list(zip(mean, diff)), [(xmin,bias),(xmax,bias)], [(xmin,lower),(xmax,lower)], [(xmin,upper),(xmax,upper)]]
    blue, red, green = [colors.HexColor(x) for x in ['#366F9B','#B52632','#2E7356']]
    p.lines[0].strokeColor = None
    p.lines[0].symbol = makeMarker('FilledCircle', size=3.5, fillColor=colors.HexColor('#719BB9'), strokeColor=None)
    for idx, color in [(1,red),(2,green),(3,green)]:
        p.lines[idx].strokeColor=color
        p.lines[idx].strokeWidth=1.5
        if idx > 1:p.lines[idx].strokeDashArray=[6,4]
    for axis, low, high in [(p.xValueAxis,xmin,xmax),(p.yValueAxis,ymin,ymax)]:
        axis.valueMin,axis.valueMax,axis.valueStep=low,high,200
        axis.labels.fontSize=10
        axis.visibleGrid=True
        axis.gridStrokeColor=colors.HexColor('#DFE4E8')
        axis.gridStrokeWidth=.5
    p.xValueAxis.joinAxisMode='bottom'
    p.yValueAxis.joinAxisMode='left'
    d.add(p)
    d.add(String(385, 48, 'Mean of camera and force plate stride summary (ms)', textAnchor='middle', fontSize=11))
    label = String(0,0,'Camera minus force plate (ms)',textAnchor='middle',fontSize=11)
    from reportlab.graphics.shapes import Group
    group=Group(label)
    # A transformed group uses explicit affine coordinates for a vertical axis title.
    group.transform=(0,1,-1,0,23,253);d.add(group)
    for y,color,text in [(441,red,f'Bias {bias:+.3f} ms'),(424,green,f'95% limits {lower:+.3f} to {upper:+.3f} ms')]:
        d.add(Line(94,y+3,120,y+3,strokeColor=color,strokeWidth=1.5))
        d.add(String(127,y,text,fontSize=10,fillColor=color))
    d.add(String(360, 15, 'Population SD convention; aligned short-window trial summaries', textAnchor='middle', fontSize=10, fillColor=colors.HexColor('#444444')))
    target=ROOT/'reports/figures/m34_kuopio_stride_agreement'
    renderSVG.drawToFile(d,str(target.with_suffix('.svg')))
    runtime=Path(os.environ['USERPROFILE'])/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
    node=runtime/'bin/node.exe'
    sharp=runtime/'node_modules/sharp'
    js=f"require({json.dumps(str(sharp))})({json.dumps(str(target.with_suffix('.svg')))},{{density:240}}).png().toFile({json.dumps(str(target.with_suffix('.png')))})"
    subprocess.run([str(node),'-e',js],check=True)
    print(json.dumps({'trials':len(valid),'bias_ms':bias,'loa_low_ms':lower,'loa_high_ms':upper,'figure':str(target.with_suffix('.png'))}))


if __name__=='__main__':main()
