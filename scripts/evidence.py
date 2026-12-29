"""Read the aggregate snapshot, check the selection protocol and report paired results."""
from pathlib import Path
from hashlib import sha256
import csv
import json
import math
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
FREQ = ('MS','W-WED')
CH = ('payments','turnover')
PT = {
    'pt_public_only':'Public only',
    'pt_bank_only_clients':'Clients only',
    'pt_bank_clients_plus_agg':'Clients + aggregates',
    'pt_joint_uniform_series':'Uniform by channel',
    'pt_joint_domain_balanced':'Equal domains',
}
PUBLIC = {
    'seasonal_naive':'Seasonal repeat', 'last_value':'Last value',
    'rw_median_drift':'Median drift', 'auto_ets':'AutoETS',
    'auto_theta':'AutoTheta', 'auto_arima':'AutoARIMA',
    'chronos_bolt_small':'Chronos-Bolt Small',
    'lgbm_no_exog':'GBM, history', 'lgbm_with_exog':'GBM, extra fields',
    **PT}
BANK = {
    'bank_naive':'Full history', 'recent_13w':'Recent 13 weeks',
    'blend_32_13':'Equal blend', 'croston_tsb':'TSB adaptation',
    'chronos_bolt_small':'Chronos-Bolt Small',
    'lgbm_bank_pay_only':'GBM, history', 'lgbm_bank_cal':'GBM, calendar',
    'lgbm_bank_cal_breakdowns':'GBM, breakdowns', **PT}
LABEL = {'goes_quiet_13w':'No payments','drops_by_half_13w':'Below half',
         'bcard_next':'Card','cred_next':'Loan','zp_next':'Payroll','acquiring_next':'Acquiring'}
FS = ('pay_history','pay_breakdowns_cal','pay_mm_counts_post_cov','pay_topics_pca_caution')
SPECS = {'audit_no_season_raw':'No dummies, target','audit_no_season_diff_cal':'No dummies, change',
         'season_raw':'Month, target','season_diff_cal':'Month, change','season_paired_cal':'Month, four dates'}
INDEX = json.loads((DATA/'index.json').read_text())


@lru_cache(None)
def data(name):
    """Read a named CSV or JSON after verifying its recorded SHA-256 digest."""
    file = name if name.endswith('.json') else name+'.csv'
    b = (DATA/file).read_bytes()
    if sha256(b).hexdigest()!=INDEX[file]['sha256']:
        raise ValueError('Unexpected file contents: '+file)
    return json.loads(b) if file.endswith('.json') else list(csv.DictReader(b.decode().splitlines()))


def rows(name, **keys):
    """Return every row of a table matching the requested string-valued fields."""
    return [r for r in data(name) if all(r[k]==str(v) for k,v in keys.items())]


def one(name, **keys):
    """Require one exact match so an accidental change of cohort fails loudly."""
    found = rows(name,**keys)
    if len(found)!=1:
        raise ValueError((name,keys,len(found)))
    return found[0]


def pub(model, freq, part='test', subset='all'):
    """Get a public model result for a given frequency, part and group selection."""
    name = 'public_val_summary' if part=='val' else 'public_final_summary'
    return one(name,model=model,freq=freq,part=part,subset=subset)


def bank(model, ch, part='final', h='h05_32', win='other_weeks', subset='all'):
    """Get a bank summary, defaulting to the primary weeks and all clients."""
    return one('bank_'+part+'_summary',model=model,channel=ch,horizon=h,window=win,subset=subset)


def label(lbl, fs, part='final', model='lightgbm'):
    """Read one label experiment with its original sample size and prevalence."""
    table = 'mbd_labels_final' if part=='final' else 'mbd_labels_check'
    return one(table,eval_split=part,label=lbl,feature_set=fs,model=model)


def locked(ch):
    """Map a channel to the check-selected bank model."""
    return data('selection_log.json')['bank_check_other_weeks_best_'+ch]


