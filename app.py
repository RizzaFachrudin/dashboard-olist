"""Dashboard eksekutif Olist, berjalan dari snapshot tanpa akses database."""
from datetime import date
from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import (DEFAULT_START, DEFAULT_END, KPI_NAMES, filter_orders, grouped,
                       load_snapshot, risk_summary, scorecard, segment_table, summarize, top_risks)

HERE = Path(__file__).resolve().parent
st.set_page_config(page_title='Olist | Dashboard Eksekutif', page_icon='📦', layout='wide')


@st.cache_data(show_spinner='Membaca snapshot pengiriman…')
def read_data(snapshot_mtime):
    return load_snapshot(HERE/'data')


def fmt(n, digits=2):
    if pd.isna(n): return 'Data tidak cukup'
    return f'{n:,.{digits}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def value_label(n, i):
    return fmt(n) + ('' if pd.isna(n) else '%' if i in (0, 6) else ' hari' if i < 5 else '')


def reset_filters():
    st.session_state.update(date_start=date.fromisoformat(DEFAULT_START), date_end=date.fromisoformat(DEFAULT_END),
                            region='Semua', state='Semua', metric='KPI01')


def plot(fig):
    fig.update_layout(template='plotly_white', margin=dict(l=10, r=10, t=25, b=15),
                      font=dict(family='Arial', size=12), height=350)
    st.plotly_chart(fig, width="stretch", config={'displaylogo': False})


def render_cards(cards):
    for indices, widths in [([0, 1, 2, 3], [1, 1, 1, 1]), ([4, 5, 6], [1, 1, 2])]:
        for i, col in zip(indices, st.columns(widths)):
            row = cards.iloc[i]
            color = '#1f704e' if row.status == 'Tercapai' else '#aa3042' if row.status == 'Tidak tercapai' else '#5c6874'
            unit = ' moneter/order' if i == 5 else ''
            gap_unit = ' pp' if i in (0, 6) else ' hari' if i < 5 else ' moneter/order'
            delta = '—' if pd.isna(row.gap) else ('+' if row.gap >= 0 else '') + fmt(row.gap) + gap_unit
            denominator = 'Dasar nilai barang+ongkir' if i == 6 else 'N'
            with col:
                st.markdown(f'''<div class="kpi" style="border-top-color:{color}">
                  <div class="kpi-title">{escape(row.kpi_code)} · {escape(row['name'])}</div>
                  <div class="kpi-value">{value_label(row.value, i)}<small>{unit}</small></div>
                  <div class="kpi-status" style="color:{color}">{escape(row.status)}</div>
                  <div class="kpi-note">Target {escape(row.direction)} {value_label(row.target, i)}{unit}</div>
                  <div class="kpi-note">Gap aktual − target: {delta}</div>
                  <div class="kpi-note">{denominator}: {fmt(row.denominator, 2 if i == 6 else 0)} {'moneter' if i == 6 else 'order'}</div>
                </div>''', unsafe_allow_html=True)


try:
    orders, targets, metadata = read_data((HERE/'data/snapshot.json').stat().st_mtime_ns)
except (OSError, ValueError, KeyError) as exc:
    st.error(f'Snapshot belum siap: {exc}')
    st.stop()

st.markdown('''<style>
.block-container{padding-top:4rem;padding-bottom:2rem;max-width:1550px}
.kpi{background:#fff;color:#172d3c;border:1px solid #dae2e8;border-top:3px solid;padding:17px;border-radius:8px;margin:5px 0 12px;min-height:205px}
.kpi-title{font-size:13px;color:#4d606d}.kpi-value{font-size:30px;margin:10px 0 5px;line-height:1.3}.kpi-value small{font-size:12px}.kpi-status{font-size:13px;font-weight:600}.kpi-note{font-size:12px;color:#526371;margin-top:5px}
</style>''', unsafe_allow_html=True)
st.caption('OLIST · LOGISTIK & SUPPLY CHAIN · BSC PROSES INTERNAL')
st.title('Kinerja Pemenuhan & Pengiriman')
st.write('Informasi untuk COO dan pimpinan Logistik / Supply Chain')

