"""Verify the public SBA validation example against an unpacked trusted FinSeries-74K v1.0 build.

Usage: python scripts/public_example.py /path/to/dataset
Requires numpy, pandas and pyarrow. This is the only reader example; the
paper itself is reproducible without any record-level data.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import math
import pandas as pd
from evidence import one, data, rows, pub, FREQ

def check(folder, all_validation=False):
    folder=Path(folder).resolve()
    for name in ('manifest.json','benchmark.csv'):
        got=hashlib.sha256((folder/name).read_bytes()).hexdigest()
        if got!=data('summary.json')['reference'][name]:
            raise ValueError('The file does not match the frozen input: '+name)
    source=folder/'money_records.py'
    if hashlib.sha256(source.read_bytes()).hexdigest()!='0fdca69c763ffcc01bc5d1ed1bd67a067286e75ee5bdb1d79349b420384c95da':
        raise ValueError('Expected original loader for the frozen v1.0 build')
    spec=importlib.util.spec_from_file_location('money_records',source)
    mr=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mr)
    name='sba_7a_states_weekly'
    info=mr.panel_facts(folder,name)
    train=mr.read_panel(folder,name,split='train')
    cutoff=pd.Timestamp(info['strict_train_end_date'])
    train=train.loc[train['date']<=cutoff]
    assert len(train)>0 and set(train['split'])=={'train'}
    assert train.date.max()==pd.Timestamp('2023-12-27')
    task=mr.benchmark_task(folder,name,'val','loans')
    scores=mr.score(task,mr.seasonal_naive(task))
    ref=one('reference_public',panel=name,part='val',channel='loans')
    assert len(scores)==int(ref['windows_ref'])==42
    assert scores.owner.nunique()==int(ref['owners_ref'])==14
    for metric in ('mase','sql'):
        value=scores[metric].mean()
        assert math.isclose(value,float(ref[metric+'_ref']),abs_tol=1e-12,rel_tol=1e-12)
        print(f'{metric.upper()} {value:.6f}')
    print(f'{len(scores)} windows, {scores.owner.nunique()} owners, '
          f"pooled training through {train.date.max().date()}.")

    if all_validation:
        compare_validation(mr,folder)


def compare_validation(mr,folder):
    """Recheck all public validation channel averages and both aggregate metrics."""
    panels={r['panel_name']:r for r in rows('panel_inventory',role='train_eval')}
    sums={f:[] for f in FREQ}
    gaps=[]
    for r in rows('reference_public',part='val'):
        name=r['panel']
        spec=panels[name]
        task=mr.benchmark_task(folder,name,'val',r['channel'])
        scores=mr.score(task,mr.seasonal_naive(task))
        assert len(scores)==int(r['windows_ref'])
        assert scores.owner.nunique()==int(r['owners_ref'])
        for metric in ('mase','sql'):
            gap=abs(scores[metric].mean()-float(r[metric+'_ref']))
            assert gap<1e-10, (name,r['channel'],metric,gap)
            gaps.append(gap)
        sums[spec['freq']].append(scores.assign(family=spec['money_group']))
    assert len(gaps)==78
    print(f'All 39 public validation channels agree, largest difference {max(gaps):.3g}.')
    metrics=['mase','sql']
    for f in FREQ:
        baseline=pub('seasonal_naive',f,'val')
        tbl=pd.concat(sums[f],ignore_index=True)
        assert len(tbl)==int(baseline['n_expected'])
        owner=tbl.groupby(['family','panel','owner'],observed=True)[metrics].mean()
        panel=owner.groupby(level=['family','panel']).mean()
        result=panel.groupby(level='family').mean().mean()
        for k in metrics:
            assert abs(result[k]-float(baseline[k]))<1e-10,(f,k)
        print(f'{f}: {len(tbl)} pairs, MASE {result.mase:.6f}, SQL {result.sql:.6f}.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path,help='Unpacked frozen collection with the supplied Python loader')
    ap.add_argument('--all-validation',action='store_true',help='Also evaluate all public validation channels')
    args=ap.parse_args()
    check(args.folder,args.all_validation)
