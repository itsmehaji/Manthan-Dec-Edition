"""Run: python -m unittest discover -s tests -v"""
import json
from pathlib import Path
import unittest
import math
import pandas as pd
from src.views import (check_snapshot, delivered_stats, delivery_groups, open_stats,
                       billing_stats, filter_rows, search_queue)
ROOT=Path(__file__).resolve().parents[1]

class TestReconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=ROOT/'data/processed'
        cls.data=pd.read_csv(p/'reconciled_shipments.csv.gz')
        cls.queue=pd.read_csv(p/'investigation_list.csv.gz')
        cls.metrics=json.loads((p/'summary_metrics.json').read_text())
        cls.quarantine=pd.read_csv(p/'quarantine_exceptions.csv.gz')

    def test_snapshot(self):
        check_snapshot(self.data,self.queue,self.metrics)

    def test_notebook_baseline(self):
        baseline=json.loads((ROOT/'tests/notebook_baseline.json').read_text())
        for key,value in baseline.items():
            if isinstance(value,float):
                self.assertTrue(math.isclose(value,self.metrics[key],abs_tol=.005,rel_tol=0),key)
            else:
                self.assertEqual(value,self.metrics[key],key)

    def test_carrier_service_route_filters(self):
        selected=filter_rows(self.data,{'carrier_group':['CR01'],'service_code_clean':['EXP'],'route':['H02 → H08']})
        expected=self.data[(self.data.carrier_group=='CR01')&(self.data.service_code_clean=='EXP')&(self.data.route=='H02 → H08')]
        self.assertGreater(len(expected),0)
        pd.testing.assert_frame_equal(selected,expected)
        d=delivered_stats(selected)
        self.assertEqual(d['on_time']+d['late'],d['n'])
        self.assertEqual(delivery_groups(selected,'carrier_group')['n'].sum(),d['n'])
        o=open_stats(selected)
        self.assertEqual(o['aging'].sum(),o['n'])
        b=billing_stats(selected)
        self.assertAlmostEqual(b['actual']-b['expected'],b['net'],places=6)

    def test_empty_filters(self):
        empty=filter_rows(self.data,{'carrier_group':['DOES_NOT_EXIST']})
        self.assertEqual(delivered_stats(empty)['n'],0)
        self.assertIsNone(delivered_stats(empty)['on_time_pct'])
        self.assertIsNone(open_stats(empty)['overdue_pct'])
        self.assertEqual(billing_stats(empty)['n'],0)
        self.assertEqual(len(filter_rows(self.data,{'carrier_group':[]})),len(self.data))

    def test_queue_lookup(self):
        row=self.queue.iloc[0]
        self.assertTrue(search_queue(self.queue,row.shipment_id.lower()).shipment_id.eq(row.shipment_id).all())
        self.assertTrue(search_queue(self.queue,row.record_id).record_id.eq(row.record_id).all())
        self.assertTrue(search_queue(self.queue,'[').empty) # literal, not regex
        self.assertEqual(len(search_queue(self.queue,'')),len(self.queue))

    def test_quarantine_lineage(self):
        eligible=self.data[self.data.bucket.isin(['open','delivered'])]
        self.assertTrue(self.quarantine.source_row.is_unique)
        self.assertEqual(len(self.quarantine),self.metrics['quarantine_rows'])
        self.assertTrue(set(eligible.source_row).isdisjoint(self.quarantine.source_row))
        self.assertEqual(set(eligible.source_row)|set(self.quarantine.source_row),set(range(2,self.metrics['received']+2)))
        self.assertNotIn('delivery_note',self.quarantine.columns)

    def test_billing_separation(self):
        b=self.data[self.data.billing_bucket.isin(['comparable','outlier'])]
        self.assertTrue(b.currency_clean.eq('INR').all())
        self.assertTrue(b.weight_clean.between(0,100,inclusive='right').all())
        self.assertTrue(b.expected_inr.gt(0).all())
        self.assertFalse(b.has_conflicting_version.any())
        self.assertEqual(len(b),self.metrics['comparable']+self.metrics['outliers'])
        self.assertTrue(b.loc[b.billing_bucket.eq('outlier'),'charge_diff_inr'].abs().gt(b.loc[b.billing_bucket.eq('outlier'),'outlier_threshold_inr']).all())

if __name__=='__main__': unittest.main()
