"""Inventory local angle-fusion candidates without fitting alignment to truth.

Run: python scripts/m9_input_audit.py --config configs/m9_fusion.yaml
This audit records evidence gaps. Candidate files are not validated paired data.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import numpy as np
import pandas as pd
import scipy.io as sio
import yaml

ROOT=Path(__file__).resolve().parents[1]


def run(config_path):
    cfg=yaml.safe_load(config_path.read_text(encoding='utf-8'))['audit']
    kuroot=ROOT/cfg['kuopio_root']; reports=ROOT/cfg['reports_dir'];reports.mkdir(parents=True,exist_ok=True)
    manifest=ROOT/cfg['evidence_manifest']
    rows=[]; pilots=[]
    for folder in sorted(kuroot.glob('[0-9][0-9]')):
        mats=sorted((folder/'imu_extracted').glob('data_*.mat'))
        if not mats:continue
        for mat in mats:
            trial=mat.stem.removeprefix('data_')
            files=sorted((folder/'openpose'/f'json_{trial}').glob('*_keypoints.json'))
            ids=[int(m.group(1)) for f in files if (m:=re.search(r'_stance_(\d+)_keypoints\.json$',f.name))]
            time_fields=[]
            if files:
                data=json.loads(files[0].read_text(encoding='utf-8'))
                time_fields=[k for k in data if k.lower() in ('time','timestamp','frame_time','capture_time','timecode')]
            c3d=folder/'mocap'/f'{trial}.c3d'
            rows.append(dict(subject=int(folder.name),trial=trial,
                imu_path=str(mat.relative_to(ROOT)),vicon_path=str(c3d.relative_to(ROOT)),
                imu_present=True,vicon_present=c3d.exists(),camera_frames=len(files),
                first_frame_counter=ids[0] if ids else np.nan,
                last_frame_counter=ids[-1] if ids else np.nan,
                nonconsecutive_frame_steps=int((np.diff(ids)!=1).sum()) if len(ids)>1 else 0,
                nominal_camera_span_s=(ids[-1]-ids[0])/100 if len(ids)>1 else 0.,
                camera_time_fields=';'.join(time_fields),
                pairing_evidence='not_verified',eligible_for_independent_angle_ablation=False))
        # Read one MAT per subject to inspect the actual channel/time metadata.
        m=sio.loadmat(mats[0],squeeze_me=True,struct_as_record=False)['sensors']
        sensor=getattr(m,m._fieldnames[0]); fields=list(sensor._fieldnames)
        clock=np.asarray(sensor.time,dtype=float).ravel()
        dt=np.diff(clock)/100.  # convention explicitly documented in the release readme
        pilots.append(dict(subject=int(folder.name),trial=mats[0].stem.removeprefix('data_'),
            sensor=m._fieldnames[0],fields=fields,n_quaternions=int(len(sensor.quaternion)),
            raw_time_first=float(clock[0]),raw_time_last=float(clock[-1]),
            median_time_step_s=float(np.median(dt)) if len(dt) else None,
            nonpositive_time_steps=int((dt<=0).sum()),
            sensor_to_segment_calibration_field=any(k in fields for k in ['sensor_to_segment','sensorToSegment','segment_axis','segment_calibration']),
            explicit_gyroscope_field=any('gyro' in k.lower() for k in fields)))
    inventory=pd.DataFrame(rows)
    inventory.to_csv(reports/'m9_kuopio_input_inventory.csv',index=False)
    paired=inventory[(inventory.camera_frames>0)&inventory.vicon_present] if len(inventory) else inventory
    # A file existing is not proof of its calibration/clock provenance. A later
    # runner must validate evidence and content; this inventory never greenlights it.
    evidence=dict(status='in_progress',candidate_trials=int(len(inventory)),
        subjects=int(inventory.subject.nunique()) if len(inventory) else 0,
        candidates_with_camera_and_vicon=int(len(paired)),
        zero_start_camera_counters=int((paired.first_frame_counter==0).sum()) if len(paired) else 0,
        median_camera_span_s=float(paired.nominal_camera_span_s.median()) if len(paired) else None,
        camera_files_with_explicit_time_field=int(paired.camera_time_fields.ne('').sum()) if len(paired) else 0,
        evidence_manifest=str(manifest.relative_to(ROOT)),evidence_manifest_present=manifest.exists(),
        verified_eligible_trials=0,eligibility_note='No verified per-trial evidence has been ingested; this is not a claim that no future valid comparison is possible.',
        pilot_mats=pilots,
        blockers=['Verified mapping from each camera clip counter to IMU/Vicon trial time is not established.',
                  'Verified sensor-to-segment calibration and a shared signed joint-angle definition are not established.',
                  'A subject-level development/evaluation split and independent-reference provenance must be frozen before fitting or evaluation.'])
    sources=[config_path,Path(__file__),ROOT/'src/gait/fusion/fusion.py',ROOT/'src/gait/validation/fusion.py',
             ROOT/'src/gait/io/kuopio.py',kuroot.parent/'readme.txt']
    evidence['source_sha256']={str(p.resolve().relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    (reports/'m9_input_audit.json').write_text(json.dumps(evidence,indent=2,allow_nan=False),encoding='utf-8')
    report=f'''# Milestone 9 input suitability audit

The [Milestone 9 report](Milestone9_Camera_IMU_Fusion_Report.md) records project status, conditional real-data results and strict validation requirements. This audit inventories local inputs without deriving camera–reference alignment or sensor calibration from evaluation truth.

This is a file-availability inventory, not the accepted Milestone 3 subset or an approval of trial/reference quality. Participant invalid-trial metadata, missing markers and per-trial timestamp/calibration validity still require qualification before admission.

## Kuopio local evidence

- {evidence['candidate_trials']} IMU trial files across {evidence['subjects']} subjects.
- {evidence['candidates_with_camera_and_vicon']} candidates also have OpenPose frames and a Vicon C3D file.
- {evidence['zero_start_camera_counters']} of those camera clips begin at counter zero; median nominal span {evidence['median_camera_span_s']:.3f} s at the loader's 100 Hz convention.
- {evidence['camera_files_with_explicit_time_field']} inspected first-frame JSONs expose a recognized absolute-time field.
- One MAT per subject was inspected. The actual sensor fields and timestamp diagnostics are saved in `m9_input_audit.json`; this sampling does not validate every trial's clock or calibration.
- Pairing evidence manifest exists: **{evidence['evidence_manifest_present']}**. No evidence entries have been verified or ingested by this inventory. **0 trials are currently approved for independent angle-fusion evaluation.** This is an evidence gate, not proof that the dataset could never support the experiment.

The released readme specifies sensor orientation and sensor locations. The inspected pilot MAT fields do not explicitly supply the limb-axis calibration required by our angle definition. Existing Milestone 6 segment-axis defaults must not be applied to strapped sensor quaternions as if that calibration were known. Camera contact alignment from Milestone 3 also does not independently establish a unique full-waveform camera-to-trial clock mapping.

## Other available datasets

| Dataset | Use and limitation for Milestone 9 |
|---|---|
| Toronto | Camera and Xsens timing streams exist. Current camera evidence is head-on; Xsens cannot simultaneously be the fused IMU input and its independent reference. |
| Multi-gait-posture | Measured depth and Xsens association were audited in M4. Supplied 2D joint pixels are projected from Xsens; reusing those pixels and the same skeleton as independent pose truth would be circular. |
| PhysioNet multimodal gait | Supports IMU/force-plate timing and implementation checks; the current local data path does not provide an independent camera-angle stream. |

## Required evidence before real-data ablation

1. Document a camera-clip-to-trial time mapping from an independent synchronization/calibration source, preserving gaps and actual timestamps.
2. Document sensor-to-segment axes, common joint, plane, sign, angular units and zero. Fit any necessary calibration on development/calibration data only.
3. Identify an independent reference and freeze participant-level development/evaluation membership. Do not fit per-trial offsets, signs or gain to held-out reference angles.
4. Compare camera-only, IMU-only and fused errors on the same finite sample intersection, and report each method's available coverage separately.
5. If this cannot be established from public data, run the required Milestone 10 pilot as a dependency before claiming Milestone 9's empirical result. Unit tests and a synthetic demo cannot close that evidence gap.

## Reproduction and outputs

Run `python scripts/m9_input_audit.py --config configs/m9_fusion.yaml` from the package root. Inventory: `reports/m9_kuopio_input_inventory.csv`. Pilot metadata, blockers and source hashes: `reports/m9_input_audit.json`.
'''
    (reports/'Milestone9_Input_Audit.md').write_text(report,encoding='utf-8')
    print(json.dumps({k:evidence[k] for k in ['status','candidate_trials','subjects','candidates_with_camera_and_vicon','zero_start_camera_counters','median_camera_span_s','verified_eligible_trials']}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--config',type=Path,default=ROOT/'configs/m9_fusion.yaml')
    run(parser.parse_args().config.resolve())
