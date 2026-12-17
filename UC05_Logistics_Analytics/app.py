"""UC05 interface. All analytical decisions stay in src/reconcile.py and src/views.py."""
from pathlib import Path
import json
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter, FuncFormatter
import pandas as pd
import seaborn as sns
import streamlit as st
from src.views import (check_snapshot, filter_rows, delivered_stats, delivery_groups,
                       open_stats, billing_stats, search_queue, percent)

DATA = Path(__file__).resolve().parent / 'data' / 'processed'
PAGES = ['01  Executive overview', '02  Delivered performance',
         '03  Open overdue tracker', '04  Billing & investigation']
TEAL, BLUE, AMBER, INK, MUTED = '#087E83', '#647C9B', '#C17A36', '#182D3E', '#526577'
LABELS = {'carrier_group': 'Carrier', 'service_code_clean': 'Service', 'route': 'Route',
          'zone_clean': 'Zone', 'aging_bucket': 'Aging bucket', 'priority': 'Priority', 'issue': 'Issue type'}
WATERFALL = {'exact_duplicate':'Exact repeats', 'conflicting_LC':'Conflicting LC versions',
             'cancelled_returned':'Cancelled / returned', 'status_conflict':'Status conflicts',
             'invalid_dates':'Invalid dates', 'delivered':'Eligible delivered', 'open':'Eligible open'}
BILLING = {'comparable':'Ordinary comparable INR', 'outlier':'Separate charge outliers',
           'operationally_excluded':'Operationally excluded', 'invalid_numeric':'Invalid numeric values',
           'reference_mismatch':'Reference mismatch', 'unmapped_contract':'Unmapped contract',
           'conflicting_version':'Conflicting version', 'currency_unresolved':'Unresolved currency',
           'USD':'USD (not compared)', 'extreme_weight':'Extreme weight'}
DISPLAY = {'source_row':'Source row', 'record_id':'Record ID', 'shipment_id':'Shipment ID',
           'carrier_group':'Carrier', 'service_code_clean':'Service', 'route':'Route',
           'promised_dt':'Promised at (UTC)', 'delivered_dt':'Delivered at (UTC)',
           'delay_hours':'Delay (h)', 'overdue_hours':'Overdue (h)', 'aging_bucket':'Aging',
           'rank':'Rank', 'priority':'Priority', 'issue':'Issue', 'verified_fact':'Verified fact',
           'human_review':'Human review required', 'charge_clean':'Actual charge',
           'expected_inr':'Expected INR', 'charge_diff_inr':'Difference INR'}

st.set_page_config(page_title='UC05 | Logistics Intelligence', page_icon='🚚', layout='wide',
                   initial_sidebar_state='expanded')
# Small layout refinements; Streamlit's native controls remain accessible and functional.
st.markdown('''<style>
.block-container {max-width: 1440px; padding-top: 2.2rem; padding-bottom: 2rem;}
[data-testid="stSidebar"] {border-right: 1px solid #DCE5EA;}
[data-testid="stMetricValue"] {font-size: clamp(1.2rem, 2.0vw, 2rem); font-weight: 650; letter-spacing:-.035em;}
[data-testid="stMetricLabel"] p {font-size: .85rem; font-weight: 500;}
h1 {letter-spacing: -.045em; font-weight: 700;}
h2, h3 {letter-spacing: -.025em;}
[data-testid="stCaptionContainer"] {line-height: 1.45;}
</style>''', unsafe_allow_html=True)
sns.set_theme(style='whitegrid', font_scale=.92, rc={'axes.spines.top':False, 'axes.spines.right':False,
    'axes.spines.left':False, 'axes.edgecolor':'#D8E2E8', 'grid.color':'#E8EEF1',
    'axes.labelcolor':MUTED, 'xtick.color':MUTED, 'ytick.color':MUTED, 'text.color':INK,
    'font.family':'DejaVu Sans', 'figure.facecolor':'white', 'axes.facecolor':'white'})

