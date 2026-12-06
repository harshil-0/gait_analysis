"""Build the shareable Word report from the combined Milestone 3/4 Markdown.

Use the Codex bundled Python (python-docx, lxml, Pillow). MathML is converted
to native editable Office math using Microsoft's installed MML2OMML stylesheet.
The supplied scientific figures are embedded rather than linked externally.
The retained Milestone 6 Word report supplies the page system, styles, title
components, table properties and footer pattern. The Markdown is the maintained
content source; this builder changes neither the reference nor analysis results.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
from pathlib import Path
import hashlib
import re
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from lxml import etree
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
REPORTS=ROOT/'reports'
SOURCE=REPORTS/'Milestones_3_and_4_Report.md'
OUTPUT=REPORTS/'Milestones_3_and_4_Report.docx'
REFERENCE=REPORTS/'Milestone6_Camera_IMU_Report.docx'
XSL=Path('C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL')
COMPONENTS={}


# Small explicit MathML vocabulary. These expressions correspond to the numbered
# LaTeX blocks in the Markdown; no raw LaTeX is inserted into the Word document.
def tag(name,*children,**attrs):
    attributes=''.join(f' {key}="{escape(str(value))}"' for key,value in attrs.items())
    return f'<{name}{attributes}>'+''.join(children)+f'</{name}>'
def I(text,normal=False):return tag('mi',escape(text),**({'mathvariant':'normal'} if normal else {}))
def O(text):return tag('mo',escape(text))
def N(text):return tag('mn',escape(str(text)))
def R(*x):return tag('mrow',*x)
def SUB(x,y):return tag('msub',x,y)
def SUP(x,y):return tag('msup',x,y)
def FR(x,y):return tag('mfrac',x,y)
def V(x,y):return SUB(I(x),I(y))
def P(x):return R(O('('),x,O(')'))
def ABS(x):return R(O('|'),x,O('|'))
def NORM(x):return R(O('‖'),x,O('‖'))
def SQ(x):return tag('msqrt',x)
def BAR(x):return tag('mover',x,O('¯'))
def FN(name,x):
    variables={'dF':('d','F'),'dT':('d','T'),'xF':('x','F'),'xP':('x','P'),'xT':('x','T'),
               'Fc':('F','c'),'Fz':('F','z'),'yankle':('y','ankle'),'ypelvis':('y','pelvis')}
    symbol=V(*variables[name]) if name in variables else I(name,True)
    return R(symbol,P(x))
def SUM(index,upper,body):return R(tag('munderover',O('∑'),index,upper),body)
def SEP():return tag('mspace',width='1em')


def equations():
    eq={}
    eq['E01']=R(V('c','t'),O('='),FR(N(1),ABS(V('J','t'))),SUM(R(I('j'),O('∈'),V('J','t')),R(),SUB(I('p'),R(I('j'),O(','),I('t')))))
    eq['E02']=R(V('a','v'),O('='),tag('munder',I('arg max',True),I('a')),ABS(R(BAR(V('P','a')),O('−'),FR(R(BAR(SUB(I('F'),R(I('L'),O(','),I('a')))),O('+'),BAR(SUB(I('F'),R(I('R'),O(','),I('a'))))),N(2)))))
    eq['E03']=R(FN('dF',I('t')),O('='),FN('xF',I('t')),O('−'),FN('xP',I('t')),O(','),SEP(),FN('dT',I('t')),O('='),FN('xT',I('t')),O('−'),FN('xP',I('t')))
    eq['E04']=R(V('t','HS'),O('∈'),FN('localmax',R(I('s'),FN('dF',I('t')))),O(','),SEP(),V('t','TO'),O('∈'),FN('localmin',R(I('s'),FN('dT',I('t')))),O(','),SEP(),I('s'),O('∈'),O('{'),N('−1'),O(','),N('+1'),O('}'))
    eq['E05']=R(FN('Fc',I('t')),O('='),FN('Fz',I('t')),O('−'),I('b'),O(','),SEP(),FN('C',I('t')),O('='),N(1),O('{'),FN('Fc',I('t')),O('>'),N(20),I('N',True),O('}'))
    eq['E06']=R(V('t','aligned'),O('='),V('t','camera'),O('+'),tag('mover',I('ℓ'),O('^')))
    eq['E07']=R(V('e','i'),O('='),N(1000),P(R(SUB(I('t'),R(I('aligned'),O(','),I('i'))),O('−'),SUB(I('t'),R(I('ref'),O(','),I('i'))))),O(','),SEP(),I('MAE',True),O('='),FR(N(1),I('N')),SUM(R(I('i'),O('='),N(1)),I('N'),ABS(V('e','i'))))
    eq['E08']=R(I('P'),O('='),FR(I('TP',True),R(I('TP',True),O('+'),I('FP',True))),O(','),SEP(),I('R'),O('='),FR(I('TP',True),R(I('TP',True),O('+'),I('FN',True))),O(','),SEP(),SUB(I('F'),N(1)),O('='),FR(R(N(2),I('P'),I('R')),R(I('P'),O('+'),I('R'))))
    h=R(I('H'),O('−'),I('K'));a=R(I('A'),O('−'),I('K'))
    eq['E09']=R(V('θ','K'),O('='),N(180),O('°'),O('−'),FN('arccos',FR(R(P(h),O('·'),P(a)),R(NORM(h),NORM(a)))))
    eq['E10']=R(I('ROM',True),O('='),R(SUB(I('Q'),N(95)),P(V('θ','K'))),O('−'),R(SUB(I('Q'),N(5)),P(V('θ','K'))))
    eq['E11']=R(V('E','ROM'),O('='),FR(N(1),I('S')),SUM(R(I('s'),O('='),N(1)),I('S'),ABS(R(SUB(BAR(I('ROM',True)),R(I('camera'),O(','),I('s'))),O('−'),SUB(BAR(I('ROM',True)),R(I('reference'),O(','),I('s')))))))
    eq['E12']=R(SUB(tag('mover',I('T'),O('^')),I('camera')),O('='),N(2),P(R(SUB(I('t'),R(I('HS'),O(','),N(2))),O('−'),SUB(I('t'),R(I('HS'),O(','),N(1))))))
    eq['E13']=R(FN('h',I('t')),O('='),V('s','y'),P(R(FN('yankle',I('t')),O('−'),FN('ypelvis',I('t')))),O(','),SEP(),FN('g',I('t')),O('='),SUB(I('LP',True),N(6)),P(I('h')),O('−'),SUB(I('LP',True),N('0.4')),P(R(SUB(I('LP',True),N(6)),P(I('h')))))
    est=FN('median',SUB(I('T'),R(I('est'),O(','),I('s'))));ref=FN('median',SUB(I('T'),R(I('ref'),O(','),I('s'))))
    eq['E14']=R(V('E','s'),O('='),N(100),FR(ABS(R(est,O('−'),ref)),ref))
    eq['E15']=R(V('Z','m'),O('='),FR(V('D','mm'),N(1000)))
    eq['E16']=R(tag('mover',I('Z'),O('^')),P(R(I('u'),O(','),I('v'))),O('='),I('median',True),O('{'),FN('Z',R(I('i'),O(','),I('j'))),O(':'),P(R(I('i'),O(','),I('j'))),O('∈'),SUB(I('N'),R(N(3),O('×'),N(3))),O(','),I('Z'),O('>'),N(0),O(','),I('Z'),I(' finite',True),O('}'))
    eq['E17']=R(I('X'),O('='),FR(R(P(R(I('u'),O('−'),V('c','x'))),I('Z')),V('f','x')),O(','),SEP(),I('Y'),O('='),FR(R(P(R(I('v'),O('−'),V('c','y'))),I('Z')),V('f','y')),O(','),SEP(),I('q'),O('='),P(R(I('X'),O(','),I('Y'),O(','),I('Z'))))
    eq['E18']=R(I('u'),O('='),FR(R(V('f','x'),I('X')),I('Z')),O('+'),V('c','x'),O(','),SEP(),I('v'),O('='),FR(R(V('f','y'),I('Y')),I('Z')),O('+'),V('c','y'))
    eq['E19']=R(V('q','P'),O('='),I('D'),V('q','R'),O(','),SEP(),I('D'),O('='),FN('diag',R(N('−1'),O(','),N('−1'),O(','),N(1),O(','),N(1))))
    eq['E20']=R(V('q','G'),O('='),I('T'),I('D'),V('q','R'),O(','),SEP(),SUB(tag('mover',I('q'),O('^')),I('R')),O('='),SUP(P(R(I('T'),I('D'))),N('−1')),SUB(tag('mover',I('q'),O('^')),I('G')))
    delta=V('δ','i')
    eq['E21']=R(delta,O('='),N(1000),P(R(SUB(tag('mover',I('q'),O('^')),R(I('R'),O(','),I('i'))),O('−'),SUB(I('q'),R(I('R'),O(','),I('i'))))),O(','),SEP(),V('e','i'),O('='),SUB(NORM(delta),N(2)))
    sum_e=SUM(R(I('i'),O('='),N(1)),V('N','v'),V('e','i'))
    sum_sq=SUM(R(I('i'),O('='),N(1)),V('N','v'),SUP(V('e','i'),N(2)))
    eq['E22']=R(I('MeanError',True),O('='),FR(sum_e,V('N','v')),O(','),SEP(),I('RMSE',True),O('='),SQ(FR(sum_sq,V('N','v'))))
    eq['E23']=R(I('Coverage',True),O('='),N(100),FR(V('N','v'),V('N','a')))
    eq['E24']=R(V('d','i'),O('='),V('a','i'),O('−'),V('b','i'),O(','),SEP(),I('bias',True),O('='),BAR(I('d')),O(','),SEP(),I('LoA',True),O('='),BAR(I('d')),O('±'),N('1.96'),V('σ','d'))
    numerator=R(V('MS','R'),O('−'),V('MS','E'))
    denominator=R(V('MS','R'),O('+'),P(R(I('k'),O('−'),N(1))),V('MS','E'),O('+'),FR(I('k'),I('n')),P(R(V('MS','C'),O('−'),V('MS','E'))))
    eq['E25']=R(FN('ICC',R(N(2),O(','),N(1))),O('='),FR(numerator,denominator),O(','),SEP(),I('k'),O('='),N(2))
    return eq


def style_run(run,size=None,bold=None,font=None,color=None):
    if size:run.font.size=Pt(size)
    if bold is not None:run.bold=bold
    if font:run.font.name=font
    if color:run.font.color.rgb=RGBColor.from_string(color)


INLINE=re.compile(r'(\*\*.*?\*\*|\*[^*]+\*|`[^`]+`|\[[^\]]+\]\([^)]+\))')
def rich(paragraph,text,size=None):
    for piece in INLINE.split(text):
        if not piece:continue
        if piece.startswith('**') and piece.endswith('**'):
            style_run(paragraph.add_run(piece[2:-2]),size,bold=True)
        elif piece.startswith('*') and piece.endswith('*'):
            run=paragraph.add_run(piece[1:-1]);run.italic=True;style_run(run,size)
        elif piece.startswith('`') and piece.endswith('`'):
            style_run(paragraph.add_run(piece[1:-1]),(size or 10.5)-1,font='Consolas',color='8A3A10')
        elif piece.startswith('['):
            m=re.fullmatch(r'\[([^\]]+)\]\(([^)]+)\)',piece)
            label,url=m.groups()
            if not re.match(r'https?://',url):
                rich(paragraph,label,size)
            else:
                relationship=paragraph.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True)
                link=OxmlElement('w:hyperlink');link.set(qn('r:id'),relationship)
                run=OxmlElement('w:r');props=OxmlElement('w:rPr')
                col=OxmlElement('w:color');col.set(qn('w:val'),'245A81');props.append(col)
                u=OxmlElement('w:u');u.set(qn('w:val'),'single');props.append(u)
                if size:
                    sz=OxmlElement('w:sz');sz.set(qn('w:val'),str(int(size*2)));props.append(sz)
                run.append(props);t=OxmlElement('w:t');t.text=label;run.append(t);link.append(run);paragraph._p.append(link)
        else:style_run(paragraph.add_run(piece),size)


def setup(doc):
    # Retain the real reference package, section geometry, styles and numbering.
    # Body content and milestone-specific footer text are the editable slots.
    for key,p in zip(('title','subtitle','metadata'),doc.paragraphs[:3]):
        COMPONENTS[key]=deepcopy(p._p)
    for t in doc.tables:
        if len(t.rows)>1:COMPONENTS.setdefault(('table',len(t.columns)),deepcopy(t._tbl.tblPr))
    COMPONENTS['callout']=deepcopy(doc.tables[0]._tbl)
    for child in list(doc._element.body):
        if child.tag!=qn('w:sectPr'):doc._element.body.remove(child)
    # Remove replaced body media/links, retaining the reference's style parts.
    for rid,rel in list(doc.part.rels.items()):
        if rel.reltype in (RT.IMAGE,RT.HYPERLINK):del doc.part.rels[rid]
    footer=doc.sections[0].footer.paragraphs[0]
    for t in footer._p.iter(qn('w:t')):
        if 'Milestone 6' in (t.text or ''):
            t.text='Gait Multimodal - Milestones 3 and 4: Camera + depth analysis   |   page '
    doc.core_properties.title='Milestones 3 and 4 Camera and Depth Gait Analysis'
    doc.core_properties.subject='Algorithms implementation results and presentation guide'
    doc.core_properties.author='Gait Multimodal Project'
    doc.core_properties.keywords='gait OpenPose MediaPipe depth validation Milestone 3 Milestone 4'


def table(doc,rows):
    head=rows[0];n=len(head)
    table=doc.add_table(rows=1,cols=n);table.alignment=WD_TABLE_ALIGNMENT.CENTER;table.autofit=False
    if ('table',n) in COMPONENTS:
        old=table._tbl.tblPr;table._tbl.replace(old,deepcopy(COMPONENTS[('table',n)]))
    widths={2:[2.8,3.8],3:[2.4,1.3,2.9],4:[1.0,1.7,1.8,2.1],5:[1.0,1.4,1.4,1.4,1.4]}[n]
    if head[0] in ('File','Output','Caller'):widths=[2.75,3.85]
    if head[0]=='Saved statistic':widths=[2.55,1.15,2.9]
    if head[0]=='Milestone':widths=([.8,1.6,2.05,2.15] if n==4 else [.7,2.5,3.4])
    if head[0]=='Dataset':widths=[1.2,2.05,1.7,1.65]
    if head[0]=='Excluded trial':widths=[2.5,2.05,2.05]
    if head[0]=='Component':widths=[1.1,1.75,.75,3.0]
    if head[0]=='Setting':widths=[1.35,2.05,3.2]
    if head[0]=='Stage':widths=[1.0,2.15,.8,2.65]
    if head[0]=='Criterion':widths=[1.65,3.25,1.7]
    if head[0] in ('Observation','Order'):widths=[1.8,2.1,2.7]
    if head[0]=='Quantity':widths=[2.8,1.4,2.4]
    if head[0]=='Term':widths=[1.7,4.9]
    assert abs(sum(widths)-6.6)<1e-8,(head,widths)
    for column,width in zip(table.columns,widths):column.width=Inches(width)
    props=table._tbl.tblPr
    for name in ('tblBorders','tblCellMar','tblLayout'):
        for item in list(props.findall(qn('w:'+name))):props.remove(item)
    layout=OxmlElement('w:tblLayout');layout.set(qn('w:type'),'fixed');props.append(layout)
    borders=OxmlElement('w:tblBorders')
    for name in ('top','left','bottom','right','insideH','insideV'):
        e=OxmlElement('w:'+name);e.set(qn('w:val'),'single');e.set(qn('w:color'),'D8DEE3');e.set(qn('w:sz'),'4');borders.append(e)
    props.append(borders)
    margins=OxmlElement('w:tblCellMar')
    for name,value in [('top',50),('bottom',50),('left',80),('right',80)]:
        e=OxmlElement('w:'+name);e.set(qn('w:w'),str(value));e.set(qn('w:type'),'dxa');margins.append(e)
    props.append(margins)
    for i,values in enumerate(rows):
        row=table.rows[0] if i==0 else table.add_row()
        trpr=row._tr.get_or_add_trPr()
        if i==0:
            repeat=OxmlElement('w:tblHeader');repeat.set(qn('w:val'),'true');trpr.append(repeat)
        no_split=OxmlElement('w:cantSplit');trpr.append(no_split)
        for j,(cell,value) in enumerate(zip(row.cells,values)):
            cell.width=Inches(widths[j]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=cell.paragraphs[0];p.paragraph_format.space_after=Pt(0);p.paragraph_format.space_before=Pt(0);p.paragraph_format.line_spacing=1.05
            if i==0 or (len(rows)<=4 and i<len(rows)-1):p.paragraph_format.keep_with_next=True
            numeric=bool(re.fullmatch(r'[−+≈\d,.%×°\s–]+(?:mm|ms|m)?',value))
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER if numeric and i else WD_ALIGN_PARAGRAPH.LEFT
            rich(p,value,9.5)
            shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'14202B' if i==0 else ('F3F5F6' if i%2==0 else 'FFFFFF'));cell._tc.get_or_add_tcPr().append(shade)
            if i==0:
                for run in p.runs:style_run(run,bold=True,color='FFFFFF')
    p=doc.add_paragraph();p.paragraph_format.space_after=Pt(2);p.paragraph_format.space_before=Pt(0);p.paragraph_format.line_spacing=1.;p.add_run().font.size=Pt(2)


def reference_paragraph(doc,key,text):
    from docx.text.paragraph import Paragraph
    xml=deepcopy(COMPONENTS[key]);doc._element.body.insert_element_before(xml,'w:sectPr')
    p=Paragraph(xml,doc._body)
    props=deepcopy(p.runs[0]._r.rPr) if p.runs and p.runs[0]._r.rPr is not None else None
    p.clear();run=p.add_run(text)
    if props is not None:run._r.insert(0,props)
    if key=='title':
        p.style=doc.styles['Title']
        # Word's inherited Title style can contain a blue bottom border even
        # though the reference's directly formatted title has no rule.
        borders=OxmlElement('w:pBdr')
        for edge in ('top','left','bottom','right','between'):
            border=OxmlElement('w:'+edge);border.set(qn('w:val'),'nil');borders.append(border)
        p._p.get_or_add_pPr().append(borders)
    p.paragraph_format.keep_with_next=True
    return p


def code_block(doc,lines):
    t=doc.add_table(rows=1,cols=1);t.alignment=WD_TABLE_ALIGNMENT.CENTER
    t.columns[0].width=Inches(6.6);c=t.cell(0,0)
    shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'F3F5F6');c._tc.get_or_add_tcPr().append(shade)
    for i,line in enumerate(lines):
        p=c.paragraphs[0] if i==0 else c.add_paragraph()
        p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.05
        style_run(p.add_run(line or ' '),8.5,font='Consolas')
    p=doc.add_paragraph();p.paragraph_format.space_after=Pt(2);p.add_run().font.size=Pt(2)


def native_equation(doc,expr,transform):
    source=etree.fromstring(('<math xmlns="http://www.w3.org/1998/Math/MathML" display="block">'+expr+'</math>').encode())
    converted=transform(source)
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_together=True;p.paragraph_format.keep_with_next=True
    p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(6)
    root=converted.getroot()
    ns={'m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
    math=[root] if root.tag==qn('m:oMath') else root.findall('.//m:oMath',ns)
    if not math:raise RuntimeError('MathML conversion produced no native equation')
    for element in math:p._p.append(deepcopy(element))


def figure(doc,path,alt,qa):
    if path.name=='m4_joint_error_coverage.png':
        im=Image.open(path);w,h=im.size
        # Preserve the original measured plot. Split its four panels to keep the
        # 23 joint labels readable on portrait pages. Copy the existing label
        # gutter onto the gait half, which shares the original figure's y axis.
        top=76;split=1450;gutter=205
        posture=im.crop((0,top,1460,h))
        gait=Image.new('RGB',(gutter+w-split,h-top),'white')
        # Only copy label text, stopping before the first panel's tick marks and
        # bars. The camera panels start after the full posture coverage axis.
        gait.paste(im.crop((0,top,195,h)),(0,0));gait.paste(im.crop((split,top,w,h)),(gutter,0))
        for camera,crop in [('Posture',posture),('Gait',gait)]:
            image_path=qa/f'm4_{camera.lower()}_panels.png';crop.save(image_path)
            p=doc.add_paragraph();p.paragraph_format.keep_with_next=True;p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            picture=p.add_run().add_picture(str(image_path),width=Inches(6.4))
            picture._inline.docPr.set('descr',f'{camera} camera per-joint error and valid coverage')
            caption=doc.add_paragraph(f'{camera} camera detail from Figure 3. Mean distance, 95th percentile and valid coverage use the recorded primary 3×3 measurements.')
            caption.paragraph_format.space_after=Pt(8)
            caption.alignment=WD_ALIGN_PARAGRAPH.CENTER
            for run in caption.runs:style_run(run,size=9,color='66727D')
        return
    with Image.open(path) as im:w,h=im.size
    width=min(6.4,6.0*w/h)
    p=doc.add_paragraph();p.paragraph_format.keep_with_next=True;p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    picture=p.add_run().add_picture(str(path),width=Inches(width))
    picture._inline.docPr.set('descr',alt)


def build(qa):
    qa.mkdir(parents=True,exist_ok=True)
    if not XSL.exists():raise FileNotFoundError('Microsoft MML2OMML stylesheet is required for native equations')
    transform=etree.XSLT(etree.parse(str(XSL)))
    reference_hash=hashlib.sha256(REFERENCE.read_bytes()).hexdigest()
    eq=equations();doc=Document(REFERENCE);setup(doc)
    lines=SOURCE.read_text(encoding='utf-8').splitlines()
    i=0;eqid=None;seen=[]
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('<!-- eq:'):
            eqid=re.search(r'eq:(E\d+)',line).group(1);i+=1;continue
        if line=='$$':
            i+=1
            while i<len(lines) and lines[i].strip()!='$$':i+=1
            if eqid not in eq:raise ValueError('Missing equation mapping '+str(eqid))
            native_equation(doc,eq[eqid],transform);seen.append(eqid);eqid=None;i+=1;continue
        if line.startswith('```'):
            code=[];i+=1
            while i<len(lines) and not lines[i].strip().startswith('```'):
                code.append(lines[i]);i+=1
            code_block(doc,code)
            i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                row=[c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?',c.replace(' ','')) for c in row):rows.append(row)
                i+=1
            if any(len(row)!=len(rows[0]) for row in rows):raise ValueError('Unequal Markdown table columns')
            table(doc,rows);continue
        m=re.fullmatch(r'!\[([^\]]*)\]\(([^)]+)\)',line)
        if m:
            figure(doc,SOURCE.parent/m.group(2),m.group(1),qa);i+=1;continue
        if line.startswith('# '):
            reference_paragraph(doc,'title',line[2:]);i+=1;continue
        if line.startswith('## '):
            doc.add_paragraph(line[3:],style='Heading 1');i+=1;continue
        if line.startswith('### '):
            doc.add_paragraph(line[4:],style='Heading 2');i+=1;continue
        if line.startswith('#### '):
            doc.add_paragraph(line[5:],style='Heading 3');i+=1;continue
        if line.startswith('- '):
            p=doc.add_paragraph(style='List Bullet');p.paragraph_format.space_after=Pt(2);p.paragraph_format.keep_together=True;rich(p,line[2:]);i+=1;continue
        if re.match(r'^\d+\. ',line):
            p=doc.add_paragraph();rich(p,line);i+=1;continue
        # Preserve explicit metadata line breaks, otherwise join wrapped prose.
        paragraph=[line];i+=1
        if not lines[i-1].endswith('  '):
            while i<len(lines) and lines[i].strip() and not re.match(r'^(#|\||!\[|```|\$\$|<!--|\d+\. |- )',lines[i].strip()):
                paragraph.append(lines[i].strip());i+=1
                if lines[i-1].endswith('  '):break
        text=' '.join(paragraph)
        if text=='**What was built, how it works, and what the results show**':
            reference_paragraph(doc,'subtitle',text.strip('*'));continue
        if text.startswith('Gait Multimodal project |'):
            reference_paragraph(doc,'metadata',text);continue
        p=doc.add_paragraph();rich(p,text)
        if text.startswith(('Kuopio:','Toronto:')):p.paragraph_format.keep_with_next=True
        if text.startswith('**Equation '):p.paragraph_format.keep_with_next=True;p.paragraph_format.space_before=Pt(4)
        if text.startswith('**Figure '):
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:style_run(run,size=9,color='66727D')
    assert seen==list(eq),seen
    doc.save(OUTPUT)
    assert hashlib.sha256(REFERENCE.read_bytes()).hexdigest()==reference_hash,'Reference changed'
    (qa/'reference_sha256.txt').write_text(reference_hash,encoding='ascii')
    print(f'Wrote {OUTPUT}; {len(seen)} native equations, {len(doc.tables)} tables')
    print(f'Markdown: {len(SOURCE.read_text(encoding="utf-8").split()):,} whitespace-separated words')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qa-dir',type=Path,required=True)
    build(parser.parse_args().qa_dir)
