import numpy as np
import pandas as pd
import pytest
from gait.fusion.fusion import complementary_filter,hold_camera_to_grid,fuse_kinematics
from gait.validation.fusion import ablation_metrics


def test_constant_joint_rate_and_camera_gaps_reconstruct_known_motion():
    t=np.arange(11)*.01;true=10+20*t;camera=true.copy();camera[2:8]=np.nan
    result=complementary_filter(t,camera,np.full(len(t),20.))
    np.testing.assert_allclose(result.angle_deg,true,atol=1e-12)
    assert (result.mode[2:8]=='imu_coast').all()


def test_camera_return_corrects_drift_and_filter_has_no_future_information():
    t=np.arange(401)*.01;camera=np.zeros(len(t));rate=np.full(len(t),4.)
    result=complementary_filter(t,camera,rate,tau_s=.5)
    assert 1.9<result.angle_deg[-1]<2.01  # bounded bias, versus 16 deg gyro integration
    altered=camera.copy();altered[200:]=100
    future=complementary_filter(t,altered,rate,tau_s=.5)
    np.testing.assert_array_equal(result.angle_deg[:200],future.angle_deg[:200])


def test_camera_timeout_invalidates_until_camera_returns():
    t=np.arange(11)*.1;camera=np.full(11,np.nan);camera[0]=10;camera[9]=40
    r=complementary_filter(t,camera,np.zeros(11),max_imu_gap_s=.11,max_coast_s=.3)
    assert r.valid[:4].all() and not r.valid[4:9].any()
    assert r.mode[4]=='camera_timeout' and r.mode[9]=='camera_reset'
    assert r.angle_deg[9]==40


def test_invalid_imu_and_long_intervals_cannot_be_integrated_across():
    r=complementary_filter([0,.01,.02,.5,.51],[10,np.nan,np.nan,np.nan,20],[0,np.nan,30,30,0])
    assert np.isnan(r.angle_deg[1:4]).all() and r.angle_deg[4]==20
    assert r.mode[3]=='imu_gap'


def test_no_absolute_angle_is_invented_from_rate_alone():
    t=np.arange(5)*.01
    r=complementary_filter(t,np.full(5,np.nan),np.ones(5))
    assert not r.valid.any()
    initialized=complementary_filter(t,np.full(5,np.nan),np.ones(5),initial_angle_deg=12)
    np.testing.assert_allclose(initialized.angle_deg,12+t)


def test_causal_hold_preserves_invalid_frames_and_rejects_stale_samples():
    held,age=hold_camera_to_grid([.1,.2,.3],[10,999,30],[0,.1,.15,.2,.25,.3,.5],valid=[True,False,True],max_age_s=.08)
    np.testing.assert_allclose(held,[np.nan,10,10,np.nan,np.nan,30,np.nan],equal_nan=True)
    assert np.isnan(age[0]) and age[-1]==pytest.approx(.2)


@pytest.mark.parametrize('time',[[0,0],[1,0],[0,np.nan]])
def test_malformed_timeline_rejected(time):
    with pytest.raises(ValueError):complementary_filter(time,[0,0],[0,0])


@pytest.mark.parametrize('kwargs',[{'tau_s':0},{'tau_s':np.nan},{'max_coast_s':-1},{'max_imu_gap_s':0},{'camera_valid':[1,0]}])
def test_invalid_filter_configuration_rejected(kwargs):
    with pytest.raises(ValueError):complementary_filter([0,.01],[0,0],[0,0],**kwargs)


def test_adapter_requires_calibration_and_sync_evidence():
    camera=pd.DataFrame({'t':[0,.1],'angle_deg':[10.,12.]})
    imu=pd.DataFrame({'t':[0,.01,.02],'joint_rate_deg_s':[0.,20.,20.]})
    with pytest.raises(ValueError):fuse_kinematics(camera,imu,{})
    with pytest.raises(ValueError):fuse_kinematics(camera,imu,{'calibration_verified':True})
    result=fuse_kinematics(camera,imu,{'calibration_verified':True,'synchronization_verified':True})
    assert result.t.tolist()==imu.t.tolist() and result.valid.all()


def test_ablation_uses_identical_samples_and_separate_coverage():
    ref=[0,10,20,30];camera=[0,np.nan,22,35];imu=[1,11,np.nan,33];fused=[.5,10.5,21,31]
    out=ablation_metrics(ref,camera,imu,fused,reference_independent=True).set_index('method')
    assert (out.common_samples==2).all()
    assert out.loc['camera','coverage_pct']==75 and out.loc['fused','coverage_pct']==100
    assert out.loc['camera','common_rmse_deg']==pytest.approx(np.sqrt(25/2))
    assert out.loc['fused','common_rmse_deg']==pytest.approx(np.sqrt(1.25/2))
    with pytest.raises(ValueError):ablation_metrics(ref,camera,imu,fused)


def test_ablation_empty_common_set_keeps_coverage_and_nan_errors():
    out=ablation_metrics([0,1],[np.nan,np.nan],[0,1],[0,1],reference_independent=True)
    assert (out.common_samples==0).all() and out.common_rmse_deg.isna().all()
    assert out.loc[out.method=='imu','coverage_pct'].iloc[0]==100


def test_nominal_interval_at_configured_limit_tolerates_float_roundoff():
    t=np.arange(10)*.1
    r=complementary_filter(t,np.r_[10,np.full(9,np.nan)],np.ones(10),max_imu_gap_s=.1,max_coast_s=2)
    np.testing.assert_allclose(r.angle_deg,10+t)


def test_misspelled_configuration_does_not_silently_select_a_default():
    camera=pd.DataFrame({'t':[0,.1],'angle_deg':[10.,12.]})
    imu=pd.DataFrame({'t':[0,.01],'joint_rate_deg_s':[0.,20.]})
    with pytest.raises(ValueError):
        fuse_kinematics(camera,imu,dict(calibration_verified=True,synchronization_verified=True,tau_ms=500))
