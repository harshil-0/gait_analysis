"""Run strict evidence admission and a separately labelled local-data experiment.

The conditional experiment does NOT satisfy the strict independent-calibration/
clock acceptance gates. It reports what occurs under contact-assisted timing
and assumed neutral-standing axes. No evaluation angle is used for alignment,
calibration, parameter tuning or outlier removal. Run --mode prepare, evaluate,
or strict from the package root. Cache shards are regenerable local inputs.
"""
from __future__ import annotations
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import platform
import warnings
import numpy as np
import pandas as pd
import scipy.io as sio
import yaml
import ezc3d
from gait.io import kuopio as ku
from gait.pose import openpose as op
from gait.events import vision_events,force_plate_events
from gait.fusion.inputs import clean_orientation_stream,neutral_knee,included_knee,validate_evidence_record
from gait.fusion.fusion import complementary_filter,hold_camera_to_grid,fuse_kinematics
from gait.validation.fusion import ablation_metrics

ROOT=Path(__file__).resolve().parents[1]
REPORTS=ROOT/'reports'
CACHE=ROOT/'data/interim/m9_conditional'
KIND='conditional_real_data_NOT_verified_sensor_accuracy'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_cfg():return yaml.safe_load((ROOT/'configs/m9_evaluation.yaml').read_text(encoding='utf-8'))


def finite_interp(t,y,grid):
    """Interpolate only inside adjacent finite recorded values; preserve gaps."""
    t=np.asarray(t,float);y=np.asarray(y,float);grid=np.asarray(grid,float)
    if t.ndim!=1 or y.shape!=t.shape or grid.ndim!=1 or not np.isfinite(t).all() or np.any(np.diff(t)<=0) or not np.isfinite(grid).all():
        raise ValueError('Reference interpolation requires finite ordered times and matching vectors')
    out=np.full(len(grid),np.nan)
    if len(t)<2:return out
    right=np.searchsorted(t,grid,side='left');right=np.clip(right,0,len(t)-1)
    exact=np.isclose(t[right],grid,rtol=0,atol=1e-10)
    out[exact]=y[right[exact]]
    left=np.maximum(right-1,0)
    ok=(~exact)&(grid>=t[0])&(grid<=t[-1])&(right>left)&np.isfinite(y[left])&np.isfinite(y[right])
    frac=(grid[ok]-t[left[ok]])/(t[right[ok]]-t[left[ok]])
    out[ok]=y[left[ok]]+(y[right[ok]]-y[left[ok]])*frac
    return out


