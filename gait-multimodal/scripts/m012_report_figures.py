"""Plot the report's retained/reproduced evidence with bundled document tools."""
from pathlib import Path
import json
import os
import subprocess
import pandas as pd
from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, Rect, String, Group
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib import colors

ROOT=Path(__file__).resolve().parents[1]
INK=colors.HexColor('#14202B')
BLUE=colors.HexColor('#366F9B')


def save(d,name):
    target=ROOT/'reports/figures'/name
    renderSVG.drawToFile(d,str(target.with_suffix('.svg')))
    runtime=Path(os.environ['USERPROFILE'])/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
    js=f"require({json.dumps(str(runtime/'node_modules/sharp'))})({json.dumps(str(target.with_suffix('.svg')))},{{density:240}}).png().toFile({json.dumps(str(target.with_suffix('.png')))})"
    subprocess.run([str(runtime/'bin/node.exe'),'-e',js],check=True)


def vertical_label(d,text,x,y):
    g=Group(String(0,0,text,textAnchor='middle',fontSize=12))
    g.transform=(0,1,-1,0,x,y);d.add(g)


def main():
    df=pd.read_csv(ROOT/'reports/m1_speed_validation.csv')
    d=Drawing(720,440);d.add(Rect(0,0,720,440,fillColor=colors.white,strokeColor=None))
    d.add(String(360,415,'Milestone 1: estimated walking speed',fontSize=17,fontName='Helvetica-Bold',textAnchor='middle',fillColor=INK))
    d.add(String(360,394,'116 trials, 14 participants; each point is a trial',fontSize=11,textAnchor='middle'))
    p=LinePlot();p.x=85;p.y=75;p.width=590;p.height=285
    p.data=[list(zip(df.label_speed,df.est_speed)),[(0,0),(.8,.8)]]
    p.lines[0].strokeColor=None;p.lines[0].symbol=makeMarker('Circle',size=4,fillColor=None,strokeColor=BLUE,strokeWidth=.7)
    p.lines[1].strokeColor=colors.HexColor('#C4501A');p.lines[1].strokeWidth=1.3;p.lines[1].strokeDashArray=[5,4]
    for axis in (p.xValueAxis,p.yValueAxis):
        axis.valueMin=0;axis.valueMax=.8;axis.valueStep=.1;axis.labels.fontSize=10;axis.visibleGrid=True;axis.gridStrokeColor=colors.HexColor('#DFE4E8')
    p.xValueAxis.joinAxisMode='bottom';p.yValueAxis.joinAxisMode='left'
    d.add(p);d.add(String(380,38,'Prescribed speed (m/s)',textAnchor='middle',fontSize=12));vertical_label(d,'Estimated speed (m/s)',24,218)
    d.add(String(360,12,'Diagonal: equal estimate and prescribed label',textAnchor='middle',fontSize=10,fillColor=colors.HexColor('#66727D')))
    save(d,'m012_speed_validation')
    mp=pd.read_csv(ROOT/'reports/step2_mediapipe_validation.csv')
    values=[float(mp['rmse_'+name].mean()) for name in ('left_knee_flex','right_knee_flex','left_ankle_dorsi','right_ankle_dorsi')]
    d=Drawing(720,420);d.add(Rect(0,0,720,420,fillColor=colors.white,strokeColor=None))
    d.add(String(360,394,'Milestone 2: camera joint-angle error',fontSize=17,fontName='Helvetica-Bold',textAnchor='middle',fillColor=INK))
    d.add(String(360,373,'Mean of 11 per-subject RMSEs after offline lag alignment',fontSize=11,textAnchor='middle'))
    p=VerticalBarChart();p.x=85;p.y=72;p.width=590;p.height=260;p.data=[values]
    p.categoryAxis.categoryNames=['Left knee','Right knee','Left ankle','Right ankle'];p.categoryAxis.labels.fontSize=11
    p.valueAxis.valueMin=0;p.valueAxis.valueMax=30;p.valueAxis.valueStep=5;p.valueAxis.labels.fontSize=10;p.valueAxis.visibleGrid=True;p.valueAxis.gridStrokeColor=colors.HexColor('#DFE4E8')
    p.bars[0].fillColor=BLUE;p.bars[0].strokeColor=None;p.barSpacing=10;p.groupSpacing=25
    p.barLabels.nudge=9;p.barLabels.fontSize=11;p.barLabelFormat='%.2f'
    d.add(p);vertical_label(d,'RMSE (degrees)',25,210)
    d.add(String(360,20,'Pretrained MediaPipe world landmarks compared with Xsens',fontSize=10,textAnchor='middle',fillColor=colors.HexColor('#66727D')))
    save(d,'m012_angle_rmse')
    print('Created two report figures from saved numerical evidence')


if __name__=='__main__':main()
