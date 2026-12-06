"""Input qualification and explicitly conditional Kuopio fusion preparation.

Neutral-standing calibration and contact-assisted synchronization are useful
exploratory procedures, not evidence of a verified acquisition/cropping map.
Strict evaluation requires an independently reviewed, hashed evidence record.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
from scipy.spatial.transform import Rotation


def clean_orientation_stream(clock, quaternion, matrices, *, counter_hz=100.):
    """Remove only proven all-zero export padding after the timestamp rows.

    All timestamp-associated rows must be valid unit quaternions and rotations.
    Internal missing rows, duplicate clocks and unexplained extra rows fail.
    Matrices are supplied as (n,3,3); quaternions use scalar-first wxyz.
    """
    original_clock=np.asarray(clock)
    clock=np.asarray(clock,float);q=np.asarray(quaternion,float);r=np.asarray(matrices,float)
    if clock.ndim!=1 or q.ndim!=2 or q.shape[1]!=4 or r.shape!=(len(q),3,3):
        raise ValueError('Invalid clock/quaternion/rotation dimensions')
    wraps=np.zeros(max(0,len(clock)-1),dtype=bool)
    # The stored uint16 packet counter has a directly observable modulus.
    # Only a large high-to-low transition is unwrapped; duplicates or smaller
    # reversals still fail. Do not infer a modulus for arbitrary float clocks.
    if original_clock.dtype==np.dtype('uint16'):
        wraps=np.diff(clock)<-32768
        clock=clock+np.r_[0,np.cumsum(wraps)]*65536
    if len(clock)<2 or not np.isfinite(clock).all() or np.any(np.diff(clock)<=0):
        raise ValueError('Clock must be finite and strictly increasing')
    if not np.isfinite(counter_hz) or counter_hz<=0:raise ValueError('Invalid counter rate')
    n=len(clock)
    if len(q)<n:raise ValueError('Fewer orientations than timestamps')
    extra=len(q)-n
    if extra and (not np.equal(q[n:],0).all() or not np.equal(r[n:],0).all()):
        raise ValueError('Unexplained orientation rows without timestamps')
    q=q[:n];r=r[:n]
    if not np.isfinite(q).all() or not np.allclose(np.linalg.norm(q,axis=1),1,atol=1e-4):
        raise ValueError('Invalid quaternion within timestamped rows')
    calculated=Rotation.from_quat(q[:,[1,2,3,0]]).as_matrix()
    if not np.isfinite(r).all() or not np.allclose(calculated,r,atol=1e-5):
        raise ValueError('Quaternion/rotation convention mismatch')
    return (clock-clock[0])/counter_hz,q,dict(removed_zero_padding_rows=extra,
        first_counter=float(clock[0]),last_counter=float(clock[-1]),counter_wraps=int(wraps.sum()),
        gap_count=int((np.diff(clock)>1).sum()),max_interval_s=float(np.diff(clock).max()/counter_hz))


def included_knee(hip,knee,ankle):
    """3D or 2D geometric flexion magnitude: 180-interior, in degrees."""
    h,k,a=[np.asarray(v,float) for v in (hip,knee,ankle)]
    if h.shape!=k.shape or h.shape!=a.shape or h.ndim!=2:raise ValueError('Mismatched point arrays')
    u=h-k;v=a-k;den=np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1)
    out=np.full(len(h),np.nan);ok=np.isfinite(np.c_[u,v]).all(axis=1)&(den>0)
    out[ok]=180-np.degrees(np.arccos(np.clip(np.sum(u[ok]*v[ok],axis=1)/den[ok],-1,1)))
    return out


def neutral_knee(t,thigh_q,shank_q,*,neutral_s=.5,max_neutral_excursion_deg=3.):
    """Conditional calibration: bones are assumed vertical in initial standing.

    No optical angles or camera observations are used. Low sensor motion checks
    stillness, not the anatomical straightness of the participant's knees.
    Returns flexion magnitude and right-endpoint backward rate; long gaps stay
    invalid. Quaternion rate is not raw gyroscope validation.
    """
    t=np.asarray(t,float)
    if len(t)<3 or not np.isfinite(t).all() or np.any(np.diff(t)<=0):raise ValueError('Invalid neutral timeline')
    neutral=t<=neutral_s
    if neutral.sum()<10:raise ValueError('Too few neutral samples')
    vectors=[];excursions=[]
    for q in (thigh_q,shank_q):
        q=np.asarray(q,float)
        if q.shape!=(len(t),4) or not np.isfinite(q).all() or not np.allclose(np.linalg.norm(q,axis=1),1,atol=1e-4):
            raise ValueError('Invalid calibrated orientation array')
        rotation=Rotation.from_quat(q[:,[1,2,3,0]])
        initial=rotation[neutral].mean()
        excursion=float(np.degrees((initial.inv()*rotation[neutral]).magnitude()).max())
        if excursion>max_neutral_excursion_deg:raise ValueError('Initial neutral interval is moving')
        axis=initial.inv().apply([0,0,-1])
        vectors.append(rotation.apply(axis));excursions.append(excursion)
    cosine=np.sum(vectors[0]*vectors[1],axis=1)
    angle=np.degrees(np.arccos(np.clip(cosine,-1,1)))
    rate=np.full(len(t),np.nan);dt=np.diff(t);ok=dt<=.1
    rate[1:]=np.where(ok,np.diff(angle)/dt,np.nan)
    return angle,rate,dict(neutral_samples=int(neutral.sum()),neutral_s=neutral_s,
        thigh_excursion_deg=excursions[0],shank_excursion_deg=excursions[1],
        calibration_kind='assumed_vertical_neutral_standing',anatomical_calibration_verified=False)


def validate_evidence_record(record,root):
    """Fail closed on unreviewed evidence, leakage or changed files.

    Evidence is an auditable declaration, not something a boolean establishes.
    Review/measure the cited acquisition and calibration documents beforehand.
    A JSON evidence file must identify both verified mappings and input hashes.
    """
    required=('trial_id','subject','role','angle_definition','units','reference_kind',
        'reference_independent','synchronization','calibration','input_sha256')
    if not isinstance(record,dict) or any(k not in record for k in required):raise ValueError('Incomplete evidence record')
    if record['role'] not in ('development','evaluation'):raise ValueError('Invalid evaluation role')
    if record['units']!='degrees' or record['reference_independent'] is not True:
        raise ValueError('Independent degree-valued reference required')
    if record['reference_kind']!='independent_optical':raise ValueError('Unsupported independent reference')
    if record['angle_definition']!='geometric_knee_flexion_magnitude':raise ValueError('Angle definition mismatch')
    root=Path(root).resolve()
    for key in ('synchronization','calibration'):
        ev=record[key]
        if not isinstance(ev,dict) or ev.get('verified') is not True or ev.get('used_evaluation_angles') is not False:
            raise ValueError(f'{key} evidence is unverified or leaks evaluation angles')
        if not ev.get('method') or not ev.get('evidence_path') or not ev.get('evidence_sha256'):
            raise ValueError(f'{key} supporting document missing')
        p=(root/ev['evidence_path']).resolve()
        if not p.is_relative_to(root) or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=ev['evidence_sha256']:
            raise ValueError(f'{key} evidence document missing/changed')
        if key=='synchronization' and (not np.isfinite(ev.get('offset_s',np.nan)) or not np.isfinite(ev.get('uncertainty_s',np.nan)) or ev['uncertainty_s']<0):
            raise ValueError('Synchronization offset and measured uncertainty required')
        if key=='calibration' and ev.get('trial_id')==record['trial_id']:
            raise ValueError('Evaluation trial cannot fit its own anatomical calibration')
    hashes=record['input_sha256']
    if not isinstance(hashes,dict) or set(hashes)!= {'camera','imu','reference'}:raise ValueError('Three input hashes required')
    for info in hashes.values():
        p=(root/info.get('path','')).resolve()
        if not p.is_relative_to(root) or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=info.get('sha256'):
            raise ValueError('Input missing or changed')
    return record