def prepare_one(payload):
    subject,trial,dominant,invalid,cfg=payload
    row=dict(subject=subject,trial=trial,side=dominant,
        role='development' if subject in cfg['development_subjects'] else 'evaluation',
        conditional_accepted=False,strict_eligible=False,status='not_prepared')
    try:
        base=ku._dir(subject);mat=base/'imu_extracted'/f'data_{trial}.mat'
        sensors=sio.loadmat(mat,squeeze_me=True,struct_as_record=False)['sensors']
        all_info=[];streams={}
        for sid in sensors._fieldnames:
            s=getattr(sensors,sid)
            t,q,info=clean_orientation_stream(s.time,s.quaternion,np.moveaxis(np.asarray(s.rotationMatrix),2,0))
            info['sensor']=sid;all_info.append(info);streams[sid]=(t,q)
        row.update(sensor_streams=len(all_info),padding_rows_removed=sum(x['removed_zero_padding_rows'] for x in all_info),
            timestamp_gaps=sum(x['gap_count'] for x in all_info),counter_wraps=sum(x['counter_wraps'] for x in all_info),padding_audit='passed')
        # Every IMU trial is audited; only visible dominant-side trials enter the experiment.
        if trial.split('_')[0]!=dominant[0]:row['status']='non_dominant_view';return row
        if trial in invalid:row['status']='provider_invalid';return row
        files=sorted((base/'openpose'/f'json_{trial}').glob('*_keypoints.json'))
        if len(files)<30:row['status']='missing_short_camera';return row
        frames=[];digest=hashlib.sha256()
        for f in files:
            raw=f.read_bytes();digest.update(f.name.encode());digest.update(raw)
            people=json.loads(raw)['people']
            frames.append(np.asarray([np.asarray(p['pose_keypoints_2d']).reshape(25,3) for p in people]) if people else np.empty((0,25,3)))
        keypoints=op.track_walker(frames,conf_min=cfg['confidence_min'])
        camera=op.to_canonical(keypoints,conf_min=cfg['confidence_min'])
        def cp(name):return camera[[name+'_x',name+'_y']].to_numpy()
        cam_angle=included_knee(cp(dominant+'_upper_leg'),cp(dominant+'_lower_leg'),cp(dominant+'_foot'))
        row['camera_coverage_pct']=float(np.isfinite(cam_angle).mean()*100)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore');events=vision_events.detect(camera,fps=100)[dominant]
        row['camera_hs_candidates']=len(events.hs)
        if len(events.hs)!=1:row['status']='ambiguous_camera_contact';return row
        path=base/'mocap'/f'{trial}.c3d'
        if not path.exists():row['status']='missing_optical_file';return row
        c=ezc3d.c3d(str(path));p=c['parameters'];labels=p['POINT']['LABELS']['value'];pts=c['data']['points']
        prefix=dominant[0].upper();names=[f'Pelvis_{prefix}Femur_score',prefix+'Knee',f'{prefix}Tibia_{prefix}Foot_score']
        if not all(name in labels for name in names):row['status']='missing_independent_joint_centres';return row
        points=[]
        for name in names:
            j=labels.index(name);xyz=pts[:3,j,:].T.copy()
            xyz[(pts[3,j,:]<0)|~np.isfinite(xyz).all(axis=1)|np.equal(xyz,0).all(axis=1)]=np.nan
            points.append(xyz)
        reference=included_knee(*points)
        opt_t=np.arange(len(reference))/float(p['POINT']['RATE']['value'][0])
        alabels=p['ANALOG']['LABELS']['value'];analogs=c['data']['analogs']
        # ezc3d returns subframes, channels, frames. Preserve chronological subframes.
        force=analogs[:,alabels.index('Force.Fz2'),:].T.reshape(-1)
        force=force_plate_events.contact_events(np.abs(force),float(p['ANALOG']['RATE']['value'][0]))
        if len(force.hs_s)!=1:row['status']='ambiguous_middle_plate_contact';return row
        offset=float(force.hs_s[0]-events.hs[0]/100)
        thigh_t,thigh_q=streams[ku.SENSORS[dominant+'_thigh']]
        shank_t,shank_q=streams[ku.SENSORS[dominant+'_shank']]
        origins={x['sensor']:x['first_counter'] for x in all_info}
        if thigh_t.shape!=shank_t.shape or not np.array_equal(thigh_t,shank_t) or origins[ku.SENSORS[dominant+'_thigh']]!=origins[ku.SENSORS[dominant+'_shank']]:
            row['status']='inconsistent_sensor_clocks';return row
        imu_angle,rate,calib=neutral_knee(thigh_t,thigh_q,shank_q,neutral_s=cfg['neutral_duration_s'],
            max_neutral_excursion_deg=cfg['neutral_max_excursion_deg'])
        ct=np.arange(len(cam_angle))/100+offset
        lo,hi=ct[0],ct[-1]
        mask=(thigh_t>=lo)&(thigh_t<=hi)
        grid=thigh_t[mask];ref=finite_interp(opt_t,reference,grid)
        if np.isfinite(ref).sum()<cfg['minimum_common_samples']:
            row['status']='insufficient_optical_overlap';return row
        row.update(conditional_accepted=True,status='conditional_candidate',camera_offset_s=offset,
            camera_hs_local_s=float(events.hs[0]/100),force_hs_s=float(force.hs_s[0]),
            force_to_s=float(force.to_s[0]),camera_frames=len(cam_angle),reference_samples=int(np.isfinite(ref).sum()),
            neutral_thigh_excursion_deg=calib['thigh_excursion_deg'],neutral_shank_excursion_deg=calib['shank_excursion_deg'],
            imu_sha256=sha(mat),optical_sha256=sha(path),camera_sha256=digest.hexdigest(),
            timing_kind='single_contact_force_assisted_uncertified',calibration_kind=calib['calibration_kind'])
        CACHE.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(CACHE/f'{subject:02d}_{trial}.npz',t=grid,reference=ref,
            camera_t=ct,camera=cam_angle,imu=imu_angle[mask],rate=rate[mask],
            reference_t=opt_t,reference_full=reference)
        return row
    except Exception as exc:
        row.update(status='input_rejected',reason=f'{type(exc).__name__}: {exc}')
        return row


