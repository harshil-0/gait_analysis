"""Reproduce Milestone 4 validation, summaries, figures and Markdown report.

  PYTHONPATH=src python scripts/m4_build_report.py --workers 4
  PYTHONPATH=src python scripts/m4_build_report.py --from-results

Workers are ordinary independent data-processing subprocesses, one per archive.
No source data is changed. Participant shards bound memory and enable inspection.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import yaml

from gait.io.multi_gait_posture import list_trials
from gait.validation.depth import summarize_points


def run_shard(participant,config,out):
    destination=out/'m4_shards'/participant
    destination.mkdir(parents=True,exist_ok=True)
    cmd=[sys.executable,'scripts/m4_depth_validate.py','--config',str(config),'--participants',participant,'--output',str(destination)]
    with (destination/'run.log').open('w',encoding='utf-8') as log:
        result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
    return participant,result.returncode


def merge_shards(shards,out):
    writer=None
    # Earlier partial runs may contain all-missing camera/trial rows. They are
    # classified from their saved audit, excluded explicitly, and removed from
    # measured summaries rather than silently treated as valid trial coverage.
    exclusions=set()
    for shard in shards:
        if (shard/'m4_geometry_checks.csv').exists():
            checks=pd.read_csv(shard/'m4_geometry_checks.csv')
            for row in checks.itertuples():
                if row.missing_frame_rows==row.processed_rows:
                    exclusions.add((row.participant,row.trial,row.camera))
    try:
        for shard in shards:
            source=shard/'m4_depth_points.parquet'
            if not source.exists():continue
            for batch in pq.ParquetFile(source).iter_batches(batch_size=65536):
                import pyarrow as pa
                table=pa.Table.from_batches([batch])
                if exclusions:
                    import pyarrow.compute as pc
                    keep=np.ones(len(table),dtype=bool)
                    for participant,trial,camera in exclusions:
                        match=pc.and_(pc.and_(pc.equal(table['participant'],participant),pc.equal(table['trial'],trial)),pc.equal(table['camera'],camera))
                        keep &= ~match.to_numpy()
                    table=table.filter(keep)
                    if not len(table):continue
                if writer is None:writer=pq.ParquetWriter(out/'m4_depth_points.parquet',table.schema,compression='zstd')
                writer.write_table(table)
        for name in ['m4_input_manifest.csv','m4_geometry_checks.csv','m4_depth_trial_summary.csv','m4_depth_trial_joint_summary.csv']:
            frames=[pd.read_csv(shard/name) for shard in shards if (shard/name).exists()]
            if exclusions:
                for frame in frames:
                    bad=np.array([(p,t,c) in exclusions for p,t,c in zip(frame.participant,frame.trial,frame.camera)])
                    if name=='m4_input_manifest.csv':
                        if bad.any():
                            frame['detail']=frame['detail'].astype(object)
                            frame.loc[bad,'status']='excluded'
                            frame.loc[bad,'detail']='No matching depth frames; released raw trial path is absent or vendor-marked invalid'
                    else:frame.drop(frame.index[bad],inplace=True)
            if frames:pd.concat(frames,ignore_index=True).to_csv(out/name,index=False)
    finally:
        if writer:writer.close()


def create_summaries(out):
    # Categoricals preserve repeated strings without duplicating millions of
    # Python strings; only columns needed for aggregation are read into memory.
    columns=['participant','camera','patch','primary','joint','valid','reason','error_mm','delta_x_mm','delta_y_mm','delta_z_mm']
    points=pq.read_table(out/'m4_depth_points.parquet',columns=columns).to_pandas(strings_to_categorical=True)
    for name,keys in [('m4_depth_joint_summary.csv',['camera','patch','primary','joint']),
                      ('m4_depth_subject_summary.csv',['participant','camera','patch','primary']),
                      ('m4_depth_pooled_summary.csv',['camera','patch','primary'])]:
        summarize_points(points,keys).to_csv(out/name,index=False)
    # A comparison on the intersection of valid measurements avoids implying an
    # accuracy improvement just because one method excludes more difficult points.
    common=pq.read_table(out/'m4_depth_points.parquet',columns=['participant','trial','camera','patch','processed_row','joint','valid','error_mm']).to_pandas(strings_to_categorical=True)
    common=common.pivot(index=['participant','trial','camera','processed_row','joint'],columns='patch',values='error_mm').dropna()
    matched=[]
    for camera,group in common.groupby(level='camera',observed=True):
        for patch in group.columns:
            values=group[patch].to_numpy()
            matched.append(dict(camera=camera,patch=patch,common_valid=len(values),mean_error_mm=values.mean(),rmse_mm=np.sqrt(np.mean(values**2)),median_error_mm=np.median(values),p95_error_mm=np.percentile(values,95)))
    pd.DataFrame(matched).to_csv(out/'m4_depth_matched_sampling.csv',index=False)


def table(frame,columns):
    s=frame[columns].copy()
    for name in s.select_dtypes(include='number'):
        if name not in ['attempted','valid','patch','common_valid']:s[name]=s[name].round(3)
    # Avoid a tabulate dependency in the reproducibility path.
    lines=['| '+' | '.join(map(str,s.columns))+' |','| '+' | '.join(['---']*len(s.columns))+' |']
    lines.extend('| '+' | '.join(map(str,row))+' |' for row in s.itertuples(index=False,name=None))
    return '\n'.join(lines)


def write_report(out):
    pooled=pd.read_csv(out/'m4_depth_pooled_summary.csv')
    subjects=pd.read_csv(out/'m4_depth_subject_summary.csv')
    manifest=pd.read_csv(out/'m4_input_manifest.csv')
    geometry=pd.read_csv(out/'m4_geometry_checks.csv')
    matched=pd.read_csv(out/'m4_depth_matched_sampling.csv')
    run=json.loads((out/'m4_run.json').read_text())
    active=manifest[manifest.status=='evaluated']
    subject_avg=subjects.groupby(['camera','patch','primary'],as_index=False)[['coverage_pct','mean_error_mm','rmse_mm']].mean()
    primary=pooled[pooled.primary]
    subject_primary=subject_avg[subject_avg.primary]
    trial_summary=pd.read_csv(out/'m4_depth_trial_summary.csv')
    speed_text=', '.join(f'{x:g}' for x in sorted(trial_summary.speed_mps.unique()))
    excluded=manifest[manifest.status!='evaluated']
    exclusions_text=(table(excluded[['participant','trial','detail']].drop_duplicates(),['participant','trial','detail'])
                     if len(excluded) else 'No input trials were excluded.')
    expected_camera_trials=run.get('planned_trials',0)*len(run['config']['cameras'])
    complete=(run.get('evaluated_camera_trials',0)>0 and len(manifest)==expected_camera_trials
              and run.get('evaluated_camera_trials',0)+run.get('excluded_camera_trials',0)==expected_camera_trials
              and len(geometry)==run.get('evaluated_camera_trials'))
    status='Validation completed on the documented eligible subset, with measurement limitations' if complete else 'Partial validation; input accounting requires review'
    text=f'''# Milestone 4 depth to metric 3D validation report

**Updated:** 2026-10-23  
**Status:** {status}  
**Previously completed:** milestones 0, 1, 2, 3 and 6

## Outcome

The depth lifting implementation and archive reader are built. The reference-depth geometry checks pass, and actual PNG depth has been compared with the aligned Xsens skeleton. The measured residuals quantify the limitations of this public-data reconstruction; they are not evidence of clinical joint-centre accuracy. No empirical millimetre acceptance threshold had been agreed for this milestone.

Evaluated **{active.participant.nunique()} participants, {active.trial.nunique()} straight trials and {len(active)} camera/trial combinations**, at the available speeds **{speed_text} m/s**. Frame step: **{run['config']['frame_step']}**. Both cameras are evaluated separately. Every selected processed row attempts all 23 joints with both nearest-pixel and 3×3 median depth. Missing/out-of-image points remain in the denominators.

## Input scope and exclusions

The input inventory contains {run.get('planned_trials',0)} processed straight trials. There are {len(excluded)} excluded camera/trial records. Complete trials with irreconcilable skeleton/sync rows or absent/provider-marked-invalid depth folders are excluded rather than repaired by guessing. All such cases are listed below. Missing joints within evaluated trials remain in coverage denominators.

{exclusions_text}

## Primary measured-depth results

The primary method is the 3×3 median of finite, positive depth samples. Errors are Euclidean distances in the aligned reference frame, in millimetres. Mean distance, RMSE and 95th percentile summarize valid points only; coverage includes all attempted points.

{table(primary,['camera','attempted','valid','coverage_pct','mean_error_mm','median_error_mm','rmse_mm','p95_error_mm'])}

Participant averages below give every participant equal weight. RMSE here is the mean of participant RMSEs, not the pooled RMSE. Coverage remains limited by the camera's field of view and missing depth.

{table(subject_primary,['camera','coverage_pct','mean_error_mm','rmse_mm'])}

![Per-joint measured error and coverage](figures/m4_joint_error_coverage.png)

## Geometry and calibration checks

- The maximum supplied-pixel projection residual is **{geometry.projection_max_abs_px.max():.6f} pixels**. The supplied integer pixels match the rounded projection on **{geometry.rounded_projection_match_pct.min():.3f}%** of finite projected points or more in every evaluated camera/trial record.
- The maximum exact projection/backprojection error is **{geometry.roundtrip_max_m.max():.3e} metres**. This is a numerical consistency test using reference depth, separate from the measured-depth results above.
- The saved skeleton's X/Y signs are flipped for optical projection. The supplied camera transform is applied in the direction used by the dataset exporter, despite its name. It is not assumed orthonormal; the full matrix inverse is used to reconstruct the aligned reference frame.
- Camera transforms have rotation-block determinant range **{geometry.transform_determinant.min():.6f} to {geometry.transform_determinant.max():.6f}** and orthogonality-residual norm range **{geometry.transform_orthogonality_norm.min():.6f} to {geometry.transform_orthogonality_norm.max():.6f}**. These are released calibration properties; no rigid fit was substituted.
- Depth images are 480×640 with integer millimetres; loaders convert once to metres. Intrinsics come from participant JSONs; no Orbbec placeholder calibration is used.

## Frame mapping and timing

There are **{int(geometry.missing_frame_rows.sum())} missing frame associations** and **{int(geometry.repeated_frame_rows.sum())} repeated depth-frame rows** across evaluated camera/trial records. The supplied exact filename IDs are used without shifting or reindexing. Repeated associations are retained, so the primary analysis weights supplied synchronized rows, not unique depth images.

Using available hardware stamps and the exporter convention Xsens sample/60, the largest absolute depth-to-Xsens timestamp residual is **{geometry.depth_xsens_timestamp_max_abs_ms.max():.3f} ms**. The median across camera/trial records of the mean residual is **{geometry.depth_xsens_timestamp_mean_ms.median():.3f} ms**. Supplied synchronization is preserved; no reference-dependent temporal correction is fitted. Timestamp residuals describe recorded alignment rather than independent verification of device-clock calibration.

## Nearest-pixel comparison

{table(pooled,['camera','patch','coverage_pct','mean_error_mm','rmse_mm'])}

The comparison below uses only the same joint/frame points that have valid estimates with both sampling methods. It prevents a coverage change from being mistaken for improved accuracy.

{table(matched,['camera','patch','common_valid','mean_error_mm','rmse_mm'])}

## Visual inspection

The pilot is participant00, straight 0.3 m/s corridor1. The primary 3×3 rule was specified before cohort evaluation and compared with nearest sampling on the pilot. First, middle and last frames are inspected for each camera. These overlays use supplied reference-derived image pixels; they do not test a pose estimator.

![Pilot posture depth overlays](figures/m4_pilot_posture_overlay.png)

![Pilot gait depth overlays](figures/m4_pilot_gait_overlay.png)

The largest retained residual from each camera is shown below. Positive depth readings can still be background or sensor artifacts; the primary rule rejects only non-positive/non-finite samples. A depth-range or foreground mask would be a separate method requiring its own validation, rather than an adjustment chosen to improve these results.

![Largest retained residuals](figures/m4_largest_residual_overlay.png)

## Interpretation and limitations

1. Numerical projection and unit handling are consistent. The reference-depth round trip is not independent validation: 2D pixels were generated from the same Xsens skeleton.
2. A depth camera measures visible surfaces, while Xsens estimates anatomical joint centres. Surface offsets, occlusion, background samples and released calibration/synchronization errors all contribute to measured residuals. No outlier rejection based on reference distance is applied.
3. The fields of view differ substantially. Whole-body coverage percentages must not be interpreted as lower-limb coverage; consult the per-joint CSV and plot. Missing points are not interpolated or filled using the reference.
4. The released gait/posture transform is non-rigid. Reproducing it verifies the dataset's convention but does not independently certify its physical calibration.
5. These results do not establish sagittal MediaPipe performance, the Orbbec rig's accuracy, accurate metric step length from raw depth, clinical validity or a benefit from fusion.

## Reproduction and outputs

From the package root, with the project dependencies installed:

```powershell
$env:PYTHONPATH="src"
python -m pytest -q
python scripts/m4_depth_validate.py --pilot
python scripts/m4_build_report.py --workers 4
# Rebuild summaries, figures and this report without re-decoding depth PNGs:
python scripts/m4_build_report.py --from-results
```

Calibration and frame audit: [m4_data_audit.md](m4_data_audit.md). The manifest, geometry checks, per-point Parquet, per-trial/joint/participant summaries, pooled summaries, matched-method comparison and `m4_run.json` are saved alongside this report. The run manifest records configuration, source hashes, timing and any exclusions. Participant shards and logs are retained in `m4_shards/` for inspection; no raw archive is extracted.

## Following work

Milestone 9 is the next planned implementation stage after this validation. Begin by auditing paired camera/IMU angle calibration, synchronization and Vicon reference suitability. Milestone 4's measured residuals must not be hidden or treated as proof of sufficient absolute position accuracy. Sagittal MediaPipe and side-view camera–IMU angle validation remain requirements for our own recording in milestone 10. Milestones 5, 7 and 8 remain parked.
'''
    (out/'Milestone4_Depth_3D_Report.md').write_text(text,encoding='utf-8')
    return complete


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='configs/m4_depth_validation.yaml')
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--from-results',action='store_true')
    parser.add_argument('--resume',action='store_true',help='Reuse finished participant shards; rerun unfinished participants only')
    args=parser.parse_args(argv)
    if args.workers<1:parser.error('workers must be positive')
    config=yaml.safe_load(Path(args.config).read_text())
    out=Path(config['reports']);out.mkdir(parents=True,exist_ok=True)
    started=time.perf_counter()
    if not args.from_results:
        trials=[p for p in list_trials(config['dataset']) if f"_{config['direction']}_" in p.name]
        participants=sorted({p.parts[-3] for p in trials})
        run={'started_utc':datetime.now(timezone.utc).isoformat(),'config':config,'status':'running','planned_trials':len(trials),'participants':participants,'workers':args.workers,'resumed':args.resume}
        (out/'m4_run.json').write_text(json.dumps(run,indent=2),encoding='utf-8')
        to_run=[]
        for participant in participants:
            shard=out/'m4_shards'/participant
            shard.mkdir(parents=True,exist_ok=True)
            saved=shard/'m4_run.json'
            if args.resume and saved.exists() and (shard/'m4_input_manifest.csv').exists():
                old=json.loads(saved.read_text())
                if old.get('status')=='finished' and old.get('config')==config:
                    print(participant+': reusing finished shard',flush=True)
                    continue
            to_run.append(participant)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures={pool.submit(run_shard,p,args.config,out):p for p in to_run}
            failures=[]
            for future in as_completed(futures):
                try:participant,code=future.result()
                except Exception as exc:
                    print(f'{futures[future]}: launch failed: {exc}',flush=True)
                    failures.append(futures[future])
                    continue
                print(f'{participant}: {"complete" if code==0 else "FAILED (inspect shard log)"}',flush=True)
                if code:failures.append(participant)
        shards=[out/'m4_shards'/p for p in participants]
        if failures:raise RuntimeError(f'Shard validation failed: {failures}; inspect run.log; batch not marked complete')
        merge_shards(shards,out)
        manifest=pd.read_csv(out/'m4_input_manifest.csv')
        run.update(status='finished',finished_utc=datetime.now(timezone.utc).isoformat(),elapsed_s=time.perf_counter()-started,
                   evaluated_camera_trials=int((manifest.status=='evaluated').sum()),excluded_camera_trials=int((manifest.status!='evaluated').sum()),
                   shard_runs={p:json.loads((out/'m4_shards'/p/'m4_run.json').read_text()) for p in participants})
        (out/'m4_run.json').write_text(json.dumps(run,indent=2),encoding='utf-8')
    create_summaries(out)
    # Reuse the audit implementation for the merged cohort.
    from m4_depth_validate import write_audit
    write_audit(out,pd.read_csv(out/'m4_input_manifest.csv'),pd.read_csv(out/'m4_geometry_checks.csv'),config)
    from m4_make_figures import main as figures
    figures(['--reports',str(out),'--dataset',config['dataset']])
    complete=write_report(out)
    print('Report:',out/'Milestone4_Depth_3D_Report.md',flush=True)
    return 0 if complete else 1


if __name__=='__main__':raise SystemExit(main())
