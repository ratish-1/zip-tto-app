from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
import pandas as pd
c=Canvas('Night-Owl.pdf',pagesize=(595,842))
c.setTitle('Zippto | Night Owl decision and evidence')
ink='#172945';teal='#00776C';red='#B04330'
def text(x,y,s,size=11,color=ink,bold=False):
 c.setFillColor(color);c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,s)
def page(i,title,tag):
 global y
 if i>1:c.showPage()
 text(40,798,'ZIP PTO    /    NIGHT OWL'.replace('ZIP PTO','ZIPPTO'),10,teal,True)
 text(407,798,tag,10,teal,True)
 text(40,750,title,24,ink,True)
 text(40,29,'ZIP PTO'.replace('ZIP PTO','ZIPPTO')+'    /    Dataset v1.1     +     INR     +     IST     /     28 Sep - 22 Nov 2026 unless noted',9)
 text(530,29,str(i)+' / 7',9)
 y=716
def h(s):
 global y
 text(40,y,s,14,teal,True);y-=21
def p(s):
 global y
 for line in simpleSplit(s,'Helvetica',11,510):
  text(40,y,line);y-=15
 y-=12
def table(headers,rows,widths,size=10):
 global y
 for j,row in enumerate([headers]+rows):
  c.setFillColor(ink if not j else ('#EDF5F4' if j%2 else '#F7F9FC'));c.rect(40,y-6,515,21,fill=1,stroke=0)
  x=46
  for z,w in zip(row,widths):
   val=str(z)
   assert c.stringWidth(val,'Helvetica-Bold',size)<w-3,(val,w)
   text(x,y,val,size,'white' if not j else ink,j==0);x+=w
  y-=21
 y-=14
def check():
 print('remaining',y);assert y>32