with st.sidebar:
    st.header('Tampilan dashboard')
    page = st.radio('Halaman', ['Ringkasan eksekutif', 'Proses dan ongkir', 'Risiko historis'], key='page')
    st.divider()
    st.caption('Data historis 2016–2018. Target akademik global menggunakan baseline 2017.')

for key, value in [('date_start', date.fromisoformat(DEFAULT_START)), ('date_end', date.fromisoformat(DEFAULT_END)),
                   ('region', 'Semua'), ('state', 'Semua'), ('metric', 'KPI01')]:
    if key not in st.session_state: st.session_state[key] = value
first, last = orders.purchase_at.min().date(), orders.purchase_at.max().date()
state_names = orders.set_index('customer_state').customer_state_name.to_dict()

with st.container(border=True):
    st.caption('PERIODE PEMBELIAN DAN WILAYAH PELANGGAN')
    start_col, end_col, region_col, state_col, reset_col = st.columns(
        [1, 1, 1.15, 1.65, 0.8], vertical_alignment='bottom')
    with start_col:
        start = st.date_input('Tanggal awal', min_value=first, max_value=last, key='date_start', format='DD/MM/YYYY')
    with end_col:
        end = st.date_input('Tanggal akhir', min_value=first, max_value=last, key='date_end', format='DD/MM/YYYY')
    with region_col:
        region = st.selectbox('Region pelanggan', ['Semua']+sorted(orders.customer_region.unique()), key='region')
    available = orders if region == 'Semua' else orders.loc[orders.customer_region.eq(region)]
    states = ['Semua']+sorted(available.customer_state.unique())
    if st.session_state['state'] not in states: st.session_state['state'] = 'Semua'
    with state_col:
        state = st.selectbox('Negara bagian pelanggan', states,
                             format_func=lambda x: 'Semua negara bagian' if x == 'Semua' else f'{x} · {state_names[x]}', key='state')
    with reset_col:
        st.button('Reset filter', on_click=reset_filters, width="stretch")

if start > end:
    st.error('Tanggal awal harus sebelum atau sama dengan tanggal akhir.')
    st.stop()
selected = filter_orders(orders, start, end, region, state)
if selected.empty:
    st.info('Tidak ada pesanan pada pilihan tanggal dan wilayah ini. Ubah filter atau pilih Reset filter.')
    st.stop()

summary = summarize(selected)
cards = scorecard(selected, targets)
region_label = state_names[state] if state != 'Semua' else region if region != 'Semua' else 'Seluruh Brasil'
st.caption(f'{start:%d/%m/%Y}–{end:%d/%m/%Y} · {region_label} · '
           f'{fmt(summary["eligible"], 0)} order eligible · {fmt(summary["late"], 0)} terlambat')
if start < date(2018, 1, 1) or end > date(2018, 8, 31):
    st.info('Periode eksplorasi di luar evaluasi Jan–Ags 2018. Target tetap pembanding akademik global, bukan target resmi periode ini.')