def audit():
    """Check counts, ratios, consistency and selection order using saved summaries."""
    for k in INDEX:
        data(k.removesuffix('.csv'))
    b = data('build.json')
    env,sel = data('environment.json'), data('selection_log.json')
    assert b['manifest_sha256']==env['manifest_sha256']==data('summary.json')['reference']['manifest.json']
    assert sel['locked_before_final_eval'] and not sel['fast_smoke'] and env['enforce_strict_cutoff']
    assert env['run_final_eval'] and all(v=='complete' for k,v in env['chronos_status'].items() if k!='load')
    assert not any(data('fallback_counts.json')['fallbacks'].values())
    main = [r for r in data('panel_inventory') if not r['role'].startswith('optional')]
    assert len(main)==29 and len(data('panel_inventory'))==31
    for col,goal in [('series_total',74210),('series_train',53563),('rows',8184166),('later_rows',214133)]:
        assert sum(int(r[col]) for r in main)==goal
    assert sum(int(r['windows']) for r in data('calendar_summary'))==5147
    assert sum(int(r['windows']) for r in rows('context_lengths',multiple_of_32='False'))==459
    assert len(data('field_tests'))==794 and len(data('paired_field_tests'))==31
    print('Inputs verified:',len(INDEX),'files. Main totals, calendar and model status agree.')
    for f,fl in zip(FREQ,('monthly','weekly')):
        choice = min(PUBLIC,key=lambda m:float(pub(m,f,'val')['sql']))
        assert choice==sel['public_val_best_'+fl+'_sql']=='lgbm_with_exog'
        for part in ('test','val','later'):
            for model in PUBLIC:
                r = pub(model,f,part)
                assert (r['n_windows']!=r['n_expected'])==(part=='later' and model=='auto_arima')
            t=one('public_horizon_summary',freq=f,part=part,first=1,last=32)
            assert abs(float(t['sql'])-float(pub('seasonal_naive',f,part)['sql']))<1e-11
        full = pub(choice,f)
        print(f,choice,'SQL',full['sql'],'reduction %',100*(1-float(full['rel_sql_geo'])))
        for base in ('seasonal_naive','lgbm_no_exog'):
            comparisons = []
            for r in rows('public_final_by_channel',freq=f,part='test',model=choice):
                ref=one('public_final_by_channel',freq=f,part='test',model=base,panel=r['panel'],channel=r['channel'])
                comparisons.append(float(r['sql'])<float(ref['sql']))
            print('  lower window-mean SQL than',base, sum(comparisons),'of',len(comparisons))
    # Check that the two extreme but finite AutoETS losses are retained.
    warned = {r["channel"] for r in rows("public_final_by_channel",part="later",model="auto_ets")
              if float(r["sql"])>100}
    assert warned=={"deposits_usd","balance_usd"}
    assert 1e32<float(pub("auto_ets","W-WED","later")["sql"])<2e32
    print("Two extreme AutoETS later-period results retained and flagged.")
    for ch in CH:
        c = locked(ch)
        assert min(BANK,key=lambda m:float(bank(m,ch,'check')['bank_score']))==c
        for part,n in [('check',7049),('final',7042)]:
            for m in BANK:
                for win in ('other_weeks','same_weeks_short','same_weeks_long'):
                    r=bank(m,ch,part,win=win)
                    bands=rows('bank_'+part+'_bands',model=m,window=win,channel=ch)
                    assert sum(int(z['n']) for z in bands)==int(r['n'])==n
                    pooled=sum(int(z['n'])*float(z['weeks_5_on']) for z in bands)/n
                    by_h=sum(w*float(bank(m,ch,part,h,win)['bank_score'])
                             for w,h in [(15,'h05_19'),(7,'h20_26'),(6,'h27_32')])/28
                    assert max(abs(float(r['bank_score'])-v) for v in (pooled,by_h))<1e-11
        print(ch,c,'final reduction %',100*(1-float(bank(c,ch)['bank_score'])/float(bank('bank_naive',ch)['bank_score'])))
    for part in ('check','check_forward_time','final'):
        for lbl in LABEL:
            if part=='check_forward_time' and not lbl.endswith('_next'):
                continue
            for pair in (FS[:2],FS[2:]):
                records = [label(lbl,fs,part,mod) for fs in pair for mod in ('lightgbm','logistic_balanced')]
                assert len({(r['n_train'],r['n_eval'],r['n_eval_pos'],r['n_train_pos']) for r in records})==1
                for r in records:
                    assert abs(float(r['pos_rate_eval'])-int(r['n_eval_pos'])/int(r['n_eval']))<1e-12
                    assert all(0<=float(r[m])<=1 for m in ('roc_auc','pr_auc','brier'))
    for spec in SPECS:
        fields=rows('monthly_field_stability_specs',spec=spec)
        assert len(fields)==19
        for th in ('0.0','0.005'):
            r=one('monthly_direction_changes_specs',spec=spec,lead='both',min_abs_gain=th)
            keep=[(float(t['initial_gain']),float(t['subsequent_gain'])) for t in fields]
            keep=[pair for pair in keep if min(map(abs,pair))>=float(th)]
            assert (len(keep),sum(a*b<0 for a,b in keep))==(int(r['assessed']),int(r['reversed']))
    print('All check and final bank losses reconcile by band and lead. Label and field checks passed.')


if __name__=='__main__':
    audit()