page(1,'End the blanket waiver. Test fewer stores.','01   /   CFO MEMO')
p('Keep paid night delivery in Bengaluru and Mumbai during a controlled trial. Test a smaller overnight footprint in Hyderabad and Gurugram before renewing shifts. Defer expansion until a paid pilot covers avoidable operating costs and protects daytime contribution.')
h('1    Night sales leave a shortfall of INR 631,513')
p('The 29,343 night orders generated INR 48.71 each before store costs. Each absorbed INR 70.23 of overnight staffing and operations. Day orders earned INR 97.17 each. All four cities lost money at night, with Bengaluru closest to break-even.')
table(['City','Night orders','CM / order','Contribution'],[['Bengaluru','10,070','-1.77','-17,816'],['Mumbai','8,973','-9.41','-84,422'],['Gurugram','5,239','-50.65','-265,380'],['Hyderabad','5,061','-52.14','-263,896']],[160,118,110,127])
h('2    The waiver bought frequency at a cost')
p('Random assignment raised night orders per user by 14.85%. Night contribution before fixed costs fell by INR 12.48 per assigned user (95% CI -14.16 to -10.80). Even including daytime orders, the estimated change was -7.47 per user (-13.77 to -1.16).')
h('3    Repeat buying is real. The extra lift faded.')
p('Of 8,968 night buyers, 85.72% ordered again at night. The waiver added 2.90 orders per 100 assigned users in week one and virtually none in week eight. The data cannot establish that opening at night caused a lasting habit.')
h('Decision gate and risks')
p('At current mix, break-even needs 47.2 deliveries per store-night versus 32.7 observed. Randomize matched service zones to current or reduced coverage. Measure total contribution including avoidable shifts, late deliveries and refunds. Keep rider safety and service coverage as guardrails. Closing a store saves money only if the shift cost actually disappears.')
check()
page(2,'How the order ledger was rebuilt','02   /   DATA QUALITY')
h('One order can appear in two different formats')
p('Use order_id before stripping any refund suffix. An exact row comparison found only 1,133 duplicates. Another 2,569 duplicate records differed in representation. Normalizing timestamp and city yielded 336,547 distinct keys with consistent core transaction values.')
table(['Operation','Before','Affected','Remaining'],[['Normalize timestamps and cities','340,249','See below','340,249'],['Retain one record per ID','340,249','3,702','336,547'],['Remove tests','336,547','900','335,647'],['Remove remaining cancellations','335,647','8,661','326,986'],['Link separate refund records','326,986','10,005','316,981'],['Restrict to launch onward','316,981','143,255','173,726']],[249,86,90,90])
h('Time, location and testing')
p('Convert 102,224 raw Z timestamps by adding 330 minutes. Keep local timestamps unchanged. This changes the day/night classification of 17,710 raw rows. Use [00:00, 04:00) IST and local placement date, including 28 September. The full window runs from 3 August to 22 November.')
p('Use the store dimension for city. This corrects 102,359 raw spellings, including BLR, Bombay, Gurgaon, Hyd, case and trailing spaces. Of 917 raw test flags, 900 survived deduplication, including 30 cancelled and 870 delivered tests.')
h('Refunds and the cost convention')
p('Join each negative -R row to its delivered parent. All 10,005 matched. Attribute the positive refund amount to the original placement time. Subtract it for net GMV and use it as the refund-rate numerator. The supplied revenue formula uses gross GMV less discounts, so refunds are excluded from that formula. A cash forecast should revisit refund recovery.')
h('Reconciliation')
p('144,383 day plus 29,343 night orders equal 173,726. The store calendar spans 16 enabled stores and 56 nights. An anti-join found zero empty store-nights. The full charge was INR 2,060,800. The SQL retains idle costs in the aggregate even if a store has no deliveries.')
check()
page(3,'What each delivery earns','03   /   ECONOMICS')
h('Contribution bridge per delivered order')
table(['INR','Night','Day'],[['GMV','475.08','575.30'],['Less discount','10.84','11.73'],['Delivery fee collected','11.58','15.00'],['Revenue = 22% x (GMV - discount) + fee','113.71','138.99'],['Less rider','58.00','34.81'],['Less packaging','7.00','7.00'],['Less store charge','70.23','0.00'],['Contribution','-21.52','97.17']],[320,95,100])
h('Contribution per order by local placement hour')
e=pd.read_csv('results/economics.csv')
g=e.pivot(index='city',columns='hour_band',values='per_order')
table(['City']+list(g.columns),[[k]+[f'{v:.2f}' for v in row] for k,row in g.iterrows()],[155,90,90,90,90])
p('Hours are left-inclusive. Rider charges are INR 58 from midnight, 42 from 04:00, 34 from 06:00 and 42 from 22:00. Split INR 2,300 equally across each enabled store-night’s delivered orders. The complete bridge by city and band is in results/economics.csv.')
h('Could paid delivery alone fix the deficit?')
p('At the control rate of INR 40.30 variable night contribution per assigned user, 42,000 paid users would generate about INR 1.69 million against INR 2.06 million in fixed costs. That leaves roughly INR 368,000 uncovered. This scenario assumes unchanged capacity and no market spillovers.')
h('Four-week planning baseline')
p('Forecast 3,538 night orders each week from 23 November through 20 December, or 14,152 total if coverage and waiver mix hold. The last week beat 2-4 week moving averages on rolling one-step error over weeks 5-8 (MAE 55 orders). Four checks cannot establish seasonal accuracy.')
h('Daytime demand')
p('Night buyers averaged 3.439 daytime orders versus 3.437 among other assigned users. This comparison is observational. Randomized waiver exposure changed day orders by +0.033 per user (95% CI -0.026 to +0.091), providing little evidence of daytime spillover.')
check()
page(4,'Did free delivery build a habit?','04   /   EXPERIMENT')
p('Use all 20,902 control and 21,098 waiver assignments, including zero orders. A two-sided 50:50 binomial check gives p=0.341. City mix gives p=0.492 by chi-square. Pre-launch orders averaged 3.414 vs 3.408 (p=0.826). Night fees were INR 25 in control and zero in treatment.')
h('Free minus control, eight weeks')
r=pd.read_csv('results/experiment.csv').set_index('metric')
def row(k,label):
 z=r.loc[k]
 return [label,f'{z.control:.3f}',f'{z.free:.3f}',f'{z.delta:+.3f}',f'{z.lo:.3f} to {z.hi:.3f}',('<0.001' if z.p<.001 else f'{z.p:.3f}')]