if page == 'Ringkasan eksekutif':
    failed = cards.loc[cards.status.eq('Tidak tercapai'), 'kpi_code'].tolist()
    if summary['eligible']:
        st.info(f'{len(failed)} dari 7 KPI belum mencapai pembanding akademik'+(': '+', '.join(failed) if failed else '.')+
                '. Telaah bersama volume dan komposisi pesanan.')
    render_cards(cards)
    left, right = st.columns([1.2, 1])
    with left:
        st.subheader('Tren indikator')
        code = st.selectbox('Indikator tren', targets.kpi_code.tolist(),
                            format_func=lambda x: x+' · '+KPI_NAMES[int(x[-2:])-1], key='metric')
        trend = grouped(selected, 'month')
        if not trend.empty:
            i = int(code[-2:])-1
            fig = px.line(trend, x='group', y=code, markers=True, labels={'group': 'Bulan pembelian', code: 'Persen' if i in (0, 6) else 'Hari' if i<5 else 'Moneter/order'})
            fig.add_hline(y=float(cards.iloc[i].target), line_dash='dash', line_color='#896714', annotation_text='Target akademik global')
            if i in (0, 6): fig.update_yaxes(range=[max(0, float(trend[code].min())-5), min(100, max(float(trend[code].max()),float(cards.iloc[i].target))+5)])
            plot(fig)
        else: st.info('Data layanan tidak cukup untuk tren.')
    with right:
        st.subheader('Wilayah dengan keterlambatan terbanyak')
        ranks = grouped(selected, 'customer_state').sort_values(['late', 'group'], ascending=[False, True]).head(5)
        if not ranks.empty:
            fig = px.bar(ranks.sort_values('late'), x='late', y='group', orientation='h', text='late',
                         hover_data={'orders': True, 'KPI01': ':.2f', 'KPI06': ':.2f'}, labels={'group': 'Negara bagian', 'late': 'Jumlah order terlambat'})
            plot(fig)
        else: st.info('Tidak ada data layanan untuk peringkat.')
        st.caption('Urutan berdasarkan jumlah keterlambatan; persentase OTD dan jumlah order tersedia pada tooltip.')
    st.caption(f'Total ongkir cohort: {fmt(summary["freight"])} moneter · '
               f'N ongkir: {fmt(summary["money_orders"],0)} · berat tidak lengkap: {fmt(summary["incomplete_weight"],0)} order eligible.')
    with st.expander('Definisi, baseline dan target akademik'):
        view = cards[['kpi_code', 'name', 'baseline', 'target', 'direction', 'denominator', 'assumption']]
        st.dataframe(view, hide_index=True, width="stretch")
        st.caption('Denominator KPI07 bersatuan nilai moneter barang+ongkir; KPI lainnya jumlah order. Gap persen memakai poin persentase.')
    st.download_button('Unduh scorecard pilihan (CSV)', cards.to_csv(index=False).encode('utf-8-sig'), 'scorecard_pilihan.csv', 'text/csv')

elif page == 'Proses dan ongkir':
    st.subheader('Durasi proses yang teramati')
    for i, col in zip([1, 2, 3], st.columns(3)):
        row = cards.iloc[i]
        col.metric(f'KPI0{i+1} · {KPI_NAMES[i]}', value_label(row.value, i))
        col.caption(f'Target ≤ {fmt(row.target)} hari · N {fmt(row.denominator,0)}')
    st.caption('Durasi total berdiri sendiri. Persiapan dan transit memiliki titik awal serta denominator berbeda; jangan dijumlahkan sebagai pengganti durasi total.')
    left, right = st.columns(2)
    with left:
        st.subheader('Ongkir dan ketepatan per wilayah')
        regions = grouped(selected, 'customer_state')
        if not regions.empty:
            regions['late_pct'] = 100-regions.KPI01
            fig = px.scatter(regions, x='KPI06', y='late_pct', size='orders', hover_name='group',
                             hover_data={'orders': True, 'KPI07': ':.2f'}, size_max=36,
                             labels={'KPI06': 'Ongkir/order', 'late_pct': 'Terlambat (%)'})
            fig.add_vline(x=float(cards.iloc[5].target), line_dash='dash', line_color='#896714')
            fig.add_hline(y=100-float(cards.iloc[0].target), line_dash='dash', line_color='#896714')
            plot(fig)
        else: st.info('Data layanan tidak cukup untuk perbandingan wilayah.')
    with right:
        st.subheader('Konteks ongkir per pesanan')
        segment = st.selectbox('Kelompok pesanan', ['Jumlah item', 'Berat', 'Nilai barang'], key='segment')
        segments = segment_table(selected, segment)
        if not segments.empty:
            plot(px.bar(segments, x='freight_per_order', y='segment', orientation='h',
                        hover_data=['orders'], labels={'freight_per_order': 'Moneter/order', 'segment': 'Kelompok'}))
        else: st.info('Tidak ada order eligible ongkir pada pilihan ini.')
    st.caption('Garis referensi merupakan target akademik. Kelompok bersifat deskriptif; ongkir tinggi bukan bukti pemborosan. Berat tidak lengkap dipisahkan dan tidak menggugurkan KPI lain.')
    st.subheader('Perbandingan negara bagian')
    st.dataframe(grouped(selected, 'customer_state').sort_values('late', ascending=False), hide_index=True, width="stretch")

