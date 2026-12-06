"""Audit and validate archived depth against the aligned Xsens joint centres.

Run from the package root, with PYTHONPATH=src:
  python scripts/m4_depth_validate.py --pilot
  python scripts/m4_depth_validate.py

The pilot writes reports/m4_pilot/; the batch writes reports/m4_*. No full
participant extraction or reference-fitted spatial/timing correction is used.
"""
from __future__ import annotations
import argparse
from collections import OrderedDict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
from zipfile import BadZipFile

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from gait.io.multi_gait_posture import RawParticipant, aligned_trial_arrays, list_trials, JOINTS
from gait.pose.depth_lift import project, backproject, transform_points, lift_points
from gait.validation.depth import summarize_points


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audit_camera(raw, trial, camera, reference, pixels, sync, tolerance):
    frames = raw.frames(trial, camera)
    ids = sync[f"depth_{camera}_idx"].to_numpy(dtype=int)
    if not frames or not any(i in frames for i in ids):
        raise ValueError("No matching depth frames in the released trial path; absent or vendor-marked invalid raw trial")
    camera_ref = transform_points(reference, raw.reference_to_camera(camera))
    projected = project(camera_ref, raw.intrinsics(camera))
    finite = np.isfinite(projected).all(axis=-1) & np.isfinite(pixels).all(axis=-1)
    residual = np.abs(projected[finite] - pixels[finite])
    pixel_max = float(residual.max()) if residual.size else np.nan
    if not residual.size or pixel_max > tolerance:
        raise ValueError(f"Projection/grid mismatch {camera}: max pixel residual {pixel_max}")
    # Separate exact projection/backprojection consistency from rounded supplied
    # pixels and their reference-depth quantization error.
    rt = backproject(projected[..., 0], projected[..., 1], camera_ref[..., 2], raw.intrinsics(camera))
    err = np.linalg.norm(rt[finite] - camera_ref[finite], axis=-1)
    rounded = backproject(pixels[..., 0], pixels[..., 1], camera_ref[..., 2], raw.intrinsics(camera))
    rounded_err = np.linalg.norm(rounded[finite] - camera_ref[finite], axis=-1) * 1000
    present = np.array([i in frames for i in ids])
    depth_t = np.array([frames[i].timestamp_s if i in frames else np.nan for i in ids])
    start = raw.sync_start(trial)
    # Exporter uses zero-based Xsens sample positions at 60 Hz (not CSV Frame).
    xsens_t = start + sync.xsense_idx.to_numpy() / 60 if start is not None else np.full(len(ids), np.nan)
    dt = (depth_t - xsens_t)*1000
    finite_dt = dt[np.isfinite(dt)]
    r = raw.posture_optical_to_gait[:3, :3]
    return dict(camera=camera, processed_rows=len(sync), raw_depth_frames=len(frames),
                missing_frame_rows=int((~present).sum()), repeated_frame_rows=int(len(ids)-len(np.unique(ids))),
                projection_max_abs_px=pixel_max,
                rounded_projection_match_pct=100*float(np.all(np.rint(projected[finite]) == pixels[finite], axis=1).mean()),
                roundtrip_max_m=float(err.max()),
                rounded_reference_depth_mean_mm=float(rounded_err.mean()),
                depth_xsens_timestamp_mean_ms=float(finite_dt.mean()) if len(finite_dt) else np.nan,
                depth_xsens_timestamp_p95_abs_ms=float(np.percentile(np.abs(finite_dt),95)) if len(finite_dt) else np.nan,
                depth_xsens_timestamp_max_abs_ms=float(np.max(np.abs(finite_dt))) if len(finite_dt) else np.nan,
                hardware_stamp_present=start is not None,
                transform_determinant=float(np.linalg.det(r)),
                transform_orthogonality_norm=float(np.linalg.norm(r.T @ r-np.eye(3))),
                intrinsics_json=raw.intrinsic_member, extrinsics_json=raw.extrinsic_member,
                **raw.intrinsics(camera)), camera_ref