table(['Metric','Control','Free','Change','95% interval','p'],[row(k,v) for k,v in [('conversion','Buyer % (pp)'),('freq','Orders / user'),('orders/buyer','Orders / buyer'),('AOV','GMV / order'),('variable','Variable CM / user'),('allocated','Full CM / user'),('CM/order','Full CM / order'),('all_variable','24h variable CM / user')]], [128,62,62,65,140,58],9)
h('Weekly incremental night orders per 100 assigned users')
for i in range(1,9):
 z=r.loc['w'+str(i)]
 text(42,y,'W'+str(i),9)
 c.setFillColor(teal);c.rect(90,y-1,max(.4,z.delta*10000),9,fill=1,stroke=0)
 text(400,y,f'{100*z.delta:+.2f}   [{100*z.lo:.2f}, {100*z.hi:.2f}]',9)
 y-=16
y-=9
p('Weeks 5-8 minus weeks 1-4 reduced the treatment effect by 0.0477 orders per user (95% CI -0.0637 to -0.0317, p<0.001). This paired contrast supports fading lift. Habit after waiver removal remains unobserved.')
p('Two-sided normal tests use independent assigned users and user-level delta-method errors for ratios. Weekly tests are exploratory, without multiplicity adjustment. Buyer frequency and AOV reflect changing composition. Shared fixed allocations couple users, so full-margin intervals are approximate. Use variable margin for the waiver decision. Congestion could affect both arms.')
check()
page(5,'Answer key and verification','05   /   APPENDIX')
p('Each executable query appears beside its result in results/answers.csv. Run model.sql first in DuckDB. Money is in INR. Percentages use unrounded underlying totals.')
table(['Question','Answer'],[['01   Delivered, all weeks','316,981'],['02   Net GMV, descending','1   Bengaluru 32,123,771.74'],['','2   Mumbai 29,164,027.49'],['','3   Gurugram 17,017,372.66'],['','4   Hyderabad 16,815,852.52'],['03   Night share','16.8904%'],['04   Gross AOV','Night 475.08   /   Day 575.30'],['05   Within promised time','Night 80.31%   /   Day 66.58%'],['06   Contribution per order','Night -21.52   /   Day +97.17'],['07   Lowest night margin per order','Hyderabad -52.14'],['08   Night repeat','7,687 / 8,968 = 85.72%'],['09   Refunded share of gross GMV','Night 2.719%   /   Day 1.810%'],['10   Duplicate rows removed','3,702'],['11   UTC rows before cleaning','102,224'],['12   Night orders per assigned user','Free 0.746706   /   Control 0.650129   /   +14.855%']],[245,270],9)
h('AI judgment and checks')
p('AI helped draft SQL, build the dashboard and write the experiment calculations. Its initial generic margin model subtracted refunds from sales and treated the balance as revenue. That would overstate the goods contribution. Reading cost_sheet.json corrected the calculation to 22% of discounted GMV plus delivery fees.')
p('A separate pandas pass reproduced the launch count, night count and repeat numerator. The dashboard test checked the default totals and Hyderabad after filtering. The full store charge reconciles to 896 x INR 2,300. Rate lift uses unrounded order counts divided by assignments.')
h('What to test next')
p('Hold out comparable zones from night operation, monitor substitution across hours, and follow both groups after incentives stop. Only the fee was randomized here. None of the four cities supplies a contemporaneous no-launch control.')
check()
page(6,'How to test the recommendation','06   /   SCENARIOS')
h('What fee would cover the current shift cost?')
p('The average night fee collected was INR 11.58. At the observed 29,343 deliveries, the simulator puts break-even at INR 33.10 per order. This exceeds the INR 25 control fee. Any price increase could also reduce volume.')
g=pd.read_parquet('results/cells.parquet')
g=g[g.band=='Night']
n=g.n.sum()
unit=(g.cm.sum()+g.fixed.sum()-g.fees.sum())/n
def simulate(fee,growth):
    vol=round(n*(1+growth))
    cm=vol*(unit+fee)-g.fixed.sum()
    return [f'{fee:.2f}',f'{growth:+.0%}',f'{vol:,}',f'{cm:,.0f}',f'{cm/vol:,.2f}']
