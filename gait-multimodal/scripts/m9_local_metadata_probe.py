"""Inspect existing Kuopio archive metadata; never infer a held-out alignment.

This deeper local-first probe does not admit evaluation trials or change the
fusion verification flags. It examines calibration files, recorded analog
channels and actual per-sensor clock/orientation lengths on one trial/subject.
"""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json
import numpy as np
import scipy.io as sio
import ezc3d

ROOT = Path(__file__).resolve().parents[1]


def run():
    base=ROOT/'data/external/kuopio-gait'
    archive=base/'measurement_data_1_to_17.zip'
    pilots=[]
    with ZipFile(archive) as z:
        names=z.namelist()
        calibration=[n for n in names if n.endswith('.c3d') and '/mocap/calib_' in n]
        imu_calibration=[n for n in names if '/imu' in n and any(s in Path(n).name.lower() for s in ('static','calib','sara','score'))]
        video=[n for n in names if Path(n).suffix.lower() in ('.mp4','.avi','.mov','.mkv')]
        sidecars=[n for n in names if Path(n).suffix.lower() in ('.csv','.json','.xml','.txt','.yaml','.yml','.xlsx','.md') and '/openpose/' not in n]
        for folder in sorted((base/'extracted').glob('[0-9][0-9]')):
            mats=sorted((folder/'imu_extracted').glob('data_*.mat'))
            if not mats: continue
            mat=mats[0]; trial=mat.stem.removeprefix('data_')
            m=sio.loadmat(mat,squeeze_me=True,struct_as_record=False)['sensors']
            sensors=[]
            for key in m._fieldnames:
                s=getattr(m,key); t=np.asarray(s.time).ravel(); q=np.asarray(s.quaternion)
                sensors.append(dict(sensor=key,n_clock=len(t),n_quaternions=len(q),
                    clock_minus_quaternion_count=len(t)-len(q),
                    time_first=float(t[0]),time_last=float(t[-1]),
                    nonpositive_clock_steps=int((np.diff(t)<=0).sum()),
                    sdi_all_zero=bool(np.all(np.asarray(s.sdi)==0)),
                    rotation_shape=list(np.asarray(s.rotationMatrix).shape)))
            cpath=folder/'mocap'/f'{trial}.c3d'
            c=ezc3d.c3d(str(cpath))
            p=c['parameters']; analog=p['ANALOG']['LABELS']['value']
            raw=c['data']['analogs']; data=raw.transpose(1,2,0).reshape(len(analog),-1)
            chans=[]
            for i,label in enumerate(analog):
                if any(v in label.lower() for v in ('electric','voltage','sync','trigger')):
                    a=data[i]; chans.append(dict(label=label,min=float(a.min()),max=float(a.max()),
                        median=float(np.median(a)),range=float(np.ptp(a))))
            params=list(p.get('PROCESSING',{}))
            pilots.append(dict(subject=int(folder.name),trial=trial,sensors=sensors,
                c3d_frames=int(c['data']['points'].shape[-1]),point_rate_hz=float(p['POINT']['RATE']['value'][0]),
                analog_rate_hz=float(p['ANALOG']['RATE']['value'][0]),analog_candidates=chans,
                optical_processing_parameter_count=len(params)-('__METADATA__' in params),
                optical_processing_has_sara=any('sara' in n.lower() for n in params),
                imu_calibration_named_processing_fields=[n for n in params if any(x in n.lower() for x in ['xsens','imu','b42d'])]))
        sample_xcp=next(n for n in names if n=='01/mocap/l_comf_01.xcp')
        xcp=z.read(sample_xcp).decode('utf-8',errors='replace')
        xml_header=xcp[:1200]
    evidence=dict(date='2026-10-24',scope='ZIP central directory; one IMU/walking C3D pilot per available subject; one XCP header',
        archive=str(archive.relative_to(ROOT)),archive_members=len(names),
        optical_calibration_c3d_count=len(calibration),optical_calibration_c3d_members=calibration,
        calibration_named_imu_members=imu_calibration,raw_video_members=video,non_openpose_metadata_members=sidecars,
        xcp_sample_member=sample_xcp,xcp_sample_header=xml_header,pilots=pilots,
        pilot_sensor_streams=sum(len(p['sensors']) for p in pilots),
        pilot_streams_with_length_mismatch=sum(s['n_clock']!=s['n_quaternions'] for p in pilots for s in p['sensors']),
        admitted_evaluation_trials=0,
        conclusion='Local files provide optical calibration and candidate analog synchronization channels. Their relationship to camera clip origins and IMU clocks is unverified. No implicit truncation, time shift or held-out calibration is permitted.')
    sources=[Path(__file__),base/'readme.txt',base/'OpenPose_to_keypoint_table.m']
    evidence['source_sha256']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    out=ROOT/'reports/m9_local_metadata_probe.json'
    out.write_text(json.dumps(evidence,indent=2,allow_nan=False),encoding='utf-8')
    text=f'''# Milestone 9 local-first dataset investigation

Historical investigation from 24 October 2026. See the [Milestone 9 report](Milestone9_Camera_IMU_Fusion_Report.md) for the full input checks, conditional evaluation and closeout.

## What was inspected locally

The existing Kuopio archive contains {len(names):,} entries. Its directory was inspected without extracting or redownloading the archive. Actual IMU and walking C3D content was inspected for one trial per available subject ({len(pilots)} subjects, {evidence['pilot_sensor_streams']} sensor streams). This sampling does not certify every trial. Details and source hashes are in `m9_local_metadata_probe.json`.

## New evidence

- **{len(calibration)} optical calibration C3D files** are present, including static, SARA and SCoRE-labelled captures. The walking C3D processing parameters also retain optical segment/axis information. These support investigation of an independent optical knee reference; they are not automatically IMU sensor-to-segment calibration.
- **{len(imu_calibration)} calibration/static-named IMU archive entries** and **{len(video)} raw-video entries** were found by the stated filename search. This does not prove that usable calibration cannot be recovered from other recording segments.
- Walking C3Ds expose candidate analog channels such as `Electric Potential.StartStop` and `Electric Potential.EEGSync`. Channel ranges are recorded per pilot. A label or pulse alone does not identify the camera clip's first frame or establish which IMU sample corresponds to it.
- **{evidence['pilot_streams_with_length_mismatch']}/{evidence['pilot_sensor_streams']} pilot IMU streams have unequal clock and quaternion row counts.** For subject 01 `l_comf_01`, the first sensor has 971 timestamps and 972 orientation rows; the optical trial has 973 frames. Dropping or appending a sample without evidence would introduce an unknown alignment convention.
- OpenPose stance clips restart their frame counters at zero, as established in the preceding 926-clip inventory. The supplied MATLAB reader extracts keypoints but does not supply a clip-to-trial time-origin map.

## Original local data qualification plan

1. Qualify a small local knee-flexion pilot, starting with Kuopio subject 01. Parse optical static/functional calibration, analog channels and raw-IMU metadata. Establish the timestamp/orientation row convention before deriving angular rates from sensor orientations.
2. Recover the camera clip origin from documented acquisition/cropping metadata or a uniquely identifiable independent sync event. Do not use the evaluated optical angle to select a per-trial lag, phase, sign or scale.
3. Calibrate sensor-to-segment rotation using a separately designated static/functional calibration recording. Development-only axis estimation is an alternative only when its transfer to the evaluation recordings and sensor remounting assumptions are documented. Optical calibration labels alone are insufficient.
4. Freeze an explicit participant split after eligibility is known, preserving separate calibration, development and evaluation roles. Do not use held-out optical angles for tuning, exclusions or synchronization.
5. Produce camera-only, IMU-only and fused knee angles, evaluate identical valid reference samples, and report separate coverage and dropout recovery. Keep the optical reference independent of fusion inputs.
6. If steps 1-3 cannot be supported by the released local files, consult the provider's acquisition documentation online for the missing mapping/calibration evidence. New data are a fallback, not the default. If the evidence is not released, collect the minimum synchronized local pilot under Milestone 10 as a dependency, with an independent angle reference.

## Original strict validation gate

Deliver a validated input adapter/evidence manifest, frozen configuration and participant split, real-data signals and ablation tables, uncertainty/failure analysis, reproducible scripts and a shareable Milestone 9 report. Record whether fusion beats both baselines; a negative empirical result is reportable, while synthetic improvement is not real-data validation. **0 trials are admitted by this probe.**

See the [current project status](../../PROJECT_STATUS.md) for the active milestone and recording status.

Run from the package root with `PYTHONPATH=src`: `python scripts/m9_local_metadata_probe.py`.
'''
    (ROOT/'reports/Milestone9_Local_Dataset_Plan.md').write_text(text,encoding='utf-8')
    print(json.dumps({k:evidence[k] for k in ('archive_members','optical_calibration_c3d_count','pilot_sensor_streams','pilot_streams_with_length_mismatch','admitted_evaluation_trials')}))


if __name__=='__main__':run()