def measure_trial(raw, trial, camera, reference, camera_ref, pixels, sync, config):
    frame_ids = raw.frames(trial,camera)
    rows = np.arange(0,len(sync),config["frame_step"])
    transform = raw.reference_to_camera(camera)
    inverse = np.linalg.inv(transform)
    nj = len(JOINTS)
    outputs = []
    cache = OrderedDict()
    shape = None
    for patch in (config["primary_patch"], config["comparison_patch"]):
        outputs.append(dict(xyz=np.full((len(rows),nj,3),np.nan), valid=np.zeros((len(rows),nj),bool),
                            z=np.full((len(rows),nj),np.nan), samples=np.zeros((len(rows),nj),int),
                            reason=np.full((len(rows),nj),"missing_frame",dtype='<U24')))
    timestamps = np.full(len(rows),np.nan)
    png_members = []
    for k,i in enumerate(rows):
        frame_id = int(sync.iloc[i][f"depth_{camera}_idx"])
        frame = frame_ids.get(frame_id)
        png_members.append(frame.member if frame else '')
        if frame is None:
            continue
        timestamps[k]=frame.timestamp_s
        if frame_id in cache:
            depth=cache[frame_id]
        else:
            depth=raw.read_depth(frame)
            cache[frame_id]=depth
            if len(cache)>4:cache.popitem(last=False)
        if depth.shape != (480,640):
            raise ValueError(f"Unexpected registered depth grid {depth.shape}; no implicit resize allowed")
        shape=depth.shape
        for out,patch in zip(outputs,(config["primary_patch"],config["comparison_patch"])):
            result=lift_points(pixels[i],depth,raw.intrinsics(camera),patch)
            ref_valid=np.isfinite(camera_ref[i]).all(axis=-1)&(camera_ref[i,:,2]>0)
            result.reason[~ref_valid]='invalid_reference'
            result.valid &= ref_valid
            xyz=transform_points(result.xyz,inverse)
            xyz[~result.valid]=np.nan
            out['xyz'][k]=xyz
            out['valid'][k]=result.valid
            out['z'][k]=result.depth_m
            out['samples'][k]=result.valid_samples
            out['reason'][k]=result.reason
    frames=[]
    for out,patch in zip(outputs,(config["primary_patch"],config["comparison_patch"])):
        reference_selected=reference[rows]
        delta=(out['xyz']-reference_selected)*1000
        df=pd.DataFrame({
            'participant':raw.participant,'trial':trial.name,'speed_mps':float(trial.parent.name.split('_')[-1]),
            'camera':camera,'patch':patch,'primary':patch==config['primary_patch'],
            'joint':np.tile(JOINTS,len(rows)),'processed_row':np.repeat(sync.index[rows].to_numpy(),nj),
            'depth_frame_id':np.repeat(sync.iloc[rows][f'depth_{camera}_idx'].to_numpy(),nj),
            'xsens_sample_id':np.repeat(sync.iloc[rows].xsense_idx.to_numpy(),nj),
            'depth_timestamp_s':np.repeat(timestamps,nj),'png_member':np.repeat(png_members,nj),
            'pixel_u':pixels[rows,:,0].ravel(),'pixel_v':pixels[rows,:,1].ravel(),
            'depth_m':out['z'].ravel(),'valid_samples':out['samples'].ravel(),
            'valid':out['valid'].ravel(),'reason':out['reason'].ravel(),
            'error_mm':np.linalg.norm(delta,axis=-1).ravel(),
        })
        for j,axis in enumerate('xyz'):
            df[f'estimate_{axis}_m']=out['xyz'][...,j].ravel()
            df[f'reference_{axis}_m']=reference_selected[...,j].ravel()
            df[f'delta_{axis}_mm']=delta[...,j].ravel()
        frames.append(df)
    return pd.concat(frames,ignore_index=True),shape


