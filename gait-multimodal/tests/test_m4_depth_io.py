"""A tiny ZIP fixture verifies units, filename IDs and calibration direction."""
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import pandas as pd
import pytest
from PIL import Image
from gait.io.multi_gait_posture import RawParticipant, REFERENCE_TO_OPTICAL, aligned_trial_arrays, JOINTS


@pytest.fixture
def archive(tmp_path):
    raw=tmp_path/'raw_data';raw.mkdir()
    t=np.array([[1,0,0,.2],[0,1,-.1,-.3],[0,.1,1,.1],[0,0,0,1.]])
    k=[[500,0,320,0],[0,500,240,0],[0,0,1,0],[0,0,0,1]]
    image=BytesIO();Image.fromarray(np.array([[0,2000],[1500,65535]],dtype=np.uint16)).save(image,format='PNG')
    prefix='participant00/participant00_straight_0.3/participant00_straight_0.3_corridor1/'
    with ZipFile(raw/'participant00.zip','w') as z:
        z.writestr('participant00/participant00_intrinsic_calibration.json',json.dumps({'gait_camera':k,'posture_camera':k}))
        z.writestr('participant00/participant00_extrinsic_calibration.json',json.dumps({'CamGaitToPostureTransform':t.tolist()}))
        for frame in [0,9]:
            z.writestr(prefix+f'gait_depth_registered/gait_depth_registered_{frame:05d}_100_123456789.png',image.getvalue())
        z.writestr(prefix+'sync_99_123456789.stamp','')
    return tmp_path,t


def test_units_frame_id_and_transform_direction(archive):
    base,t=archive
    trial=Path('participant00_straight_0.3/participant00_straight_0.3_corridor1')
    with RawParticipant('participant00',base) as raw:
        frames=raw.frames(trial,'gait')
        assert set(frames)=={0,9}  # no positional or one-based correction
        np.testing.assert_allclose(raw.read_depth(frames[9]),[[0,2],[1.5,65.535]])
        assert frames[9].timestamp_s==pytest.approx(100.123456789)
        assert raw.sync_start(trial)==pytest.approx(99.123456789)
        np.testing.assert_allclose(raw.reference_to_camera('gait'),t@REFERENCE_TO_OPTICAL)
        np.testing.assert_allclose(raw.reference_to_camera('posture'),REFERENCE_TO_OPTICAL)
        with pytest.raises(ValueError):raw.intrinsics('colour')


def test_duplicate_depth_ids_fail_explicitly(archive):
    base,_=archive
    prefix='participant00/participant00_straight_0.3/participant00_straight_0.3_corridor1/gait_depth_registered/'
    with ZipFile(base/'raw_data/participant00.zip','a') as z:
        z.writestr(prefix+'gait_depth_registered_00009_101_000000001.png',b'not read')
    with RawParticipant('participant00',base) as raw:
        with pytest.raises(ValueError,match='Duplicate depth frame'):
            raw.frames(Path('participant00_straight_0.3/participant00_straight_0.3_corridor1'),'gait')


def test_csv_rows_must_match_before_sampling(tmp_path):
    xyz=pd.DataFrame(np.ones((2,69)),columns=[f'{j}_{a}' for j in JOINTS for a in 'xyz'])
    xyz.to_csv(tmp_path/'aligned_skeleton_3d.csv')
    pd.DataFrame({'depth_posture_idx':[0,1],'depth_gait_idx':[0,1],'xsense_idx':[0,2]},index=[1,2]).to_csv(tmp_path/'synchronized_data_idx.csv')
    with pytest.raises(ValueError,match='row identifiers'):
        aligned_trial_arrays(tmp_path)