@st.cache_data(show_spinner='Loading verified snapshot…')
def load_data(version):
    shipments = pd.read_csv(DATA/'reconciled_shipments.csv.gz')
    queue = pd.read_csv(DATA/'investigation_list.csv.gz')
    metrics = json.loads((DATA/'summary_metrics.json').read_text(encoding='utf-8'))
    check_snapshot(shipments, queue, metrics)
    quality = pd.read_csv(DATA/'quality_flags.csv', index_col=0)
    sensitivity = pd.read_csv(DATA/'threshold_sensitivity.csv')
    return shipments, queue, metrics, quality, sensitivity

try:
    filenames = ['reconciled_shipments.csv.gz','investigation_list.csv.gz','summary_metrics.json',
                 'quality_flags.csv','threshold_sensitivity.csv']
    version = tuple((DATA/name).stat().st_mtime_ns for name in filenames)
    data, queue, m, quality, sensitivity = load_data(version)
except (OSError, ValueError, AssertionError, KeyError) as error:
    st.error('Snapshot missing or inconsistent. Run python -m src.reconcile from the repository root.')
    st.stop()


def fmt(value, suffix=''):
    return 'N/A' if value is None else f'{value:,.2f}{suffix}'


def money(value):
    if value is None:
        return 'N/A'
    return f'{"−" if value < 0 else ""}₹{abs(value):,.2f}'


def metrics_row(items):
    """Keep KPI labels, values and spacing consistent across all screens."""
    for col, (label, value) in zip(st.columns(len(items), gap='small'), items):
        with col.container(border=True):
            st.metric(label, value)


def chart(fig):
    fig.tight_layout(pad=1.1)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)


def bar(series, xlabel, color=TEAL, horizontal=False):
    if series.empty:
        st.info('No matching records for this chart.')
        return
    height = max(2.1, .37*len(series)+.65) if horizontal else 2.8
    fig, ax = plt.subplots(figsize=(7, height))
    series.plot(kind='barh' if horizontal else 'bar', ax=ax, color=color, rot=0)
    ax.set_xlabel(xlabel if horizontal else '')
    ax.set_ylabel('' if horizontal else xlabel)
    ax.bar_label(ax.containers[0], labels=[f'{x:,.0f}' for x in series], padding=4, fontsize=9)
    ax.margins(x=.20 if horizontal else .04, y=.20)
    (ax.xaxis if horizontal else ax.yaxis).set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    ax.grid(axis='y' if horizontal else 'x', visible=False)
    chart(fig)


def heading(step, title, subtitle):
    st.caption(f'UC05 / {step:02d} of 04')
    st.title(title)
    st.caption(subtitle)
    st.caption('Provisional snapshot • Reference JSON missing • Inferred cutoff and empirical billing rates')


def save_widget(key):
    """Retain each page's filters when its widgets are temporarily not rendered."""
    st.session_state[f'saved_{key}'] = st.session_state[key]


def reset_widgets(keys):
    for key in keys:
        st.session_state.pop(key, None)
        st.session_state.pop(f'saved_{key}', None)


def multi(label, choices, key, **kwargs):
    saved = st.session_state.get(f'saved_{key}', [])
    st.session_state[key] = [x for x in st.session_state.get(key, saved) if x in choices]
    st.session_state[f'saved_{key}'] = st.session_state[key]
    return st.multiselect(label, choices, key=key, placeholder='All', on_change=save_widget,
                          args=(key,), **kwargs)


def filters(frame, key, columns):
    """Local, independent filters. All charts on this page use this selection."""
    chosen = {}
    with st.container(border=True):
        title, reset = st.columns([4,1])
        title.markdown('**Filter shipments**')
        reset.button('Reset', key=f'reset_{key}', on_click=reset_widgets,
                     args=([f'{key}_{col}' for col in columns],), use_container_width=True)
        for area, col in zip(st.columns(len(columns)), columns):
            choices = sorted(frame[col].fillna('MISSING').unique().tolist())
            with area:
                chosen[col] = multi(LABELS[col], choices, f'{key}_{col}')
        selected = filter_rows(frame, chosen)
        st.caption(f'{len(selected):,} of {len(frame):,} shipments in this view · Empty filter = all')
    return selected


def readable(frame):
    return frame.rename(columns=DISPLAY)


