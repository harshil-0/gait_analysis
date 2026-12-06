"""Build the M0-M2 Word report using the retained M6 report components.

The common Markdown renderer is shared with M3/M4; existing report files and
the reference are not rewritten. Run with the bundled document Python.
"""
from pathlib import Path
import argparse
import build_milestones_3_4_report as base


def equations():
    R,O,I,N,V,P,FR,SUB,SUP,FN,ABS,SUM,SQ,BAR,SEP = [getattr(base,k) for k in
        ('R','O','I','N','V','P','FR','SUB','SUP','FN','ABS','SUM','SQ','BAR','SEP')]
    original=base_original_equations()
    eq={'E01':original['E02'],'E02':original['E03']}
    eq['E03']=R(V('T','stride'),O('='),FR(R(SUB(I('h'),R(I('i'),O('+'),N(1))),O('−'),V('h','i')),V('f','s')),O(','),SEP(),
        V('T','stance'),O('='),FR(R(V('o','i'),O('−'),V('h','i')),V('f','s')),O(','),SEP(),
        V('T','swing'),O('='),FR(R(SUB(I('h'),R(I('i'),O('+'),N(1))),O('−'),V('o','i')),V('f','s')))
    eq['E04']=R(V('L','stride'),O('='),BAR(SUB(I('L'),R(I('step'),O(','),I('L')))),O('+'),BAR(SUB(I('L'),R(I('step'),O(','),I('R')))),O(','),SEP(),
        I('v'),O('='),FR(V('L','stride'),V('T','stride')),O(','),SEP(),I('C'),O('='),FR(N(120),V('T','stride')))
    eq['E05']=R(I('SI',True),O('='),FR(R(N(200),ABS(R(I('L'),O('−'),I('R')))),R(I('L'),O('+'),I('R'))))
    a=R(I('A'),O('−'),I('B'));c=R(I('C'),O('−'),I('B'))
    eq['E06']=R(FN('φ',R(I('A'),O(','),I('B'),O(','),I('C'))),O('='),FN('arccos',FR(R(P(a),O('·'),P(c)),R(base.NORM(a),base.NORM(c)))))
    eq['E07']=R(V('θ','K'),O('='),N(180),O('°'),O('−'),FN('φ',R(I('H'),O(','),I('K'),O(','),I('A'))),O(','),SEP(),
        V('θ','A'),O('='),N(90),O('°'),O('−'),FN('φ',R(I('K'),O(','),I('A'),O(','),I('T'))))
    eq['E08']=R(I('ROM',True),O('='),SUB(I('max',True),I('p')),BAR(FN('θ',I('p'))),O('−'),SUB(I('min',True),I('p')),BAR(FN('θ',I('p'))))
    eq['E09']=R(SUP(I('k'),O('*')),O('='),base.tag('munder',I('arg max',True),R(ABS(I('k')),O('≤'),I('K'))),
        SUB(O('∑'),I('n')),P(R(V('a','n'),O('−'),BAR(I('a')))),P(R(SUB(I('b'),R(I('n'),O('−'),I('k'))),O('−'),BAR(I('b')))))
    error=R(SUB(base.tag('mover',I('y'),O('^')),I('i')),O('−'),V('y','i'))
    eq['E10']=R(I('MAE',True),O('='),FR(N(1),I('N')),SUM(R(I('i'),O('='),N(1)),I('N'),ABS(error)),O(','),SEP(),
        I('RMSE',True),O('='),SQ(R(FR(N(1),I('N')),SUM(R(I('i'),O('='),N(1)),I('N'),SUP(P(error),N(2))))))
    verr=R(SUB(base.tag('mover',I('v'),O('^')),I('i')),O('−'),V('v','i'))
    eq['E11']=R(I('MAPE',True),O('='),FR(N(100),I('N')),SUM(R(I('i'),O('='),N(1)),I('N'),FR(ABS(verr),V('v','i'))),O(','),SEP(),
        I('D'),O('='),FR(V('N','detected'),V('N','processed')))
    fcam=SUB(I('f'),R(I('camera'),O(','),I('s'),O(','),I('j')))
    fref=SUB(I('f'),R(I('reference'),O(','),I('s'),O(','),I('j')))
    eq['E12']=R(V('e','s'),O('='),FR(N(1),N(2)),SUB(O('∑'),R(I('j'),O('∈'),O('{'),I('L'),O(','),I('R'),O('}'))),
        N(100),FR(R(fcam,O('−'),fref),fref))
    return eq


base_original_equations=base.equations
base_original_setup=base.setup


def setup(doc):
    base_original_setup(doc)
    for text in doc.sections[0].footer._element.iter(base.qn('w:t')):
        if 'Milestones 3 and 4' in (text.text or ''):
            text.text='Gait Multimodal - Milestones 0, 1 and 2   |   page '
    doc.core_properties.title='Milestones 0, 1 and 2: Foundation, Gait Engine and Camera Baseline'
    doc.core_properties.subject='Algorithms, implementation, results and report assembly'
    doc.core_properties.keywords='gait foundation MediaPipe skeleton validation Milestone 0 Milestone 1 Milestone 2'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--qa-dir',type=Path,required=True)
    args=p.parse_args()
    base.SOURCE=base.REPORTS/'Milestones_0_1_and_2_Report.md'
    base.OUTPUT=base.REPORTS/'Milestones_0_1_and_2_Report.docx'
    base.equations=equations
    base.setup=setup
    base.build(args.qa_dir)


if __name__=='__main__':main()
