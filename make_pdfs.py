import re
import pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, duckdb, pathlib
from reportlab.lib.pagesizes import A4
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
base='/usr/share/fonts/truetype/dejavu/'  # change if DejaVu fonts are elsewhere
pdfmetrics.registerFont(TTFont('D',base+'DejaVuSans.ttf')); pdfmetrics.registerFont(TTFont('DB',base+'DejaVuSans-Bold.ttf'))
for b,i,n in [(0,0,'D'),(1,0,'DB'),(0,1,'D'),(1,1,'DB')]: addMapping('D',b,i,n)
S=getSampleStyleSheet()
for s in S.byName.values():
    if hasattr(s,'fontName'): s.fontName='DB' if s.name.startswith(('Head','Title')) else 'D'
S['BodyText'].fontSize=10.5; S['BodyText'].leading=14
P=lambda t,s='BodyText':Paragraph(t,S[s])
def T(rows,w=None):
    t=Table([[Paragraph(str(c),S['BodyText']) for c in r] for r in rows],colWidths=w,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eaf0')),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
def doc(path,story): SimpleDocTemplate(path,pagesize=A4,leftMargin=45,rightMargin=45,topMargin=38,bottomMargin=38).build(story)

memo=[P('To the CFO: should Zippto keep delivering at night?','Heading1'),
P('<b>Decision: keep nights only where they can pay, and stop free delivery now.</b> Charge ₹25 for night delivery in Bengaluru and Mumbai and review after 8 weeks. In Gurugram and Hyderabad, test night delivery from fewer stores for 4 weeks, and close nights there if that fails. Do not expand.'),
P('Evidence','Heading2'),
P('<b>1. Night orders lose money today.</b> Each loses ₹21.52, while a day order earns ₹97.17. Over 8 weeks nights lost ₹6.3 lakh (about ₹41 lakh a year at this run rate), or ₹10.1 lakh if refunds are deducted.'),
P('<b>2. Free delivery does not buy a lasting habit.</b> It raised night orders per user 14.9% (95% interval about 10% to 19%), but the weekly lift fell from 37% to about 0% by week 8. It did not bring in more night users or raise basket size. Margin per assigned user across all orders fell ₹7.47 (₹1.16 to ₹13.77).'),
P('<b>3. The city decides it.</b> Estimated margin per night order if everyone paid ₹25:'),
T([['City','Estimated night orders per store per night at ₹25','Needed to break even','Margin per order at ₹25'],['Bengaluru','43','37','+₹7.9'],['Mumbai','37','37','-₹0.7'],['Gurugram','21','38','-₹47.9'],['Hyderabad','22','36','-₹43.8']],[110,150,110,110]),
P('<b>Fewer stores could work in the last two cities.</b> At ₹25, one night store per city breaks even if it keeps about 45% of the night orders expected at ₹25 in Gurugram (42% in Hyderabad). Two stores need about 89% (84%). This is not yet tested.'),
P('Risks','Heading2'),
P('• <b>The ₹25 figures are estimates.</b> They assume all users order like the control group did. Some may react worse once nobody gets free delivery. Mumbai has no cushion.'),
P('• <b>We may lose loyal users.</b> 85.7% of night customers ordered at night more than once. We found no evidence that free night delivery lifts daytime orders, but we never tested removing nights altogether.'),
P('• <b>Fewer stores mean longer trips.</b> This may lose orders, raise rider cost, hurt on-time delivery or exceed one store\'s capacity. None of these is in the figures above.'),
P('• <b>Short history.</b> Eight weeks, with no view of seasons. Night refunds run higher (2.72% of GMV against 1.81%).'),
P('<b>Review trigger:</b> in 8 weeks, close night delivery in any city whose night stores still average below about 37 orders a night at ₹25 (check Gurugram and Hyderabad after 4 weeks).')]
doc('outputs/CFO_memo.pdf',list(memo))

def waterfall():
    b=pd.read_csv('outputs/margin_by_band.csv')
    b['net_gmv']=b.gmv-b.discount; b['commission']=0.22*b.net_gmv
    rows=[['Step']+[x[:5] for x in b.band]]
    rows.append(['Orders']+[f'{v:,}' for v in b.orders])
    for label,col in [('GMV','gmv'),('less discount','discount'),('GMV after discount','net_gmv'),('22% margin on goods','commission'),('plus delivery fee','delivery_fee'),('Net revenue','net_revenue'),('less rider','rider_cost'),('less packaging','packaging_cost'),('less night store','night_store_cost'),('Contribution margin','margin'),('Margin after refunds','margin_after_refund')]:
        rows.append([label]+[f'{v:,.2f}' for v in b[col]])
    return rows

w=pd.read_csv('outputs/experiment_weekly.csv')
plt.figure(figsize=(7,3)); x=range(1,len(w)+1)
plt.errorbar(x,w.lift_pct,yerr=[w.lift_pct-w.lift_ci_low,w.lift_ci_high-w.lift_pct],marker='o',capsize=3); plt.axhline(0,color='grey',lw=1)
plt.xlabel('Week since launch'); plt.ylabel('Lift in night orders/user (%)'); plt.tight_layout(); plt.savefig('outputs/weekly_lift.png',dpi=160); plt.close()
cb=pd.read_csv('outputs/margin_by_city_band.csv').pivot(index='city',columns='band',values='margin')
r=pd.read_csv('outputs/experiment_results.csv')
def fmt(v,m): return f'{v*100:.2f}%' if 'conversion' in m else f'{v:,.3f}' if 'orders' in m else f'{v:,.2f}'
exp=[['Metric (8 weeks)','Free','Control','Difference (95% CI)','p']]
for _,a in r.iterrows():
    k=100 if 'conversion' in a.metric else 1
    exp.append([a.metric,fmt(a.free,a.metric),fmt(a.control,a.metric),f'{a["diff"]*k:.3f} ({a.ci_low*k:.3f} to {a.ci_high*k:.3f})','<0.001' if a.p_value<.001 else f'{a.p_value:.3f}'])
ans=[['#','Question','Answer'],
['1','Delivered orders after cleaning','316,981'],['2','Net GMV since launch, ranked (₹)','Bengaluru 32,123,772; Mumbai 29,164,027; Gurugram 17,017,373; Hyderabad 16,815,853'],
['3','Night share of orders','16.89%'],['4','AOV night / day','₹475.08 / ₹575.30'],['5','On-time night / day','80.31% / 66.58%'],['6','Margin per order night / day','-₹21.52 / ₹97.17'],
['7','Most negative city per night order','Hyderabad (-₹52.14)'],['8','Night repeat rate','85.72%'],['9','Refund rate night / day','2.719% / 1.810%'],['10','Duplicate rows removed','3,702'],['11','Raw UTC rows','102,224'],
['12','Night orders per assigned user','Free 0.747, control 0.650, lift 14.85%']]
story=[P('Zippto Night Owl: are late-night orders making or losing money?','Title'),
P('<b>Losing.</b> Since launch a night order loses ₹21.52 and a day order earns ₹97.17. Free delivery makes the night loss worse, and its effect on order frequency fades. The CFO memo on page 1 gives the decision.'),
P('1. Data quality','Heading2'),
T([['Issue','Rows affected','Fix'],['UTC and IST mixed (legacy_pos ends in Z)','102,224','Add 5h30m to UTC rows'],['Duplicate rows (same order_id and status)','3,702','Keep one'],['City spellings (13 variants, including Bombay, Bangalore, blr, Gurgaon, hyd)','102,359 raw','Map to 4 names; checked against store city'],['Test orders (C_TEST_QA, ₹1 GMV)','917 raw','Remove'],['Refunds as negative rows (ID ends -R)','10,128 raw; 10,005 after dedup','Attach to original order; not counted as orders'],['Cancelled orders','8,793 raw','Excluded'],['Missing delivered minutes','18,921 raw','All on cancelled or refunded rows; no fix needed']],[240,110,165]),
P('Row counts: 340,249 raw → 336,547 after duplicates → 335,647 after test orders → 316,981 delivered orders.'),
P('2. Unit economics (since launch)','Heading2'),
P('Margin = 22% × (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost. Store cost covers 16 stores × 56 nights × ₹2,300, spread over night orders (no store-night was empty).'),
P('Average per order (₹), from GMV down to margin:'),
T(waterfall(),[118,77,77,77,77,77]),
Spacer(1,8),P('Margin per order (₹) by city and hour band:'),
T([['City']+[c[:5] for c in cb.columns]]+[[i]+[f'{v:.2f}' for v in row] for i,row in cb.iterrows()]),
P('Before store cost a night order earns ₹48.71 on average, so the problem is rider cost plus too few orders per store-night (33 against about 47 needed).'),
P('3. The 12 answers','Heading2'),P('The query for each answer is in the appendix.'),T(ans,[32,205,268]),
P('4. Experiment: free delivery against ₹25','Heading2'),
P('Randomisation: 21,098 free and 20,902 control (sample ratio p=0.34). City mix (p=0.49) and pre-launch orders, GMV and margin are balanced. Signup tenure differs by 3 days (p=0.009); adjusting for tenure and pre-launch orders leaves the lift at 14.9%.'),
T(exp,[165,55,55,180,55]),
P('Per night order, variable margin was ₹24.73 lower with free delivery (95% CI ₹23.59 to ₹25.87). "Per converted user" and AOV compare only those who ordered, so read them as descriptive. The last two margin rows include all orders; the final one also deducts refunds and allocated store cost.'),
Spacer(1,6),Image('outputs/weekly_lift.png',width=470,height=201),
P('Novelty effect: the lift trends down about 4.3 points a week (p=0.002).'),
P('5. Bonus','Heading2'),
P('<b>Do night users order more in the day?</b> No sign of it. Change in weekly day orders from before to after launch was about 0.007 lower for night users than for others (95% CI −0.014 to 0.001). This comparison is not randomised. The randomised comparison shows free delivery did not move day orders (p=0.28).'),
P('<b>4-week night forecast</b> (weekday pattern × last 2 weeks): about 3,550 orders a week (Bengaluru 1,198, Mumbai 1,110, Gurugram 640, Hyderabad 604). Backtest on the last 2 weeks: 3.3% average daily error. It assumes no change in price or coverage, and ignores holidays. Daily values: outputs/night_forecast_4w.csv.'),
P('<b>Ask the data.</b> A tab in the dashboard answers typed questions on the main measures by city, night or day and experiment group. It is keyword-based, not a language model, and refuses words it does not know.'),
P('6. Limits','Heading2'),
P('The experiment tests free delivery against ₹25, not night delivery against none. City figures at ₹25 are a scenario, not a test. Refund treatment follows the cost sheet, which leaves refunds out of net revenue.')]
story=memo+[PageBreak()]+story+[CondPageBreak(520),P('7. AI judgment','Heading2')]
rows=[]
def flush():
    if rows:
        w=[92,120,140,153] if len(rows[0])==4 else [180,185,140]
        story.extend([T(list(rows),w),Spacer(1,8)]); rows.clear()
for line in pathlib.Path('AI_JUDGMENT.md').read_text().split('\n')[1:]:
    if line.startswith('|'):
        if not line.startswith('|---'): rows.append([c.strip() for c in line.strip('|').split('|')])
    else:
        flush()
        if line.strip(): story.append(P(re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',line)))
flush()
code=S['Code']; code.fontName='D'; code.fontSize=7.5; code.leading=9.5
story+=[PageBreak(),P('Appendix: queries for the 12 answers','Heading2'),P('DuckDB SQL. The fact_orders and store_nights tables are built by sql/01_clean.sql.')]
for line in pathlib.Path('sql/02_questions.sql').read_text().replace('-- Q',chr(0)+'-- Q').split(chr(0))[1:]:
    story+=[KeepTogether(Preformatted(line.strip(),code,maxLineLength=105,newLineChars='')),Spacer(1,7)]
doc('outputs/report.pdf',story)
