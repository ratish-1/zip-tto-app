import streamlit as st
import pandas as pd
import numpy as np
import os,json,urllib.request
st.set_page_config(page_title='Zippto | Night Owl',layout='wide')
st.markdown("""<style>
.stApp{background:#f4f7fb;color:#14243f}
[data-testid=stSidebar]{background:#e7eef7}
[data-testid=stMainBlockContainer]{padding-top:3.5rem}
[data-testid=stMetric]{background:white;border-radius:14px;padding:14px 20px;border:1px solid #dce5ef}
[data-testid=stMetricValue]{font-weight:650;color:#125e61}
h1,h3{letter-spacing:-.04em}
[data-testid=stHeader]{background:transparent}
@media(prefers-color-scheme:dark){.stApp,[data-testid=stSidebar],[data-testid=stMetric]{background:#16253b;color:white}[data-testid=stMetricValue]{color:#74dccc}}
</style>""",unsafe_allow_html=True)
st.markdown('**ZIPPTO   /   OPERATIONS**    ·    28 SEP – 22 NOV 2026    ·    IST')
st.title('Night Owl · Delivery performance')
st.caption('Eight weeks since launch  ·  All amounts in INR  ·  Night runs from midnight until 04:00, exclusive.')
@st.cache_data
def load():
 return [pd.read_parquet('results/'+n+'.parquet') for n in ['cells','profiles']]
x,b=load()
st.sidebar.title('Zippto')
st.sidebar.caption('NIGHT OWL  /  FILTERS')
for k,label in [('city','City'),('experiment_group','Experiment group'),('band','Hour band'),('wk','Launch week')]:
 opts=sorted(x[k].unique().tolist())
 sel=st.sidebar.multiselect(label,opts,default=['Night'] if k=='band' else [])
 if sel:
  x=x[x[k].isin(sel)]
  if k in b:b=b[b[k].isin(sel)]
st.sidebar.caption('Empty selection includes all options. Week 1 begins 28 September.')
if x.empty:st.warning('No deliveries match these filters.');st.stop()
codes=set(x.wk+8*(x.band=='Night'))
counts=b.pattern_list.map(lambda z:sum(i in codes for i in z))
repeat=100*b.buyers[counts>=2].sum()/b.buyers[counts>=1].sum()
n=x.n.sum()
metrics={'Orders':f'{n:,}','GMV':f'₹{x.gmv.sum():,.0f}','AOV':f'₹{x.gmv.sum()/n:,.2f}','Margin / order':f'₹{x.cm.sum()/n:,.2f}','Repeat':f'{repeat:.2f}%','On time':f'{100*x.timely.sum()/n:.2f}%'}
for i,(key,val) in enumerate(metrics.items()):
 if i%3==0:cols=st.columns(3)
 cols[i%3].metric(key,val)
st.caption('Repeat measures buyers with at least two deliveries in the selection. Store costs use the original store-night volume before filtering.')
def summary(key):
 g=x.groupby(key)[['n','gmv','cm','timely']].sum()
 return pd.DataFrame({'Orders':g.n,'GMV':g.gmv,'AOV':g.gmv/g.n,'CM/order':g.cm/g.n,'On time %':100*g.timely/g.n}).round(2)
a,c=st.columns(2)
a.subheader('Weekly orders')
a.line_chart(x.pivot_table(index='wk',columns='experiment_group',values='n',aggfunc='sum'),color=None)
c.subheader('Contribution per order · ₹')
c.bar_chart(summary('city')['CM/order'],color='#00867D')
st.subheader('Drill down')
level=st.radio('Group by',['city','store_id','hr','wk','experiment_group'],horizontal=True)
table=summary(level)
st.dataframe(table,use_container_width=True)
st.download_button('Download this view',table.to_csv(),'selection.csv')
with st.expander('Experiment · full sample, independent of filters'):
 st.write('Free delivery lifted orders per assigned user by 14.85%. Week 8 showed no detectable difference. Variable contribution excludes fixed store costs.')
 st.dataframe(pd.read_csv('results/experiment.csv'),hide_index=True)
st.subheader('Ask the data')
st.caption('Local lookup works without a key. With OPENAI_API_KEY, the question and displayed aggregates are sent to OpenAI. Do not enter personal information.')
q=st.chat_input('Try “Which city has the lowest margin?”')
if q:
 context=str(metrics)+summary('city').to_string()+summary('wk').to_string()
 key=os.getenv('OPENAI_API_KEY')
 answer=None
 if key:
  try:
   req=urllib.request.Request('https://api.openai.com/v1/responses',headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},data=json.dumps(dict(model='gpt-4.1-mini',store=False,instructions='Answer only from these filtered Zippto figures. Say when unknown. INR. '+context,input=q[:500],max_output_tokens=250)).encode())
   with urllib.request.urlopen(req,timeout=12) as r:answer=next(z['text'] for m in json.load(r)['output'] for z in m.get('content',[]) if z['type']=='output_text')
  except Exception:st.info('AI unavailable. Showing local results.')
 with st.chat_message('assistant'):
  if answer:st.write(answer)
  elif 'city' in q.lower() or 'cities' in q.lower():st.table(summary('city').sort_values('CM/order'))
  elif 'week' in q.lower():st.table(summary('wk'))
  else:st.write('Current selection · '+' · '.join(k+' '+v for k,v in metrics.items()))
with st.expander('Four-week demand forecast · all cities'):
 st.write('Assuming the same coverage and waiver mix, forecast 14,152 deliveries over four weeks. Last-week demand had the smallest one-step mean absolute error across weeks 5–8 among one- to four-week averages. Only four validation weeks are available. Policy changes or holidays could invalidate this baseline.')
 st.table(pd.read_csv('results/forecast.csv'))
