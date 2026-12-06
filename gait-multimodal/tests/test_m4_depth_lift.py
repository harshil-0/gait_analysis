"""Geometry and invalid-data cases that can silently corrupt metric depth."""
import numpy as np
import pytest
from types import SimpleNamespace
from gait.pose.depth_lift import backproject, project, transform_points, lift_points, lift_landmarks
from gait.validation.depth import summarize_points
import pandas as pd

K=dict(fx=2.,fy=4.,cx=1.,cy=1.)


def test_metric_projection_and_affine_inverse():
    # Non-rigid exporter calibration: a transpose is not the inverse.
    t=np.array([[1,.04,0,.2],[0,1,-.15,-.3],[.02,.1,.97,.1],[0,0,0,1.]])
    reference=np.array([[.2,.1,2.],[.7,-.1,3.]])
    camera=transform_points(reference,t)
    uv=project(camera,K)
    reconstructed=backproject(uv[:,0],uv[:,1],camera[:,2],K)
    np.testing.assert_allclose(transform_points(reconstructed,np.linalg.inv(t)),reference,atol=1e-12)


def test_depth_median_ignores_holes_and_rejects_outside_pixels():
    depth=np.array([[0,2,np.nan],[2,100,2],[0,-1,2.]])
    pixels=np.array([[1,1],[0,0],[-.01,1],[3,1],[np.nan,1]])
    result=lift_points(pixels,depth,K,3)
    np.testing.assert_allclose(result.depth_m[:2],[2,2])
    assert result.valid_samples[:2].tolist()==[5,3]
    assert result.reason.tolist()==['valid','valid','out_of_image','out_of_image','nonfinite_pixel']
    assert np.isnan(result.xyz[2:]).all()


def test_nearest_sample_and_empty_patch_are_separate():
    depth=np.array([[0.,0.,0.],[0.,0.,2.],[0.,0.,0.]])
    nearest=lift_points([[1,1]],depth,K,1)
    median=lift_points([[1,1]],depth,K,3)
    assert nearest.reason[0]=='invalid_depth'
    assert median.depth_m[0]==2
    assert median.valid_samples[0]==1


def test_mediapipe_adapter_uses_image_pixels_and_metric_depth():
    points=[SimpleNamespace(x=.5,y=.5),SimpleNamespace(x=1.,y=.5)]
    result=lift_landmarks(points,np.full((4,4),2.),K,patch=1)
    np.testing.assert_allclose(result[0],[1.,.5,2.])
    assert np.isnan(result[1]).all()  # 1.0 maps beyond final pixel, no clamp


@pytest.mark.parametrize('patch',[0,2,-1,1.5])
def test_bad_patch_rejected(patch):
    with pytest.raises(ValueError):lift_points([[1,1]],np.ones((3,3)),K,patch)


def test_invalid_focal_length_and_behind_camera():
    with pytest.raises(ValueError):backproject(1,1,2,dict(K,fx=0))
    assert np.isnan(backproject(1,1,-2,K)).all()
    assert np.isnan(project([[1,2,0]],K)).all()


def test_summary_retains_failed_groups_and_denominator():
    df=pd.DataFrame({'camera':['gait','gait','posture'],'valid':[True,False,False],
        'reason':['valid','out_of_image','invalid_depth'],'error_mm':[5.,np.nan,np.nan],
        'delta_x_mm':[3.,np.nan,np.nan],'delta_y_mm':[4.,np.nan,np.nan],'delta_z_mm':[0.,np.nan,np.nan]})
    summary=summarize_points(df,['camera']).set_index('camera')
    assert summary.loc['gait','coverage_pct']==50
    assert summary.loc['gait','rmse_mm']==5
    assert summary.loc['posture','valid']==0
    assert summary.loc['posture','attempted']==1
    assert np.isnan(summary.loc['posture','rmse_mm'])
