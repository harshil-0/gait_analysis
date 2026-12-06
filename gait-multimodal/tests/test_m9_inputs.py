import hashlib
import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from gait.fusion.inputs import clean_orientation_stream,included_knee,neutral_knee,validate_evidence_record


def test_only_all_zero_trailing_export_padding_is_removed():
    q=np.tile([1.,0,0,0],(21,1));q[-1]=0
    r=np.tile(np.eye(3),(21,1,1));r[-1]=0
    t,clean,info=clean_orientation_stream(np.arange(100,120),q,r)
    np.testing.assert_allclose(t,np.arange(20)/100)
    assert len(clean)==20 and info['removed_zero_padding_rows']==1
    q[-1]=[1,0,0,0]
    with pytest.raises(ValueError,match='Unexplained'):clean_orientation_stream(np.arange(20),q,r)


def test_internal_zero_or_rotation_disagreement_is_rejected():
    q=np.tile([1.,0,0,0],(20,1));r=np.tile(np.eye(3),(20,1,1))
    q[4]=0
    with pytest.raises(ValueError,match='Invalid quaternion'):clean_orientation_stream(np.arange(20),q,r)
    q[4]=[1,0,0,0];r[4]=0
    with pytest.raises(ValueError,match='convention'):clean_orientation_stream(np.arange(20),q,r)


def test_uint16_rollover_uses_stored_counter_modulus_and_preserves_real_time():
    q=np.tile([1.,0,0,0],(4,1));r=np.tile(np.eye(3),(4,1,1))
    t,_,info=clean_orientation_stream(np.array([65534,65535,0,1],dtype=np.uint16),q,r)
    np.testing.assert_allclose(t,[0,.01,.02,.03]);assert info['counter_wraps']==1
    with pytest.raises(ValueError):clean_orientation_stream(np.array([65534.,65535.,0.,1.]),q,r)
    with pytest.raises(ValueError):clean_orientation_stream(np.array([100,101,99,100],dtype=np.uint16),q,r)


@pytest.mark.parametrize('clock',[[0,0,1],[0,2,1],[0,np.nan,2]])
def test_bad_clock_is_rejected(clock):
    with pytest.raises(ValueError):clean_orientation_stream(clock,np.tile([1,0,0,0],(3,1)),np.tile(np.eye(3),(3,1,1)))


def test_known_knee_geometry_and_missing_joint():
    x=included_knee([[0,1,0],[0,1,0],[0,1,0]],[[0,0,0]]*3,[[0,-1,0],[1,0,0],[0,0,0]])
    np.testing.assert_allclose(x,[0,90,np.nan],equal_nan=True)


def test_neutral_calibration_recovers_known_relative_motion_on_irregular_grid():
    t=np.arange(201)*.01;theta=np.maximum(0,t-.5)*20
    fixed=Rotation.from_euler('xyz',[.3,.2,.4])
    thigh=Rotation.from_euler('y',np.zeros(len(t)))*fixed
    shank=Rotation.from_euler('y',theta,degrees=True)*fixed
    q1=thigh.as_quat()[:,[3,0,1,2]];q2=shank.as_quat()[:,[3,0,1,2]]
    angle,rate,meta=neutral_knee(t,q1,q2)
    np.testing.assert_allclose(angle,theta,atol=2e-6)
    np.testing.assert_allclose(rate[60:],20,atol=2e-4)
    assert meta['anatomical_calibration_verified'] is False


def test_moving_neutral_window_is_rejected():
    t=np.arange(101)*.01;q=Rotation.from_euler('y',100*t,degrees=True).as_quat()[:,[3,0,1,2]]
    with pytest.raises(ValueError,match='moving'):neutral_knee(t,q,q)


def test_strict_evidence_rejects_missing_uncertified_or_changed_data(tmp_path):
    with pytest.raises(ValueError,match='Incomplete'):validate_evidence_record({},tmp_path)
    p=tmp_path/'record.json';p.write_text('independently reviewed measurement')
    h=hashlib.sha256(p.read_bytes()).hexdigest()
    supporting=dict(verified=True,used_evaluation_angles=False,method='measured',evidence_path=p.name,evidence_sha256=h,trial_id='calib',offset_s=1.,uncertainty_s=.01)
    record=dict(trial_id='eval',subject=6,role='evaluation',angle_definition='geometric_knee_flexion_magnitude',units='degrees',reference_kind='independent_optical',reference_independent=True,
        synchronization=dict(supporting),calibration=dict(supporting),input_sha256={k:dict(path=p.name,sha256=h) for k in ('camera','imu','reference')})
    assert validate_evidence_record(record,tmp_path) is record
    record['calibration']['verified']=False
    with pytest.raises(ValueError,match='unverified'):validate_evidence_record(record,tmp_path)
    record['calibration']['verified']=True;record['calibration']['trial_id']='eval'
    with pytest.raises(ValueError,match='own'):validate_evidence_record(record,tmp_path)
    record['calibration']['trial_id']='calib';p.write_text('changed')
    with pytest.raises(ValueError,match='changed'):validate_evidence_record(record,tmp_path)