def table_download(frame, name, key, visible=None):
    """Preview 100 rows, export every matching row with the original field names."""
    if frame.empty:
        st.info('No matching records. Adjust the filters to continue.')
        return
    page_size = 100
    pages = (len(frame)+page_size-1)//page_size
    page_key = f'page_{key}'
    st.session_state[page_key] = max(1, min(int(st.session_state.get(page_key, 1)), pages))
    info, page_col, action = st.columns([3,1,2])
    with page_col:
        page = st.number_input('Page', min_value=1, max_value=pages, step=1, key=page_key)
    info.markdown(f'**{len(frame):,} matching records**')
    info.caption(f'Page {page} of {pages} · up to 100 rows per page')
    download = frame.copy()
    download['analysis_limitation'] = m['limitation']
    action.download_button('Download CSV', download.to_csv(index=False).encode('utf-8'), name,
                           'text/csv', key=f'download_{key}', use_container_width=True,
                           help='Includes every matching row, not just the displayed page.')
    preview = frame.iloc[(page-1)*page_size:page*page_size]
    if visible is not None:
        preview = preview[visible]
    st.dataframe(readable(preview), hide_index=True, use_container_width=True, height=365)


def go(page, billing_view=None):
    st.session_state['navigation'] = PAGES[page]
    if billing_view is not None:
        st.session_state['saved_billing_view'] = billing_view
        st.session_state['billing_view'] = billing_view


def footer(index):
    st.divider()
    previous, space, following = st.columns([2,2,2])
    if index > 0:
        previous.button('← ' + PAGES[index-1][4:], key=f'prev_{index}', on_click=go, args=(index-1,), use_container_width=True)
    if index < 3:
        following.button('Next: ' + PAGES[index+1][4:] + ' →', key=f'next_{index}', on_click=go,
                         args=(index+1,), type='primary', use_container_width=True)
    else:
        following.button('Back to overview', key='finish', on_click=go, args=(0,), use_container_width=True)


with st.sidebar:
    st.title('Logistics Intelligence')
    st.caption('UC05 · Decision support')
    st.divider()
    page = st.radio('WORKSPACE', PAGES, key='navigation')
    st.divider()
    st.markdown('**Reporting snapshot**')
    st.caption(pd.Timestamp(m['cutoff_utc']).strftime('%d %b %Y · %H:%M UTC'))
    st.caption('Simulated data · not live tracking')
    with st.expander('Methodology & limitations'):
        st.write(m['limitation'])
        st.caption('Timestamps without timezone are interpreted as UTC. Cutoff uses the latest parseable actual event. No official SLA, rate card or FX conversion. Priorities and charge tolerances are analyst-defined.')
        st.caption('Delivery notes are excluded from dashboard-facing data. Human verification is required.')
    st.caption('Workflow: understand → compare → prioritize → investigate')

