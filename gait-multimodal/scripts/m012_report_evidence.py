"""Refresh report evidence from local files without rerunning pose inference.

Run from the package root with PYTHONPATH=src. M1 follows step1_validate.py;
the additional ledger exposes exclusions hidden by that historical script.
"""
from pathlib import Path
import hashlib
import json
import warnings
import numpy as np
import pandas as pd
from gait.io import multi_gait_posture as mgp, toronto, hugadb, stroke_gait, physionet_multimodal
from gait.events import vision_events
from gait.features import spatiotemporal
from step1_validate import parse_trial_name, FPS

ROOT = Path(__file__).resolve().parents[1]


def run():
    reports = ROOT / 'reports'
    rows, ledger = [], []
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        for trial in mgp.list_trials():
            direction, speed = parse_trial_name(trial.name)
            if direction != 'straight' or speed is None:
                continue
            record = {'trial': trial.name, 'label_speed': speed}
            try:
                sk = mgp.load_skeleton_3d(trial)
                ev = vision_events.detect(sk, fps=FPS)
                p = spatiotemporal.compute(sk, ev, fps=FPS)
                record.update(status='accepted' if np.isfinite(p['gait_speed_mps']) else 'nonfinite_speed', reason='')
                if record['status'] == 'accepted':
                    rows.append(dict(trial=trial.name, label_speed=speed, est_speed=p['gait_speed_mps'],
                        stride_len=p['stride_length_m'], stride_t=p['stride_time_s'], cadence=p['cadence_steps_min'],
                        stance_pct=p['left']['stance_pct'], n_strides=p['left']['n_strides']))
            except Exception as exc:
                record.update(status='error', reason=f'{type(exc).__name__}: {exc}')
            ledger.append(record)
    df = pd.DataFrame(rows)
    df.to_csv(reports/'m1_speed_validation.csv', index=False)
    pd.DataFrame(ledger).to_csv(reports/'m1_trial_ledger.csv', index=False)
    grouped = df.groupby('label_speed').agg(n=('est_speed','size'), mean_speed=('est_speed','mean'),
        sd_speed=('est_speed','std'), stride_length_m=('stride_len','mean'), stride_time_s=('stride_t','mean'),
        cadence_steps_min=('cadence','mean'), left_stance_pct=('stance_pct','mean')).reset_index()
    grouped['signed_group_error_pct'] = 100*(grouped.mean_speed-grouped.label_speed)/grouped.label_speed
    grouped.to_csv(reports/'m1_speed_groups.csv',index=False)
    err = df.est_speed-df.label_speed
    mp = pd.read_csv(reports/'step2_mediapipe_validation.csv')
    angle = {}
    for joint in ('left_knee_flex','right_knee_flex','left_ankle_dorsi','right_ankle_dorsi'):
        angle[joint] = dict(r_mean=float(mp['r_'+joint].mean()), r_sd=float(mp['r_'+joint].std()),
            rmse_mean_deg=float(mp['rmse_'+joint].mean()), rmse_sd_deg=float(mp['rmse_'+joint].std()))
    # The historical script averages signed left/right frequency errors before
    # taking subject absolute values: explicitly preserve that interpretation.
    frequency = {}
    for label, mask in [('all',np.ones(len(mp),bool)), ('detection_at_least_70pct',mp.detection_rate>=.7),
                        ('detection_below_70pct',mp.detection_rate<.7)]:
        sub=mp.loc[mask]
        side_errors=np.concatenate([100*(sub[f'stride_hz_mp_{s}']-sub[f'stride_hz_xs_{s}'])/sub[f'stride_hz_xs_{s}'] for s in ('left','right')])
        frequency[label]=dict(n_subjects=len(sub), mean_signed_subject_error_pct=float(sub.stride_freq_err_pct.mean()),
            mean_absolute_subject_averaged_error_pct=float(sub.stride_freq_err_pct.abs().mean()),
            mean_absolute_side_error_pct=float(np.abs(side_errors).mean()))
    external=ROOT/'data/external'
    inventory=dict(multi_gait_posture_trials=len(mgp.list_trials()),
        multi_gait_posture_participants=len({p.parents[1].name for p in mgp.list_trials()}),
        toronto_xsens_subjects=toronto.list_subjects(),
        toronto_video_files=len(list((external/'toronto-older-adults-gait/Videos').glob('*.mp4'))),
        toronto_cached_bottom_subjects=[p.stem.removesuffix('-bottom') for p in sorted((ROOT/'data/interim/mediapipe').glob('*-bottom.parquet'))],
        hugadb_trial_files=len(list((external/'HuGaDB').rglob('*.txt'))),
        stroke_subjects=len(stroke_gait.subject_table('stroke')),
        able_bodied_subjects=len(stroke_gait.subject_table('able')),
        physionet_trials=len(physionet_multimodal.list_trials()))
    evidence=dict(date='2026-10-24', method='local recomputation of M1; aggregates of retained rounded M2 CSV; file inventory',
        milestone1=dict(fps_assumed=FPS,n_candidates=len(ledger),n_accepted=len(df),
            subjects=len({t.split('_')[0] for t in df.trial}),
            r=float(np.corrcoef(df.label_speed,df.est_speed)[0,1]),
            mae_mps=float(np.abs(err).mean()),mape_pct=float((np.abs(err)/df.label_speed).mean()*100),
            excluded=[r for r in ledger if r['status']!='accepted'],groups=grouped.to_dict('records')),
        milestone2=dict(n_subjects=len(mp),angles=angle, detection_mean=float(mp.detection_rate.mean()),
            detection_min=float(mp.detection_rate.min()),detection_max=float(mp.detection_rate.max()),
            knee_lr_camera_mean=float(mp.antiphase_mp.mean()), knee_lr_xsens_mean=float(mp.antiphase_xs.mean()),
            positive_camera_knee_lr_subjects=int((mp.antiphase_mp>0).sum()),frequency=frequency),
        local_inventory=inventory)
    paths=[Path(__file__),ROOT/'scripts/step1_validate.py',ROOT/'scripts/step2_validate.py',
           ROOT/'src/gait/events/vision_events.py',ROOT/'src/gait/features/spatiotemporal.py',
           ROOT/'src/gait/features/kinematics.py',ROOT/'src/gait/validation/align.py',
           reports/'step2_mediapipe_validation.csv',reports/'m1_speed_validation.csv', reports/'m1_trial_ledger.csv']
    evidence['source_sha256']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    (reports/'m012_report_evidence.json').write_text(json.dumps(evidence,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(evidence,indent=2,allow_nan=False))


if __name__=='__main__':
    run()
