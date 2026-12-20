"""Rekonsiliasi scorecard dan uji interaksi nyata dengan Streamlit AppTest."""
from datetime import date
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
from analytics import filter_orders, grouped, load_snapshot, risk_summary, scorecard, summarize


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.targets, cls.meta = load_snapshot(APP/'data')
        cls.selected = filter_orders(cls.data, '2018-01-01', '2018-08-31')

    def test_default_scorecard_matches_export(self):
        expected = pd.read_csv(APP/'data/expected_scorecard.csv').sort_values('kpi_code')
        actual = scorecard(self.selected, self.targets)
        np.testing.assert_allclose(actual.value, expected.actual_value, atol=1e-9, rtol=1e-10)
        self.assertEqual(actual.status.tolist(), expected.achievement_status.tolist())
        self.assertEqual(summarize(self.selected)['eligible'], 52777)

    def test_source_has_no_order_multiplication(self):
        self.assertEqual(len(self.data), self.meta['orders'])
        self.assertTrue(self.data.order_id.is_unique)
        self.assertEqual(len(self.targets), 7)

    def test_month_and_state_reaggregation(self):
        for field in ['month', 'customer_state']:
            frame = grouped(self.selected, field)
            self.assertEqual(int(frame.orders.sum()), 52777)
            self.assertEqual(int(frame.late.sum()), 4078)
            self.assertAlmostEqual(frame.freight.sum()/frame.monetary_orders.sum(), 23.369316937302237, places=10)
        for state in self.selected.customer_state.unique():
            part = filter_orders(self.data, '2018-01-01', '2018-08-31', state=state)
            row = grouped(self.selected, 'customer_state').set_index('group').loc[state]
            np.testing.assert_allclose(np.asarray(summarize(part)['values'], dtype=float),
                                       row[[f'KPI{i:02}' for i in range(1,8)]].to_numpy(dtype=float), equal_nan=True)

    def test_no_late_and_empty(self):
        empty = scorecard(self.data.iloc[:0], self.targets)
        self.assertTrue(empty.value.isna().all())
        self.assertTrue(empty.status.eq('Data tidak cukup').all())
        ap = scorecard(filter_orders(self.data, '2018-01-01', '2018-08-31', state='AP'), self.targets)
        self.assertEqual(ap.iloc[0].value, 100)
        self.assertTrue(pd.isna(ap.iloc[4].value))

    def test_money_ratio_and_zero_denominator(self):
        d = self.selected.loc[self.selected.eligible_freight.eq(1)].head(2).copy()
        d['total_freight'] = [0, 20]
        d['total_price'] = [100, 80]
        d['total_order_value'] = [100, 100]
        self.assertEqual(summarize(d)['values'][5:], [10., 10.])
        d['total_order_value'] = 0
        self.assertTrue(pd.isna(summarize(d)['values'][6]))

    def test_date_end_inclusive_and_invalid_range(self):
        d = filter_orders(self.data, '2018-01-01', '2018-01-01')
        self.assertGreater(len(d), 0)
        self.assertTrue(d.purchase_at.ge('2018-01-01').all())
        self.assertTrue(d.purchase_at.lt('2018-01-02').all())
        self.assertTrue(filter_orders(self.data, '2018-08-31', '2018-01-01').empty)

    def test_risk_confusion_and_missing_coverage(self):
        r = risk_summary(self.selected)
        cm = self.meta['global_test_metrics']['confusion_matrix']
        self.assertEqual((r['tp'],r['fp'],r['fn']), (cm['tp'],cm['fp'],cm['fn']))
        self.assertEqual(r['n'], 52777)
        self.assertEqual(risk_summary(filter_orders(self.data,'2017-01-01','2017-12-31'))['n'], 0)

    def test_app_navigation_filters_reset(self):
        app = AppTest.from_file(str(APP/'app.py'), default_timeout=40).run()
        self.assertFalse(app.exception, app.exception)
        self.assertTrue(any('92,27%' in x.value for x in app.markdown))
        app.selectbox(key='state').select('SP').run()
        self.assertFalse(app.exception)
        self.assertTrue(any('23.329 order eligible' in x.value for x in app.caption))
        app.radio(key='page').set_value('Proses dan ongkir').run()
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.selectbox(key='state').value, 'SP')
        app.selectbox(key='segment').select('Berat').run()
        self.assertFalse(app.exception)
        app.radio(key='page').set_value('Risiko historis').run()
        self.assertFalse(app.exception, app.exception)
        self.assertTrue(any(x.value=='23.329' for x in app.metric))
        app.selectbox(key='region').select('Norte').run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox(key='state').value, 'Semua')
        self.assertNotIn('SP', app.selectbox(key='state').options)
        app.selectbox(key='state').select('AP').run()
        self.assertFalse(app.exception)
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox(key='state').value, 'Semua')
        app.date_input(key='date_start').set_value(date(2017,1,1))
        app.date_input(key='date_end').set_value(date(2017,12,31)).run()
        self.assertTrue(any('Tidak ada prediksi' in x.value for x in app.info))
        app.date_input(key='date_start').set_value(date(2018,8,31))
        app.date_input(key='date_end').set_value(date(2018,1,1)).run()
        self.assertTrue(any('Tanggal awal' in x.value for x in app.error))
        self.assertFalse(app.exception)


if __name__ == '__main__': unittest.main(verbosity=2)