def prepare(cfg,workers):
    participants=ku.participants().set_index('ID');payloads=[]
    for subject in ku.subjects():
        dominant='left' if str(participants.loc[subject,'Leg']).upper()=='L' else 'right'
        invalid=str(participants.loc[subject,'Invalid_trials']).split(',')
        for trial in ku.trials(subject):payloads.append((subject,trial,dominant,invalid,cfg))
    rows=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs=[pool.submit(prepare_one,p) for p in payloads]
        for job in as_completed(jobs):
            rows.append(job.result())
            if len(rows)%50==0:print(f'Qualified {len(rows)}/{len(payloads)} local trials',flush=True)
    ledger=pd.DataFrame(rows).sort_values(['subject','trial'])
    ledger.to_csv(REPORTS/'m9_local_trial_ledger.csv',index=False)
    print(ledger.status.value_counts().to_string(),flush=True)
    return ledger


def conditional_trial(record,cfg,tau,shift=0.,dropout_s=0.):
    path=CACHE/f'{int(record.subject):02d}_{record.trial}.npz'
    with np.load(path) as a:
        t=a['t'];ref=a['reference'];camera=a['camera'].copy();ct=a['camera_t']+shift;rate=a['rate'];imu=a['imu']
        if dropout_s:
            mid=(ct[0]+ct[-1])/2;camera[np.abs(ct-mid)<dropout_s/2]=np.nan
        held,age=hold_camera_to_grid(ct,camera,t,max_age_s=cfg['max_camera_age_s'])
        fused=complementary_filter(t,held,rate,tau_s=tau,max_imu_gap_s=cfg['max_imu_gap_s'],max_coast_s=cfg['max_coast_s'])
        signals=pd.DataFrame(dict(t=t,reference_deg=ref,camera_deg=held,imu_deg=imu,fused_deg=fused.angle_deg,
            mode=fused.mode,camera_age_s=age))
        # Independent optical angles are compared, but timing/calibration remain conditional.
        metrics=ablation_metrics(ref,held,imu,fused.angle_deg,reference_independent=True)
        return metrics,signals


def summarize_subjects(trials):
    return trials.groupby(['subject','method'],as_index=False).agg(
        trials=('trial','size'),mean_trial_rmse_deg=('common_rmse_deg','mean'),
        mean_trial_mae_deg=('common_mae_deg','mean'),mean_trial_bias_deg=('common_bias_deg','mean'),
        mean_trial_coverage_pct=('coverage_pct','mean'),common_samples=('common_samples','sum'))