def write_audit(out,manifest,checks,config):
    accepted=manifest[manifest.status=='evaluated']
    bad=manifest[manifest.status!='evaluated']
    text=f'''# Milestone 4 data audit

Run time in UTC: {datetime.now(timezone.utc).isoformat()}

Evaluated {accepted.trial.nunique() if len(accepted) else 0} trials from {accepted.participant.nunique() if len(accepted) else 0} participants; {len(bad)} camera/trial records excluded or failed. Cameras: {', '.join(config['cameras'])}. Frame step: {config['frame_step']}. Primary patch: {config['primary_patch']}×{config['primary_patch']}; comparison: {config['comparison_patch']}×{config['comparison_patch']}.

## Verified data conventions

- Raw 480×640 single-channel registered PNG depth contains integer millimetres. Zero denotes missing depth. Convert to metres once in `RawParticipant.read_depth()`; sampling rejects non-positive/non-finite depth.
- Participant intrinsic JSONs supply a 4×4 pinhole matrix per camera. The supplied pixels match projection on this registered depth grid. No undistortion or image resizing is applied; no separate distortion coefficients are supplied in those JSONs.
- The aligned skeleton uses a posture-camera-related frame. The dataset exporter flips X and Y signs before image projection. We reproduce this exactly with diag(-1,-1,1,1).
- Although named `CamGaitToPostureTransform`, the exporter applies that matrix to posture optical coordinates to obtain gait optical coordinates. We reproduce the application direction and use its full matrix inverse to return measured points to the aligned reference frame. It is not assumed to be a rigid rotation: determinant and orthogonality residuals are in the geometry CSV.
- Supplied 2D joint pixels are rounded projections of the same supplied Xsens reference. Projection/backprojection consistency and reference-depth quantization are therefore geometry checks, not independent sensor accuracy results.
- Sync CSV rows are paired with identical row identifiers in all skeleton CSVs. Sync depth values are exact filename frame IDs, including repeated IDs. We do not shift indices or pair by row position within a sorted ZIP.
- Xsens sync values are zero-based sample positions at 60 Hz in the exporter. Timestamp residuals are computed from the hardware sync stamp when supplied; no timing shift is fitted. Repeated frames remain in the supplied row-wise evaluation and are counted in the audit.
- Calibration JSONs are read directly from immutable ZIP members; no participant archives are expanded. ZIP reads verify member CRCs. Archive sizes/mtimes and input/calibration hashes are recorded in the input manifest.

## Measurement rules

All 23 supplied joints are attempted. Out-of-image pixels, invalid depth, missing frames and invalid references remain explicit rows with reasons. A nearest-pixel baseline is compared with the median of valid samples in a clipped 3×3 patch. A point outside the image is never clamped to the boundary. No depth is substituted from the reference, and no reference-dependent outlier rejection, alignment fit or accuracy threshold is used.

Primary statistics use actual measured PNG depth. Those depths represent visible body surfaces or other surfaces along the ray, whereas the Xsens reference represents internal joint centres. Occlusion, limited fields of view, clothing and backgrounds remain in the measured residuals. The registered images' distortion convention is established by the released projection/grid agreement, not an independent optical calibration experiment.

See `m4_input_manifest.csv` for per-trial inclusion and exclusions, `m4_geometry_checks.csv` for projection and timestamp checks, and `m4_run.json` for the recorded configuration and code hashes.
'''
    if len(checks):
        text+=f"\nAcross evaluated camera/trial records: maximum supplied-pixel projection residual {checks.projection_max_abs_px.max():.6f} px; maximum exact geometry round-trip error {checks.roundtrip_max_m.max():.3e} m; missing frame rows {int(checks.missing_frame_rows.sum())}; repeated frame rows {int(checks.repeated_frame_rows.sum())}.\n"
    if len(bad):text+='\n## Exclusions\n\n'+bad[['participant','trial','camera','status','detail']].to_csv(index=False)
    (out/'m4_data_audit.md').write_text(text,encoding='utf-8')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='configs/m4_depth_validation.yaml')
    parser.add_argument('--pilot',action='store_true')
    parser.add_argument('--participants',nargs='+')
    parser.add_argument('--cameras',nargs='+',choices=['posture','gait'])
    parser.add_argument('--frame-step',type=int)
    parser.add_argument('--max-trials',type=int)
    parser.add_argument('--output')
    args=parser.parse_args(argv)
    config=yaml.safe_load(Path(args.config).read_text())
    if args.cameras:config['cameras']=args.cameras
    if args.frame_step is not None:config['frame_step']=args.frame_step
    if config['frame_step']<1:parser.error('frame-step must be positive')
    if config['primary_patch']==config['comparison_patch']:parser.error('Use different primary/comparison patches')
    base=Path(config['dataset'])
    out=Path(args.output or config['reports'])
    if args.pilot and not args.output:out=out/'m4_pilot'
    out.mkdir(parents=True,exist_ok=True)
    trials=[p for p in list_trials(base) if f"_{config['direction']}_" in p.name]
    if args.participants:trials=[p for p in trials if p.parts[-3] in args.participants]
    if args.pilot:trials=[p for p in trials if p.name=='participant00_straight_0.3_corridor1']
    if args.max_trials:trials=trials[:args.max_trials]
    if not trials:parser.error('No matching processed trials')
    point_path=out/'m4_depth_points.parquet'
    writer=None
    manifest=[];checks=[];summaries=[];joint_summaries=[]
    started=time.perf_counter()
    run={'started_utc':datetime.now(timezone.utc).isoformat(),'config':config,'arguments':vars(args),
         'planned_trials':len(trials),'status':'running','python':sys.version,
         'code_sha256':{p:sha256(p) for p in ['scripts/m4_depth_validate.py','src/gait/pose/depth_lift.py','src/gait/io/multi_gait_posture.py','src/gait/validation/depth.py']}}
    (out/'m4_run.json').write_text(json.dumps(run,indent=2),encoding='utf-8')
    try:
        for participant in sorted({p.parts[-3] for p in trials}):
            with RawParticipant(participant,base) as raw:
                for trial in [p for p in trials if p.parts[-3]==participant]:
                    try:
                        reference,pixels,sync=aligned_trial_arrays(trial)
                    except ValueError as exc:
                        for camera in config['cameras']:
                            manifest.append(dict(participant=participant,trial=trial.name,camera=camera,
                                                 archive=str(raw.path),status='excluded',detail=f'Input association error: {exc}',
                                                 skeleton3d_sha256=sha256(trial/'aligned_skeleton_3d.csv'),
                                                 sync_sha256=sha256(trial/'synchronized_data_idx.csv')))
                        print(f'EXCLUDED {trial.name}: {exc}',flush=True)
                        pd.DataFrame(manifest).to_csv(out/'m4_input_manifest.csv',index=False)
                        continue
                    for camera in config['cameras']:
                        info=dict(participant=participant,trial=trial.name,camera=camera,
                                  archive=str(raw.path),archive_bytes=raw.path.stat().st_size,
                                  archive_mtime_ns=raw.path.stat().st_mtime_ns,
                                  intrinsic_sha256=hashlib.sha256(raw.zip.read(raw.intrinsic_member)).hexdigest(),
                                  extrinsic_sha256=hashlib.sha256(raw.zip.read(raw.extrinsic_member)).hexdigest(),
                                  skeleton3d_sha256=sha256(trial/'aligned_skeleton_3d.csv'),
                                  skeleton2d_sha256=sha256(trial/f'aligned_skeleton_2d_{camera}.csv'),
                                  sync_sha256=sha256(trial/'synchronized_data_idx.csv'),
                                  coordinate_frame='aligned_Xsens_posture_frame',depth_unit='m_after_load')
                        try:
                            check,cam_ref=audit_camera(raw,trial,camera,reference,pixels[camera],sync,config['projection_rounding_tolerance_px'])
                            if check['roundtrip_max_m']>config['geometry_tolerance_m']:
                                raise ValueError('Exact geometry round-trip tolerance exceeded')
                            points,shape=measure_trial(raw,trial,camera,reference,cam_ref,pixels[camera],sync,config)
                            table=pa.Table.from_pandas(points,preserve_index=False)
                            if writer is None:writer=pq.ParquetWriter(point_path,table.schema,compression='zstd')
                            writer.write_table(table)
                            summaries.append(summarize_points(points,['participant','trial','speed_mps','camera','patch','primary']))
                            joint_summaries.append(summarize_points(points,['participant','trial','camera','patch','primary','joint']))
                            checks.append(dict(participant=participant,trial=trial.name,**check))
                            info.update(status='evaluated',detail='',rows_evaluated=len(points)//(len(JOINTS)*2),
                                        png_height=shape[0] if shape else 0,png_width=shape[1] if shape else 0)
                            print(f"{participant} {trial.name} {camera}: {int(points.valid.sum())}/{len(points)} valid; elapsed {time.perf_counter()-started:.1f}s",flush=True)
                        except (ValueError,KeyError,BadZipFile,OSError) as exc:
                            info.update(status='excluded',detail=f'{type(exc).__name__}: {exc}')
                            print(f"EXCLUDED {trial.name} {camera}: {exc}",flush=True)
                        manifest.append(info)
                    pd.DataFrame(manifest).to_csv(out/'m4_input_manifest.csv',index=False)
    finally:
        if writer is not None:writer.close()
    manifest_df=pd.DataFrame(manifest)
    checks_df=pd.DataFrame(checks)
    checks_df.to_csv(out/'m4_geometry_checks.csv',index=False)
    if summaries:
        pd.concat(summaries,ignore_index=True).to_csv(out/'m4_depth_trial_summary.csv',index=False)
        pd.concat(joint_summaries,ignore_index=True).to_csv(out/'m4_depth_trial_joint_summary.csv',index=False)
    write_audit(out,manifest_df,checks_df,config)
    run.update(status='finished' if summaries else 'no_evaluable_trials',elapsed_s=time.perf_counter()-started,
               evaluated_camera_trials=int((manifest_df.status=='evaluated').sum()),excluded_camera_trials=int((manifest_df.status!='evaluated').sum()),
               finished_utc=datetime.now(timezone.utc).isoformat())
    (out/'m4_run.json').write_text(json.dumps(run,indent=2),encoding='utf-8')
    print(json.dumps({k:run[k] for k in ('status','elapsed_s','evaluated_camera_trials','excluded_camera_trials')}))
    # Documented source-data exclusions do not turn an otherwise completed
    # validation into a software failure. They remain in manifest/run/report.
    return 0 if summaries else 1


if __name__=='__main__':raise SystemExit(main())