else:
    st.warning('Simulasi historis saat checkout, horizon sampai estimasi tiap order. Model belum layak untuk klasifikasi operasional otomatis; precision global sekitar 9,77% dan banyak false positive.')
    r = risk_summary(selected)
    if not r['n']:
        st.info('Tidak ada prediksi pada pilihan ini. Skor kosong bukan risiko nol; prediksi tersedia untuk cohort test Jan–Ags 2018.')
    else:
        a, b, c = st.columns(3)
        a.metric('Pesanan dinilai', fmt(r['n'], 0))
        b.metric('Ditandai model', fmt(r['flagged'], 0))
        c.metric('Rata-rata skor model', fmt(r['mean_score'])+'%')
        left, right = st.columns(2)
        with left:
            st.subheader('Skor dan keterlambatan aktual')
            parts=[]
            for state_code, part in selected.loc[selected.has_prediction.eq(1)].groupby('customer_state'):
                q=risk_summary(part)
                parts.append(dict(state=state_code, n=q['n'], score=q['mean_score'], actual=q['actual_rate']))
            chart = pd.DataFrame(parts).sort_values('n', ascending=False).head(5).melt(id_vars=['state', 'n'], value_vars=['score', 'actual'], var_name='Jenis', value_name='Persen')
            chart['Jenis'] = chart.Jenis.map({'score': 'Rata-rata skor', 'actual': 'Terlambat aktual'})
            plot(px.bar(chart, y='state', x='Persen', color='Jenis', barmode='group', orientation='h', hover_data=['n'],
                        color_discrete_sequence=['#175b8a', '#aa3042'], labels={'state': 'Negara bagian'}))
        with right:
            st.subheader('Kualitas pada pilihan aktif')
            st.metric('Precision subset', value_label(r['precision'], 0))
            st.metric('Recall subset', value_label(r['recall'], 0))
            st.write(f'TP / FP / FN: **{fmt(r["tp"],0)} / {fmt(r["fp"],0)} / {fmt(r["fn"],0)}**')
            st.caption(f'ROC-AUC global seluruh test: {fmt(metadata["global_test_metrics"]["roc_auc"],6)}. AUC ini tetap dan tidak dihitung ulang mengikuti filter. Precision/recall subset di atas mengikuti filter.')
        st.subheader('Detail pendukung: 10 skor tertinggi')
        detail = top_risks(selected)[['order_id', 'purchase_at', 'customer_state', 'risk_score', 'is_late']].copy()
        detail['risk_score_pct'] = 100*detail.pop('risk_score')
        detail['outcome_aktual'] = detail.pop('is_late').map({1: 'Terlambat', 0: 'Tepat waktu'})
        st.dataframe(detail, hide_index=True, width="stretch")
        st.caption('Skor tertinggi adalah ranking pada pilihan aktif. Outcome aktual hanya untuk audit retrospektif, bukan fitur prediksi. Metrik subset memakai seluruh order dinilai, bukan sepuluh baris ini.')

st.divider()
st.caption('Ongkir tercatat bukan biaya operasional. Satu order belum tentu satu shipment. Tidak tersedia rute, posisi kurir atau gangguan lalu lintas langsung.')
st.caption(f'Snapshot: {metadata["exported_at_utc"]} · model {metadata["model_version"]} · analisis historis 2016–2018.')