def evaluate(cfg):
    ledger=pd.read_csv(REPORTS/'m9_local_trial_ledger.csv');accepted=ledger[ledger.conditional_accepted==True]
    if accepted.empty:raise RuntimeError('No conditional inputs; inspect ledger')
    dev=accepted[accepted.role=='development'];evaluation=accepted[accepted.role=='evaluation']
    if dev.empty or evaluation.empty:raise RuntimeError('Both frozen participant groups required')
    tuning=[]
    for tau in cfg['tau_grid_s']:
        rows=[]
        for row in dev.itertuples():
            metrics,_=conditional_trial(row,cfg,tau)
            if metrics.common_samples.iloc[0]<cfg['minimum_common_samples']:continue
            m=metrics[metrics.method=='fused'].iloc[0]
            rows.append(dict(subject=row.subject,rmse=m.common_rmse_deg))
        score=pd.DataFrame(rows).groupby('subject').rmse.mean().mean() if rows else np.inf
        tuning.append(dict(tau_s=tau,development_equal_subject_rmse_deg=float(score),development_trials=len(rows)))
    best=min(tuning,key=lambda x:(x['development_equal_subject_rmse_deg'],x['tau_s']))
    tau=best['tau_s'];pd.DataFrame(tuning).to_csv(REPORTS/'m9_conditional_tuning.csv',index=False)
    rows=[];signal_parts=[];sensitivity=[];dropouts=[]
    for row in evaluation.itertuples():
        metrics,signals=conditional_trial(row,cfg,tau)
        if metrics.common_samples.iloc[0]<cfg['minimum_common_samples']:continue
        metrics.insert(0,'trial',row.trial);metrics.insert(0,'subject',row.subject);rows.append(metrics)
        signals.insert(0,'trial',row.trial);signals.insert(0,'subject',row.subject);signal_parts.append(signals)
        for shift in cfg['clock_sensitivity_s']:
            m,_=conditional_trial(row,cfg,tau,shift=shift)
            m.insert(0,'shift_s',shift);m.insert(0,'trial',row.trial);m.insert(0,'subject',row.subject);sensitivity.append(m)
        for duration in (.2,.8):
            m,s=conditional_trial(row,cfg,tau,dropout_s=duration)
            m.insert(0,'injected_dropout_s',duration);m.insert(0,'trial',row.trial);m.insert(0,'subject',row.subject)
            m['fused_timeout_samples']=int((s['mode']=='camera_timeout').sum());dropouts.append(m)
    trials=pd.concat(rows,ignore_index=True);subjects=summarize_subjects(trials)
    trials.to_csv(REPORTS/'m9_conditional_trial_metrics.csv',index=False)
    subjects.to_csv(REPORTS/'m9_conditional_subject_metrics.csv',index=False)
    pd.concat(signal_parts,ignore_index=True).to_csv(REPORTS/'m9_conditional_signals.csv.gz',index=False,compression='gzip')
    pd.concat(sensitivity,ignore_index=True).to_csv(REPORTS/'m9_conditional_clock_sensitivity.csv',index=False)
    pd.concat(dropouts,ignore_index=True).to_csv(REPORTS/'m9_conditional_dropout_replay.csv',index=False)
    summary=[];rng=np.random.default_rng(cfg['bootstrap_seed'])
    # Resample participants (paired across methods), not individual correlated samples.
    pivot=subjects.pivot(index='subject',columns='method',values='mean_trial_rmse_deg').dropna()
    ids=rng.integers(0,len(pivot),size=(cfg['bootstrap_replicates'],len(pivot)))
    for method in ('camera','imu','fused'):
        values=pivot[method].to_numpy();boot=values[ids].mean(axis=1)
        s=subjects[subjects.method==method]
        summary.append(dict(method=method,evaluation_subjects=len(pivot),evaluation_trials=int(s.trials.sum()),
            equal_subject_mean_trial_rmse_deg=float(values.mean()),ci95_low_deg=float(np.percentile(boot,2.5)),
            ci95_high_deg=float(np.percentile(boot,97.5)),equal_subject_mean_trial_mae_deg=float(s.mean_trial_mae_deg.mean()),
            equal_subject_mean_trial_bias_deg=float(s.mean_trial_bias_deg.mean()),
            equal_subject_mean_trial_coverage_pct=float(s.mean_trial_coverage_pct.mean())))
    summary=pd.DataFrame(summary);summary.insert(0,'data_kind',KIND)
    summary.to_csv(REPORTS/'m9_conditional_ablation.csv',index=False)
    improvements={}
    for baseline in ('camera','imu'):
        difference=(pivot[baseline]-pivot.fused).to_numpy();boot=difference[ids].mean(axis=1)
        improvements[baseline]=dict(baseline_minus_fused_deg=float(difference.mean()),
            ci95_low_deg=float(np.percentile(boot,2.5)),ci95_high_deg=float(np.percentile(boot,97.5)))
    run=dict(date='2026-11-03',protocol=KIND,strict_real_data_accuracy_validated=False,
        selected_tau_s=tau,development_subjects=sorted(dev.subject.unique().tolist()),
        evaluation_subjects=sorted(pivot.index.tolist()),evaluation_trials=int(len(trials)/3),
        common_samples=int(trials[trials.method=='fused'].common_samples.sum()),
        input_candidates=len(ledger),conditional_candidates=len(accepted),
        ledger_status_counts=ledger.status.value_counts().to_dict(),
        audited_sensor_streams=int(ledger.sensor_streams.fillna(0).sum()),
        removed_zero_padding_rows=int(ledger.padding_rows_removed.fillna(0).sum()),
        counter_wraps=int(ledger.counter_wraps.fillna(0).sum()),
        paired_participant_improvement=improvements,
        conditional_improvement_target_met=all(v['baseline_minus_fused_deg']>0 for v in improvements.values()),
        config=cfg,limitations=['Force-assisted event alignment is estimated, not a verified camera acquisition map.',
            'Neutral standing assumes vertical limb axes; anatomical calibration is not verified.',
            'IMU rate is derived from vendor-filtered orientation, not an independent raw gyroscope.',
            'Short clips and restricted accepted trials do not establish whole-cycle or clinical performance.'])
    sources=[Path(__file__),ROOT/'src/gait/fusion/inputs.py',ROOT/'src/gait/fusion/fusion.py',ROOT/'src/gait/validation/fusion.py',ROOT/'configs/m9_evaluation.yaml',REPORTS/'m9_local_trial_ledger.csv',
        ROOT/'src/gait/io/kuopio.py',ROOT/'src/gait/pose/openpose.py',ROOT/'src/gait/pose/frames.py',ROOT/'src/gait/events/vision_events.py',ROOT/'src/gait/events/force_plate_events.py']
    run['source_sha256']={str(p.relative_to(ROOT)):sha(p) for p in sources}
    run['prepared_input_sha256']={str((CACHE/f'{int(row.subject):02d}_{row.trial}.npz').relative_to(ROOT)):sha(CACHE/f'{int(row.subject):02d}_{row.trial}.npz') for row in accepted.itertuples()}
    output_names=['m9_conditional_tuning.csv','m9_conditional_trial_metrics.csv','m9_conditional_subject_metrics.csv','m9_conditional_ablation.csv','m9_conditional_signals.csv.gz','m9_conditional_clock_sensitivity.csv','m9_conditional_dropout_replay.csv']
    run['result_sha256']={str((REPORTS/name).relative_to(ROOT)):sha(REPORTS/name) for name in output_names}
    run['environment']=dict(python=platform.python_version(),packages={name:importlib.metadata.version(name) for name in ('numpy','pandas','scipy','ezc3d','PyYAML')})
    (REPORTS/'m9_conditional_run.json').write_text(json.dumps(run,indent=2,allow_nan=False),encoding='utf-8')
    print(summary.round(3).to_string(index=False));print(json.dumps({k:run[k] for k in ('selected_tau_s','evaluation_trials','common_samples','conditional_improvement_target_met')}))
    return run


