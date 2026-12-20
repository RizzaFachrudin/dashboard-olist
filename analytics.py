"""Analitik snapshot Olist. Seluruh fungsi hanya membaca data lokal."""
from pathlib import Path
import json

import numpy as np
import pandas as pd

KPI_NAMES = ['Ketepatan pengiriman', 'Durasi pemenuhan', 'Durasi persiapan',
             'Durasi transit', 'Hari keterlambatan', 'Ongkir per pesanan', 'Porsi ongkir']
DEFAULT_START = '2018-01-01'
DEFAULT_END = '2018-08-31'


def load_snapshot(folder):
    folder = Path(folder)
    meta = json.loads((folder/'snapshot.json').read_text(encoding='utf-8'))
    d = pd.read_csv(folder/'orders.csv.gz', parse_dates=['purchase_at'], low_memory=False)
    targets = pd.read_csv(folder/'targets.csv').sort_values('kpi_code').reset_index(drop=True)
    if d.order_id.isna().any() or not d.order_id.is_unique:
        raise ValueError('Snapshot harus memiliki satu baris per order_id.')
    if len(d) != meta['orders'] or len(targets) != 7:
        raise ValueError('Jumlah order atau target berbeda dari metadata snapshot.')
    expected = [f'KPI{i:02}' for i in range(1, 8)]
    if targets.kpi_code.tolist() != expected:
        raise ValueError('Snapshot target harus memuat tepat KPI01–KPI07.')
    scored = d.loc[d.has_prediction.eq(1)]
    if len(scored) != meta['orders_with_prediction'] or not scored.model_version.eq(meta['model_version']).all():
        raise ValueError('Cakupan atau versi prediksi tidak cocok dengan metadata.')
    if scored.risk_score.isna().any() or not scored.risk_score.between(0, 1).all():
        raise ValueError('Skor prediksi harus valid pada rentang 0–1.')
    if d.loc[d.has_prediction.eq(0), 'risk_score'].notna().any():
        raise ValueError('Order tanpa prediksi seharusnya tidak memiliki skor.')
    if d.loc[d.complete_weight.eq(0), 'weight_g_sum'].notna().any():
        raise ValueError('Berat total tidak lengkap harus tetap kosong.')
    return d, targets, meta


def filter_orders(d, start, end, region='Semua', state='Semua'):
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if start > end:
        return d.iloc[:0].copy()
    mask = d.purchase_at.ge(start) & d.purchase_at.lt(end+pd.Timedelta(days=1))
    if region != 'Semua': mask &= d.customer_region.eq(region)
    if state != 'Semua': mask &= d.customer_state.eq(state)
    return d.loc[mask].copy()


def summarize(d):
    service = d.loc[d.eligible_delivery.eq(1)]
    money = service.loc[service.eligible_freight.eq(1)]
    late = service.loc[service.is_late.eq(1)]
    total_freight, total_value = float(money.total_freight.sum()), float(money.total_order_value.sum())
    values = [100*(1-service.is_late.mean()), service.delivery_days.mean(), service.handover_days.mean(),
              service.transit_days.mean(), late.late_days.mean(),
              total_freight/len(money) if len(money) else np.nan,
              100*total_freight/total_value if total_value > 0 else np.nan]
    denominators = [len(service), int(service.delivery_days.count()), int(service.handover_days.count()),
                    int(service.transit_days.count()), len(late), len(money), total_value]
    return {'values': values, 'denominators': denominators, 'orders': len(d), 'eligible': len(service),
            'late': len(late), 'money_orders': len(money), 'freight': total_freight,
            'goods': float(money.total_price.sum()), 'total_value': total_value,
            'incomplete_weight': int(service.complete_weight.eq(0).sum())}


def scorecard(d, targets):
    s = summarize(d)
    rows = []
    for i, t in enumerate(targets.itertuples()):
        value, target = float(s['values'][i]), float(t.target_value)
        status = 'Data tidak cukup' if pd.isna(value) else 'Tercapai' if (value >= target if i == 0 else value <= target) else 'Tidak tercapai'
        rows.append(dict(kpi_code=t.kpi_code, name=KPI_NAMES[i], value=value, target=target,
                         baseline=float(t.baseline_value), gap=value-target,
                         direction=t.direction_name, status=status,
                         denominator=s['denominators'][i], assumption=t.assumption_text))
    return pd.DataFrame(rows)


def grouped(d, field):
    data = d.copy()
    if field == 'month': data['month'] = data.purchase_at.dt.to_period('M').dt.to_timestamp()
    rows = []
    for key, g in data.groupby(field, dropna=False, sort=True):
        s = summarize(g)
        if not s['eligible']: continue
        row = dict(group=key, orders=s['eligible'], late=s['late'], freight=s['freight'],
                   monetary_orders=s['money_orders'])
        row.update({f'KPI{i:02}': value for i, value in enumerate(s['values'], 1)})
        rows.append(row)
    return pd.DataFrame(rows, columns=['group', 'orders', 'late', 'freight', 'monetary_orders']+[f'KPI{i:02}' for i in range(1, 8)])


def risk_summary(d):
    p = d.loc[d.has_prediction.eq(1)]
    tp = int((p.predicted_late.eq(1) & p.is_late.eq(1)).sum())
    fp = int((p.predicted_late.eq(1) & p.is_late.eq(0)).sum())
    fn = int((p.predicted_late.eq(0) & p.is_late.eq(1)).sum())
    flagged, late = int(p.predicted_late.eq(1).sum()), int(p.is_late.eq(1).sum())
    return dict(n=len(p), flagged=flagged, actual_late=late, tp=tp, fp=fp, fn=fn,
                mean_score=100*p.risk_score.mean(), actual_rate=100*p.is_late.mean(),
                precision=100*tp/flagged if flagged else np.nan,
                recall=100*tp/late if late else np.nan)


def segment_table(d, kind):
    g = d.loc[d.eligible_freight.eq(1)].copy()
    if kind == 'Jumlah item':
        g['segment'] = np.select([g.item_count.eq(1), g.item_count.le(3)], ['1 item', '2–3 item'], default='4+ item')
    elif kind == 'Berat':
        g['segment'] = np.select([g.complete_weight.ne(1), g.weight_g_sum.eq(0), g.weight_g_sum.le(1000), g.weight_g_sum.le(5000)],
                                 ['Tidak lengkap', '0 kg', '>0–1 kg', '>1–5 kg'], default='>5 kg')
    else:
        g['segment'] = np.select([g.total_price.le(100), g.total_price.le(500)], ['≤100', '>100–500'], default='>500')
    rows = []
    for label, part in g.groupby('segment'):
        s = summarize(part)
        rows.append(dict(segment=label, orders=s['money_orders'], freight_per_order=s['values'][5]))
    return pd.DataFrame(rows, columns=['segment', 'orders', 'freight_per_order'])


def top_risks(d, limit=10):
    return d.loc[d.has_prediction.eq(1)].sort_values(['risk_score', 'order_id'], ascending=[False, True]).head(limit).copy()
