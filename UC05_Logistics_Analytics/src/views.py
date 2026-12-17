"""Business view helpers, independent of Streamlit for easy testing."""
import numpy as np
import pandas as pd
LIMITATION = 'Reference JSON unavailable; inferred UTC cutoff and empirical INR benchmark; differences are not verified savings.'
AGING = ['Not overdue', '0–24h', '24–72h', '3–7d', '>7d']
DASHBOARD_COLUMNS = ['source_row','record_id','shipment_id','carrier_group','service_code_clean','zone_clean','route','contract_id_clean','currency_clean','status_clean','dispatch_dt','promised_dt','delivered_dt','bucket','weight_clean','charge_clean','delay_hours','overdue_hours','aging_bucket','billing_bucket','expected_inr','charge_diff_inr','outlier_threshold_inr','has_conflicting_version','note_guardrail_flag']

def filter_rows(data, selections):
    """Empty selection means all values. Different dimensions are ANDed."""
    for column, values in selections.items():
        if values:
            data = data[data[column].fillna('MISSING').isin(values)]
    return data

def percent(n, total):
    return 100*n/total if total else None

def delivered_stats(data):
    rows = data[data['bucket'].eq('delivered')]
    late = rows[rows['delay_hours'].gt(0)]
    on = int(rows['delay_hours'].le(0).sum())
    assert on + len(late) == len(rows)
    return dict(n=len(rows),on_time=on,late=len(late),on_time_pct=percent(on,len(rows)),median_late_hours=float(late['delay_hours'].median()) if len(late) else None)

def delivery_groups(data, column):
    rows = data[data['bucket'].eq('delivered')].copy()
    rows[column] = rows[column].fillna('MISSING')
    rows['on_time'] = rows['delay_hours'].le(0)
    table = rows.groupby(column).agg(n=('shipment_id','size'),on_time=('on_time','sum'))
    table['late'] = table['n'] - table['on_time']
    table['on_time_pct'] = table['on_time']/table['n']*100
    return table.sort_values('n',ascending=False)

def open_stats(data):
    rows = data[data['bucket'].eq('open')]
    overdue = int(rows['overdue_hours'].gt(0).sum())
    aging = rows['aging_bucket'].value_counts().reindex(AGING,fill_value=0)
    assert aging.sum() == len(rows)
    return dict(n=len(rows),overdue=overdue,overdue_pct=percent(overdue,len(rows)),over_7d=int(aging.loc['>7d']),aging=aging)

def billing_stats(data, bucket='comparable'):
    assert bucket in ['comparable','outlier']
    rows = data[data['billing_bucket'].eq(bucket)]
    assert rows['currency_clean'].eq('INR').all()
    diff = rows['charge_diff_inr']
    return dict(n=len(rows),actual=float(rows['charge_clean'].sum()),expected=float(rows['expected_inr'].sum()),net=float(diff.sum()),positive=float(diff[diff.gt(0)].sum()),negative=float(diff[diff.lt(0)].sum()))

def search_queue(queue, query):
    query = query.strip()
    if not query: return queue
    mask = queue['record_id'].str.contains(query,case=False,regex=False,na=False)
    mask |= queue['shipment_id'].str.contains(query,case=False,regex=False,na=False)
    return queue[mask]

def check_snapshot(data, queue, metrics):
    """Reject inconsistent analytical snapshots."""
    assert 'delivery_note' not in data and 'delivery_note' not in queue
    assert len(data)==metrics['retained'] and data['shipment_id'].is_unique
    assert data['record_id'].is_unique and data['source_row'].is_unique
    assert sum(metrics['waterfall'].values())==metrics['received']
    for bucket,count in data['bucket'].value_counts().items():
        assert count==metrics['waterfall'][bucket]
    assert data['billing_bucket'].value_counts().to_dict()==metrics['billing_buckets']
    d,o,b=delivered_stats(data),open_stats(data),billing_stats(data)
    for key,val in [('delivered',d['n']),('on_time',d['on_time']),('late',d['late']),('open',o['n']),('overdue',o['overdue']),('comparable',b['n']),('outliers',billing_stats(data,'outlier')['n'])]:
        assert val==metrics[key],key
    assert o['aging'].to_dict()==metrics['aging']
    for key,val in [('actual_inr',b['actual']),('expected_inr',b['expected']),('net_diff_inr',b['net']),('positive_diff_inr',b['positive']),('negative_diff_inr',b['negative']),('outlier_net_diff_inr',billing_stats(data,'outlier')['net'])]:
        assert np.isclose(val,metrics[key],atol=.005,rtol=0),key
    assert len(queue)==metrics['investigation_items']
    assert queue['shipment_id'].nunique()==metrics['investigation_unique_shipments']
    assert queue['rank'].is_unique
    assert queue['record_id'].isin(data['record_id']).all()
    assert queue['shipment_id'].isin(data['shipment_id']).all()