def strict(cfg):
    manifest=ROOT/cfg['evidence_manifest'];admitted=[];rejected=[]
    if not manifest.exists():rejected.append(dict(trial_id=None,reason='Verified evidence manifest is absent'))
    else:
        content=json.loads(manifest.read_text(encoding='utf-8'))
        for record in content.get('trials',[]):
            try:
                validate_evidence_record(record,ROOT)
                expected='development' if record['subject'] in cfg['development_subjects'] else 'evaluation' if record['subject'] in cfg['evaluation_subjects'] else None
                if record['role']!=expected:raise ValueError('Participant role differs from frozen split')
                admitted.append(record)
            except Exception as e:rejected.append(dict(trial_id=record.get('trial_id'),reason=str(e)))
    result=dict(date='2026-11-03',strict_eligible_trials=len(admitted),rejected=rejected,
        real_data_accuracy_validated=False,independent_evaluation_completed=False,
        note='Conditional experiments never populate the verified evidence manifest.')
    # Accepted evidence can be processed without using optical data to fit alignment.
    prepared=[]
    for record in admitted:
        paths=record['input_sha256'];camera=pd.read_csv(ROOT/paths['camera']['path']);imu=pd.read_csv(ROOT/paths['imu']['path']);ref=pd.read_csv(ROOT/paths['reference']['path'])
        required=[(camera,{'t','angle_deg'}),(imu,{'t','angle_deg','joint_rate_deg_s'}),(ref,{'t','angle_deg'})]
        if any(not cols.issubset(frame.columns) for frame,cols in required):raise ValueError('Verified input CSV columns missing')
        camera['t']+=record['synchronization']['offset_s']
        truth=finite_interp(ref.t,ref.angle_deg,imu.t)
        prepared.append((record,camera,imu,truth))
    rows=[];tuning=[]
    dev=[x for x in prepared if x[0]['role']=='development']
    evaluation=[x for x in prepared if x[0]['role']=='evaluation']
    if dev and evaluation:
        for tau in cfg['tau_grid_s']:
            score=[]
            for record,camera,imu,truth in dev:
                fusion=fuse_kinematics(camera,imu,dict(calibration_verified=True,synchronization_verified=True,tau_s=tau,
                    max_camera_age_s=cfg['max_camera_age_s'],max_imu_gap_s=cfg['max_imu_gap_s'],max_coast_s=cfg['max_coast_s']))
                metrics=ablation_metrics(truth,fusion.camera_angle_deg,imu.angle_deg,fusion.fused_angle_deg,reference_independent=True)
                if metrics.common_samples.iloc[0]>=cfg['minimum_common_samples']:
                    score.append(dict(subject=record['subject'],rmse=metrics.loc[metrics.method=='fused','common_rmse_deg'].iloc[0]))
            if score:tuning.append(dict(tau_s=tau,rmse_deg=float(pd.DataFrame(score).groupby('subject').rmse.mean().mean())))
        if not tuning:raise ValueError('No usable verified development comparisons')
        tau=min(tuning,key=lambda x:(x['rmse_deg'],x['tau_s']))['tau_s']
        (REPORTS/'m9_verified_frozen_settings.json').write_text(json.dumps(dict(selected_tau_s=tau,development_scores=tuning),indent=2),encoding='utf-8')
        for record,camera,imu,truth in evaluation:
            fusion=fuse_kinematics(camera,imu,dict(calibration_verified=True,synchronization_verified=True,tau_s=tau,
                max_camera_age_s=cfg['max_camera_age_s'],max_imu_gap_s=cfg['max_imu_gap_s'],max_coast_s=cfg['max_coast_s']))
            metrics=ablation_metrics(truth,fusion.camera_angle_deg,imu.angle_deg,fusion.fused_angle_deg,reference_independent=True)
            if metrics.common_samples.iloc[0]<cfg['minimum_common_samples']:continue
            metrics['trial']=record['trial_id'];metrics['subject']=record['subject'];rows.append(metrics)
        if rows:
            table=pd.concat(rows);table.to_csv(REPORTS/'m9_verified_ablation.csv',index=False)
            summarize_subjects(table).to_csv(REPORTS/'m9_verified_subject_metrics.csv',index=False)
            result.update(independent_evaluation_completed=True,real_data_accuracy_validated=True,
                selected_tau_s=tau,evaluation_trials=len(rows),note='Verified independent inputs evaluated; report observed outcome and scope without implying clinical validity.')
    elif prepared:
        result['note']='Verified records exist, but both frozen development/evaluation participant groups are required.'
    (REPORTS/'m9_strict_admission.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mode',choices=['prepare','evaluate','strict'],required=True);p.add_argument('--workers',type=int,default=4)
    args=p.parse_args();cfg=load_cfg();REPORTS.mkdir(exist_ok=True)
    if args.mode=='prepare':prepare(cfg,args.workers)
    elif args.mode=='evaluate':evaluate(cfg)
    else:strict(cfg)