table(['Fee (INR)','Volume change','Orders','Total CM','CM / order'],[simulate(f,v) for f,v in [(g.fees.sum()/n,0),(25,0),(35,0),(35,-.10)]],[90,115,100,105,105])
p('These scenarios hold discounts, basket size and unit costs constant. Each city still runs four night stores for 56 nights. The chart in Simulator shows how the result changes with the fee. No causal price elasticity estimate enters this calculation.')
h('How much demand should operations plan for?')
p('The rolling forecast compares one to four weeks of history. A one-week window gave the lowest mean absolute error on weeks 5 to 8. The ranges below use 1.96 times that model’s validation RMSE scaled by the square root of the forecast horizon.')
import numpy as np
weekly=g.groupby('wk').n.sum().to_numpy()
err=np.sqrt(np.mean((weekly[4:]-weekly[3:-1])**2))
table(['Week starting','Orders','Lower estimate','Upper estimate'],[[d,'3,538',f'{3538-1.96*err*np.sqrt(j):,.0f}',f'{3538+1.96*err*np.sqrt(j):,.0f}'] for j,d in enumerate(['23 Nov 2026','30 Nov 2026','7 Dec 2026','14 Dec 2026'],1)],[145,95,140,135])
p('Four validation weeks cannot establish reliable coverage. The forecast assumes unchanged operating hours and fee mix. Refit after changing either policy.')
check()
page(7,'Evidence and reproducibility','07   /   VALIDATION')
h('The SQL audit')
p('DuckDB reads the source CSVs. The model.sql script converts time zones, removes duplicates, links refunds and allocates each night shift. The answers.sql script contains the 12 queries. The Reports page pairs each query with its result.')
p('An independent pandas calculation used the last copy of each ID and charged full store costs by city. It reproduced all 12 SQL answers and the published answer table. This cross-check verifies the implementation against the supplied data. The official judging key was unavailable.')
h('How to read the dashboard')
p('Overview starts with night orders. Use the hourly graph to locate busy periods, then drill down by store. The city heatmap reports margin per order. A red cell indicates a loss. Reset filters to restore all cities and weeks with the night window selected.')
p('Customers groups buyers by first observed night purchase. Repeat includes a second order in the same week. Retention measures the share of each cohort that returns in a later week. The experiment compares all assigned users, including people who never ordered.')
h('Where the assistant can make mistakes')
p('Ask Zippto computes reference answers from the pilot data. A trial with unconstrained SmolLM2 produced an incorrect fee calculation. The service now limits the model to approved suggestions and performs the arithmetic in Python. The reference remains available if the model times out.')
p('Customer support provides general guidance only. It cannot access private accounts, locate riders or process refunds. Avoid entering personal information.')
h('Open the supporting material')
for name,url in [('Interactive dashboard','https://zippto-night-owl-null.onrender.com'),('SQL queries','https://github.com/ratish-1/zip-tto-app/blob/main/answers.sql'),('Audit results','https://github.com/ratish-1/zip-tto-app/blob/main/results/audit.csv'),('Walkthrough and questions','https://github.com/ratish-1/zip-tto-app/blob/main/docs/walkthrough.md')]:
 text(40,y,name,11,teal,True);c.linkURL(url,(40,y-4,255,y+12));y-=20
check()
c.save()
