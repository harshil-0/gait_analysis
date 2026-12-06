"""Publication figures and pilot depth overlays for Milestone 4 saved results."""
from __future__ import annotations
import argparse
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
import numpy as np
import pandas as pd

from gait.io.multi_gait_posture import RawParticipant, aligned_trial_arrays, JOINTS
from gait.pose.depth_lift import lift_points


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reports',default='reports')
    parser.add_argument('--dataset',default='data/external/multi-gait-posture')
    args=parser.parse_args(argv)
    reports=Path(args.reports);figdir=reports/'figures';figdir.mkdir(exist_ok=True,parents=True)
    joint_path=reports/'m4_depth_joint_summary.csv'
    if joint_path.exists():
        df=pd.read_csv(joint_path);df=df[df.primary]
        fig,axes=plt.subplots(1,4,figsize=(17,8),sharey=True,layout='constrained')
        for camera,cols,color in [('posture',(0,1),'#356b9b'),('gait',(2,3),'#ae582b')]:
            s=df[df.camera==camera].set_index('joint').reindex(JOINTS)
            y=np.arange(len(JOINTS))
            axes[cols[0]].barh(y,s.mean_error_mm,color=color,label='Mean distance')
            axes[cols[0]].scatter(s.p95_error_mm,y,c='black',s=12,label='95th percentile')
            axes[cols[0]].set_xlabel('Euclidean error (mm)')
            axes[cols[0]].set_title(f'{camera.title()} camera error')
            axes[cols[0]].legend(loc='lower right',fontsize=8)
            axes[cols[1]].barh(y,s.coverage_pct,color=color)
            axes[cols[1]].set_xlim(0,100);axes[cols[1]].set_xlabel('Valid / attempted (%)')
            axes[cols[1]].set_title(f'{camera.title()} camera coverage')
        axes[0].set_yticks(np.arange(len(JOINTS)),JOINTS);axes[0].invert_yaxis()
        fig.suptitle('Measured depth versus Xsens joint centres — primary 3×3 sampling\nOut-of-image and missing-depth points remain in coverage denominators')
        fig.savefig(figdir/'m4_joint_error_coverage.png',dpi=160);plt.close(fig)

    # Same pilot frames and same sampling settings for reproducible visual QA.
    trial=Path(args.dataset)/'processed_data/participant00/participant00_straight_0.3/participant00_straight_0.3_corridor1'
    reference,pixels,sync=aligned_trial_arrays(trial)
    chosen=[0,len(sync)//2,len(sync)-1]
    with RawParticipant('participant00',args.dataset) as raw:
        for camera in ['posture','gait']:
            fig,axes=plt.subplots(1,3,figsize=(15,5),layout='constrained')
            for ax,row in zip(axes,chosen):
                frame_id=int(sync.iloc[row][f'depth_{camera}_idx'])
                depth=raw.read_depth(raw.frames(trial,camera)[frame_id])
                result=lift_points(pixels[camera][row],depth,raw.intrinsics(camera),3)
                from gait.pose.depth_lift import transform_points
                estimate=transform_points(result.xyz,np.linalg.inv(raw.reference_to_camera(camera)))
                error=np.linalg.norm(estimate-reference[row],axis=-1)*1000
                ax.imshow(np.ma.masked_where(depth<=0,depth),cmap='gray',vmin=.3,vmax=3)
                visible=(pixels[camera][row,:,0]>=0)&(pixels[camera][row,:,0]<640)&(pixels[camera][row,:,1]>=0)&(pixels[camera][row,:,1]<480)
                valid=result.valid&visible
                ax.scatter(*pixels[camera][row,valid].T,c=error[valid],cmap='magma',norm=Normalize(0,500),s=45,edgecolors='white',linewidths=.4)
                invalid=visible&~result.valid
                ax.scatter(*pixels[camera][row,invalid].T,marker='x',c='cyan',s=40)
                for j in np.flatnonzero(visible):
                    u,v=pixels[camera][row,j];ax.text(u+4,v,str(j),color='#49ff7a',fontsize=7,clip_on=True)
                ax.set_title(f'Row {row}, depth frame {frame_id}\n{int(result.valid.sum())}/23 valid joint samples')
                ax.set_xlim(0,639);ax.set_ylim(479,0);ax.set_xlabel('u (pixels)');ax.set_ylabel('v (pixels)')
            sm=plt.cm.ScalarMappable(norm=Normalize(0,500),cmap='magma')
            fig.colorbar(sm,ax=axes,label='Measured point error vs joint centre (mm; color capped at 500) ',shrink=.7)
            fig.suptitle(f'Pilot {camera} depth overlays — supplied projections, 3×3 sampling\nGreen numbers: joint indices; cyan crosses: visible pixels with invalid depth')
            fig.savefig(figdir/f'm4_pilot_{camera}_overlay.png',dpi=150);plt.close(fig)
    # Inspect a large residual from each camera without removing it from metrics.
    import pyarrow.parquet as pq
    worst={}
    columns=['camera','primary','valid','error_mm','participant','trial','processed_row','depth_frame_id','joint','pixel_u','pixel_v','depth_m','reference_z_m']
    for batch in pq.ParquetFile(reports/'m4_depth_points.parquet').iter_batches(columns=columns):
        records=batch.to_pandas();records=records[records.primary & records.valid]
        for camera,group in records.groupby('camera',observed=True):
            item=group.loc[group.error_mm.idxmax()]
            if camera not in worst or item.error_mm>worst[camera].error_mm:worst[camera]=item
    fig,axes=plt.subplots(1,2,figsize=(12,6),layout='constrained')
    for ax,camera in zip(axes,['posture','gait']):
        item=worst[camera]
        condition=item.trial.rsplit('_',1)[0]
        trial=Path(args.dataset)/'processed_data'/item.participant/condition/item.trial
        with RawParticipant(item.participant,args.dataset) as raw:
            depth=raw.read_depth(raw.frames(trial,camera)[int(item.depth_frame_id)])
        ax.imshow(np.ma.masked_where(depth<=0,depth),cmap='gray',vmin=.3,vmax=5)
        ax.scatter(item.pixel_u,item.pixel_v,facecolors='none',edgecolors='red',s=150,linewidths=2)
        ax.set_title(f'{camera.title()}: {item.participant}, {item.joint}\nRow {int(item.processed_row)}, error {item.error_mm:.1f} mm\nSampled camera depth {item.depth_m:.3f} m')
        ax.set_xlabel('u (pixels)');ax.set_ylabel('v (pixels)')
    fig.suptitle('Largest retained residual per camera — no reference-based outlier rejection')
    fig.savefig(figdir/'m4_largest_residual_overlay.png',dpi=160);plt.close(fig)
    print('Wrote Milestone 4 figures to',figdir)


if __name__=='__main__':main()
