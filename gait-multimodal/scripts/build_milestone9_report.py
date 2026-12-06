"""Create the M9 Word companion from Markdown using retained M6 components."""
from pathlib import Path
import argparse
import build_milestones_3_4_report as base

original_setup=base.setup
original_equations=base.equations


def equations():
    R,O,I,N,V,P,FR,SUB,SUP,FN,ABS,SUM,SQ,BAR,SEP=[getattr(base,k) for k in
        ('R','O','I','N','V','P','FR','SUB','SUP','FN','ABS','SUM','SQ','BAR','SEP')]
    eq={}
    eq['E01']=R(V('t','i'),O('='),FR(R(V('c','i'),O('−'),SUB(I('c'),N(0))),N(100)))
    eq['E02']=original_equations()['E09']
    eq['E03']=R(V('a','s'),O('='),SUP(SUB(I('R'),R(I('s'),O(','),N(0))),I('T')),SUP(P(R(N(0),O(','),N(0),O(','),N('−1'))),I('T')))
    eq['E04']=R(V('v','s'),P(I('t')),O('='),SUB(I('R'),I('s')),P(I('t')),V('a','s'),O(','),SEP(),V('θ','I'),P(I('t')),O('='),FN('arccos',R(V('v','T'),P(I('t')),O('·'),V('v','S'),P(I('t')))))
    eq['E05']=R(V('ω','i'),O('='),FR(R(SUB(I('θ'),R(I('I'),O(','),I('i'))),O('−'),SUB(I('θ'),R(I('I'),O(','),I('i'),O('−'),N(1)))),R(V('t','i'),O('−'),SUB(I('t'),R(I('i'),O('−'),N(1))))))
    eq['E06']=R(I('δ'),O('='),SUB(I('t'),R(I('HS'),O(','),I('force'))),O('−'),SUB(I('t'),R(I('HS'),O(','),I('camera'))),O(','),SEP(),SUB(I('t'),R(I('camera'),O(','),I('trial'))),O('='),SUB(I('t'),R(I('camera'),O(','),I('clip'))),O('+'),I('δ'))
    prev=SUB(base.tag('mover',I('θ'),O('^')),R(I('i'),O('−'),N(1)))
    eq['E07']=R(V('p','i'),O('='),prev,O('+'),V('ω','i'),V('Δt','i'))
    eq['E08']=R(V('α','i'),O('='),FR(I('τ'),R(I('τ'),O('+'),V('Δt','i'))),O(','),SEP(),SUB(base.tag('mover',I('θ'),O('^')),I('i')),O('='),V('α','i'),V('p','i'),O('+'),P(R(N(1),O('−'),V('α','i'))),SUB(I('θ'),R(I('C'),O(','),I('i'))))
    err=R(SUB(base.tag('mover',I('θ'),O('^')),I('i')),O('−'),SUB(I('θ'),R(I('ref'),O(','),I('i'))))
    eq['E09']=R(I('RMSE',True),O('='),SQ(R(FR(N(1),I('N')),SUB(O('∑'),I('i')),SUP(P(err),N(2)))),O(','),SEP(),I('MAE',True),O('='),FR(N(1),I('N')),SUB(O('∑'),I('i')),ABS(err))
    eq['E10']=R(I('Coverage',True),O('='),N(100),FR(V('N','available'),V('N','reference')))
    eq['E11']=R(V('E','m'),O('='),FR(N(1),I('S')),SUB(O('∑'),I('s')),FR(N(1),V('T','s')),SUB(O('∑'),I('j')),SUB(I('RMSE',True),R(I('s'),O(','),I('j'),O(','),I('m'))))
    eq['E12']=R(V('Δ','m'),O('='),FR(N(1),I('S')),SUB(O('∑'),I('s')),P(R(SUB(I('E'),R(I('s'),O(','),I('m'))),O('−'),SUB(I('E'),R(I('s'),O(','),I('fused'))))))
    return eq


def setup(doc):
    original_setup(doc)
    for text in doc.sections[0].footer._element.iter(base.qn('w:t')):
        if 'Milestones 3 and 4' in (text.text or ''):text.text='Gait Multimodal - Milestone 9 Camera and IMU Fusion   |   page '
    doc.core_properties.title='Milestone 9 Camera and IMU Fusion Report'
    doc.core_properties.subject='Conditional real-data evaluation, software verification and acceptance assessment'
    doc.core_properties.keywords='gait fusion complementary filter conditional validation calibration synchronization'


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--qa-dir',type=Path,required=True);args=p.parse_args()
    base.SOURCE=base.REPORTS/'Milestone9_Camera_IMU_Fusion_Report.md'
    base.OUTPUT=base.REPORTS/'Milestone9_Camera_IMU_Fusion_Report.docx'
    base.setup=setup;base.equations=equations;base.build(args.qa_dir)