if page == PAGES[0]:
    heading(1, 'Executive overview', 'Start here · Understand the workload, data reliability and investigation priorities.')
    metrics_row([('Received rows',f"{m['received']:,}"),('Unique shipments',f"{m['retained']:,}"),
                 ('Operationally eligible',f"{m['eligible_operational']:,}"),('On-time rate',fmt(m['on_time_pct'],'%')),
                 ('Open overdue',f"{m['overdue']:,}")])
    st.subheader('Investigation priorities')
    a,b,c = st.columns(3)
    with a.container(border=True):
        st.markdown('**Delivery performance**')
        st.markdown(f"{m['late']:,} late shipments · {m['median_late_hours']:.2f} h median late delay")
        st.button('Explore delivery →', on_click=go, args=(1,), key='overview_delivery', use_container_width=True)
    with b.container(border=True):
        st.markdown('**Open shipment backlog**')
        st.markdown(f"{m['aging']['>7d']:,} open shipments beyond 7 days")
        st.button('Review overdue →', on_click=go, args=(2,), key='overview_open', use_container_width=True)
    with c.container(border=True):
        st.markdown('**Charge investigation**')
        st.markdown(f"{m['outliers']:,} empirical charge outliers · not verified invoice errors")
        st.button('Open investigation queue →', on_click=go, args=(3,'Investigation queue'), key='overview_billing', use_container_width=True)
    left, right = st.columns([1.12,1], gap='large')
    with left.container(border=True):
        st.subheader('Record reconciliation')
        st.caption(f"Nested totals · {m['received']:,} received rows")
        stages = pd.Series({'Received':m['received'], 'After exact repeats':m['received']-m['waterfall']['exact_duplicate'],
                           'Unique LR':m['retained'], 'Operationally eligible':m['eligible_operational']})
        bar(stages.iloc[::-1], 'Rows', horizontal=True)
    with right.container(border=True):
        st.subheader('Exclusive waterfall')
        waterfall = pd.Series(m['waterfall'],name='Rows').rename(index=WATERFALL).rename_axis('Category').reset_index()
        st.dataframe(waterfall, hide_index=True, use_container_width=True, height=282)
        st.caption(f"{waterfall['Rows'].sum():,} accounted for · Zero reconciliation mismatch")
    with st.expander('Data quality, supporting evidence & exports'):
        st.caption(f"Independent flags · n={m['retained']:,} retained · counts overlap")
        q=quality['affected_shipments'].nlargest(10).sort_values()
        q.index=q.index.str.replace('_',' ').str.capitalize()
        bar(q,'Shipments',horizontal=True,color=BLUE)
        a,b=st.columns(2)
        a.download_button('Summary metrics (JSON)',json.dumps(m,indent=2).encode(),'summary_metrics.json','application/json',use_container_width=True)
        b.download_button('Quarantine audit (CSV.gz)',(DATA/'quarantine_exceptions.csv.gz').read_bytes(),'quarantine_exceptions.csv.gz','application/gzip',use_container_width=True)
        st.caption('Quarantine export excludes raw notes. Missing or unrecognized carrier IDs remain in valid operational views.')

elif page == PAGES[1]:
    heading(2, 'Delivered performance', 'Compare delivery reliability by carrier, service and route.')
    frame = filters(data[data['bucket'].eq('delivered')], 'delivery', ['carrier_group','service_code_clean','route'])
    stats = delivered_stats(frame)
    metrics_row([('Eligible delivered',f"{stats['n']:,}"),('On-time rate',fmt(stats['on_time_pct'],'%')),
                 ('On time',f"{stats['on_time']:,}"),('Late',f"{stats['late']:,}"),('Median late delay',fmt(stats['median_late_hours'],' h'))])
    st.caption('On time = delivery at or before promise. Only eligible delivered records enter the denominator.')
    if not frame.empty:
        with st.container(border=True):
            st.subheader('Performance comparison')
            a,b=st.columns(2)
            dimension=a.selectbox('Compare by',['carrier_group','service_code_clean','route'],format_func=lambda x:LABELS[x],key='delivery_dimension')
            rank=b.selectbox('Rank by',['Highest volume','Lowest on-time rate','Most late shipments'],key='delivery_rank')
            groups=delivery_groups(frame,dimension)
            if rank=='Lowest on-time rate': groups=groups.sort_values('on_time_pct')
            elif rank=='Most late shipments': groups=groups.sort_values('late',ascending=False)
            shown=groups.head(12).iloc[::-1]
            st.caption(f'Up to 12 groups · filtered delivered n={len(frame):,} · rate denominator shown per group')
            fig,ax=plt.subplots(figsize=(9,max(2.0,.32*len(shown)+.7)))
            labels=[f'{i}  (n={n:,})' for i,n in zip(shown.index,shown['n'])]
            ax.barh(labels,shown['on_time_pct'],color=TEAL,height=.62)
            ax.set(xlim=(0,110),xlabel='On-time rate (%)'); ax.set_xticks([0,20,40,60,80,100]); ax.grid(axis='y',visible=False)
            ax.bar_label(ax.containers[0],fmt='%.1f%%',padding=3,fontsize=9)
            chart(fig)
            with st.expander('All comparison groups'):
                st.dataframe(groups.round(2).rename(columns={'n':'Delivered','on_time':'On time','late':'Late','on_time_pct':'On-time %'}),use_container_width=True)
        late=frame[frame['delay_hours'].gt(0)]
        with st.container(border=True):
            st.subheader('Delay severity')
            if not late.empty:
                st.caption(f'Late deliveries only · n={len(late):,} · hours after promise')
                fig,ax=plt.subplots(figsize=(9,3.2))
                sns.boxplot(data=late,x='carrier_group',y='delay_hours',ax=ax,color='#81C3C4',fliersize=2,linewidth=1)
                counts=late['carrier_group'].value_counts()
                labels=[f'{t.get_text()}\nn={counts.get(t.get_text(),0):,}' for t in ax.get_xticklabels()]
                ax.set_xticks(ax.get_xticks(),labels); ax.set(xlabel='',ylabel='Delay (hours)'); chart(fig)
            else: st.info('No late deliveries in this selection.')
    else:
        st.info('No eligible delivered shipments match these filters.')
    with st.expander('Shipment records & download'):
        table_download(frame[['record_id','shipment_id','carrier_group','service_code_clean','route','promised_dt','delivered_dt','delay_hours']], 'delivered_filtered.csv','delivered')

