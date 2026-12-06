"""Synthetic software demonstration; NEVER a real-data fusion accuracy result.

Run: python scripts/m9_fusion_demo.py
The known joint signal, bias/noise and occlusions are simulated with seed 42.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
import yaml
from gait.fusion.fusion import fuse_kinematics
from gait.validation.fusion import ablation_metrics

ROOT=Path(__file__).resolve().parents[1]


def main():
    rng=np.random.default_rng(42)
    t=np.arange(0,20,.01); ct=np.arange(0,20,1/30)
    truth=lambda x:25+18*np.sin(2*np.pi*x)
    camera=truth(ct)+rng.normal(0,5,len(ct))
    valid=~(((ct>=3)&(ct<3.35))|((ct>=8)&(ct<8.3))|((ct>=11)&(ct<13)))
    target=truth(t)
    rate=np.r_[0,np.diff(target)/np.diff(t)]+.8+rng.normal(0,.8,len(t))
    vision=pd.DataFrame({'t':ct,'angle_deg':camera,'valid':valid})
    inertial=pd.DataFrame({'t':t,'joint_rate_deg_s':rate})
    cfg=yaml.safe_load((ROOT/'configs/m9_fusion.yaml').read_text(encoding='utf-8'))['fusion']
    # Definitions and times are known by construction ONLY in this simulation.
    cfg.update(calibration_verified=True,synchronization_verified=True)
    result=fuse_kinematics(vision,inertial,cfg)
    imu_only=camera[0]+np.r_[0,np.cumsum(rate[1:]*np.diff(t))]
    summary=ablation_metrics(target,result.camera_angle_deg,imu_only,result.fused_angle_deg,reference_independent=True)
    summary.insert(0,'data_kind','synthetic_software_verification')
    result['synthetic_truth_deg']=target;result['imu_only_deg']=imu_only
    reports=ROOT/'reports';reports.mkdir(exist_ok=True)
    result.to_csv(reports/'m9_synthetic_signals.csv',index=False)
    summary.to_csv(reports/'m9_synthetic_ablation.csv',index=False)
    metadata={'data_kind':'synthetic_software_verification','real_data_accuracy_validated':False,
        'seed':42,'duration_s':20,'imu_hz':100,'camera_hz':30,'camera_noise_sd_deg':5,
        'joint_rate_bias_deg_s':.8,'joint_rate_noise_sd_deg_s':.8,
        'settings':cfg,'note':'No filter setting was fitted to a real reference. Synthetic gains do not establish clinical or public-data performance.'}
    metadata['source_sha256']={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest()
        for path in [ROOT/'configs/m9_fusion.yaml',Path(__file__).resolve(),
                     ROOT/'src/gait/fusion/fusion.py',ROOT/'src/gait/validation/fusion.py']}
    (reports/'m9_synthetic_run.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    print(summary.round(3).to_string(index=False))
    print('SYNTHETIC ONLY: no real-data accuracy claim.')


if __name__=='__main__':main()