elif page == PAGES[2]:
    heading(3, 'Open overdue tracker', 'Prioritize active shipments using their age at the inferred cutoff.')
    frame=filters(data[data['bucket'].eq('open')],'open',['carrier_group','route'])
    stats=open_stats(frame)
    metrics_row([('Eligible open',f"{stats['n']:,}"),('Overdue',f"{stats['overdue']:,}"),
                 ('Overdue rate',fmt(stats['overdue_pct'],'%')),('Beyond 7 days',f"{stats['over_7d']:,}")])
    with st.container(border=True):
        st.subheader('Overdue aging')
        st.caption(f"n={stats['n']:,} eligible open · measured at inferred cutoff, not today")
        if len(frame): bar(stats['aging'],'Shipments',color=AMBER)
        else: st.info('No open shipments match these filters.')
    st.subheader('Shipment action list')
    st.caption('Oldest first. Aging filter below applies only to the action list and its download.')
    buckets=multi('Aging bucket',stats['aging'].index.tolist(),'open_aging')
    tracker=filter_rows(frame,{'aging_bucket':buckets}).sort_values('overdue_hours',ascending=False)
    table_download(tracker[['source_row','record_id','shipment_id','carrier_group','route','promised_dt','overdue_hours','aging_bucket']],'open_tracker.csv','open')
    with st.expander('Eligibility definition'):
        st.write('Active in-transit shipments with genuinely blank delivery timestamps and valid dates. Open shipments are not included in delivered performance.')

else:
    heading(4, 'Billing & investigation', 'Compare INR charges against empirical expectations and review supporting exceptions.')
    frame=filters(data,'billing',['carrier_group','service_code_clean','route'])
    st.session_state['billing_view'] = st.session_state.get('billing_view',st.session_state.get('saved_billing_view','Charge analysis'))
    section=st.radio('Billing workspace',['Charge analysis','Investigation queue'],horizontal=True,key='billing_view',on_change=save_widget,args=('billing_view',),label_visibility='collapsed')
    if section=='Charge analysis':
        stats=billing_stats(frame); outs=billing_stats(frame,'outlier')
        metrics_row([('Comparable INR',f"{stats['n']:,}"),('Actual INR',money(stats['actual']) if stats['n'] else 'N/A'),
                     ('Empirical expected INR',money(stats['expected']) if stats['n'] else 'N/A'),('Net difference',money(stats['net']) if stats['n'] else 'N/A')])
        st.caption(f"Ordinary comparison coverage: {stats['n']:,}/{len(frame):,} ({fmt(percent(stats['n'],len(frame)),'%')}) · outliers separate · no FX conversion")
        ordinary=frame[frame['billing_bucket'].eq('comparable')]
        left,right=st.columns(2,gap='large')
        with left.container(border=True):
            st.subheader('Actual vs. expected')
            st.caption(f'Ordinary INR · n={len(ordinary):,} · by carrier')
            if len(ordinary):
                grouped=ordinary.groupby('carrier_group')[['charge_clean','expected_inr']].sum()
                grouped.columns=['Actual','Empirical expected']
                fig,ax=plt.subplots(figsize=(7,3.1)); grouped.plot.bar(ax=ax,rot=0,color=[TEAL,BLUE],width=.72)
                ax.set(ylabel='INR (lakh)',xlabel=''); ax.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x/100000:,.1f}'))
                ax.legend(frameon=False,loc='upper left',fontsize=8); ax.grid(axis='x',visible=False); chart(fig)
            else: st.info('No ordinary comparable records.')
        with right.container(border=True):
            st.subheader('Charge difference distribution')
            st.caption(f'Ordinary residuals · n={len(ordinary):,}')
            if len(ordinary):
                fig,ax=plt.subplots(figsize=(7,3.1)); ax.hist(ordinary['charge_diff_inr'],bins=40,color=TEAL)
                ax.axvline(0,color=INK,linestyle='--',linewidth=1); ax.set(xlabel='Actual − expected (INR)',ylabel='Shipments')
                ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}')); ax.grid(axis='x',visible=False); chart(fig)
            else: st.info('No ordinary residuals to display.')
        with st.container(border=True):
            st.subheader('Variance & separate outliers')
            metrics_row([('Positive differences',money(stats['positive'])),('Negative differences',money(stats['negative'])),
                         ('Outlier shipments',f"{outs['n']:,}"),('Outlier net difference',money(outs['net']))])
            st.caption('Empirical differences are not verified financial losses, invoice errors or recoverable savings.')
        with st.expander('Billing coverage & threshold sensitivity'):
            coverage=frame['billing_bucket'].value_counts().rename(index=BILLING).rename('Shipments').rename_axis('Billing classification').reset_index()
            st.dataframe(coverage,hide_index=True,use_container_width=True)
            st.markdown('**Global threshold sensitivity**')
            st.caption('Fixed predictions · not affected by page filters · not contractual tolerances')
            st.dataframe(sensitivity.drop(columns='analysis_limitation').rename(columns={'fixed_threshold_inr':'Threshold INR','predicted_n':'Predicted records','flagged_n':'Flagged records','flagged_pct':'Flagged %'}),hide_index=True,use_container_width=True)
        st.button('Review investigation queue →',key='billing_to_queue',on_click=go,args=(3,'Investigation queue'),type='primary')
    else:
        st.subheader('Investigation queue')
        st.caption('Shipment filters above also apply to this queue. One shipment can have multiple issues.')
        work=queue[queue['shipment_id'].isin(frame['shipment_id'])]
        with st.container(border=True):
            a,b,c=st.columns([1,1.7,1.7])
            with a: priorities=multi('Priority',[1,2,3],'queue_priority',format_func=lambda x:f'P{x}')
            with b: issues=multi('Issue type',sorted(work['issue'].unique()),'queue_issue')
            with c:
                st.session_state['queue_search']=st.session_state.get('queue_search',st.session_state.get('saved_queue_search',''))
                query=st.text_input('Record or shipment ID',key='queue_search',placeholder='e.g. SH0000043',on_change=save_widget,args=('queue_search',))
            st.button('Clear queue filters',key='queue_reset',on_click=reset_widgets,args=(['queue_priority','queue_issue','queue_search'],))
        work=search_queue(filter_rows(work,{'priority':priorities,'issue':issues}),query).sort_values('rank')
        metrics_row([('Issue entries',f'{len(work):,}'),('Distinct shipments',f"{work['shipment_id'].nunique():,}")])
        st.caption('Rank scores compare only within an issue type. Verified facts and human review are separate.')
        table_download(work.drop(columns=['analysis_limitation'],errors='ignore'),'investigation_filtered.csv','queue',
                       visible=['rank','priority','issue','record_id','shipment_id','verified_fact','human_review','charge_diff_inr','overdue_hours'])
        if not work.empty:
            with st.expander('Inspect one issue in detail'):
                chosen=st.number_input('Issue rank (from the table)',min_value=1,max_value=int(queue['rank'].max()),value=int(work.iloc[0]['rank']),step=1,key='inspect_rank')
                detail=work[work['rank'].eq(chosen)]
                if detail.empty: st.info('That rank is not in the current filtered queue.')
                else:
                    st.dataframe(detail.drop(columns='analysis_limitation',errors='ignore').fillna('').astype(str).T.rename(columns={detail.index[0]:'Value'}),use_container_width=True)
        st.caption('CSV contains all supporting fields, including source row and both record identifiers. Raw notes are never shown.')

footer(PAGES.index(page))
