"""Transparent descriptive Revenue Opportunity Framework and Power BI mart."""
from pathlib import Path
import sqlite3, pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def pct(s): return s.rank(pct=True)
def main():
 with sqlite3.connect(ROOT/'data'/'olist.db') as c:
  q="""SELECT i.product_category_name_english category, m.customer_state, COUNT(DISTINCT m.order_id) orders,
 SUM(i.price+i.freight_value) gmv, AVG(m.order_total_value) aov, AVG(m.review_score) review_score,
 AVG(CASE WHEN m.is_late=1 THEN 1.0 ELSE 0 END) late_rate, SUM(i.freight_value)*1.0/SUM(i.price+i.freight_value) freight_burden
 FROM order_items_full i JOIN master_orders m USING(order_id) WHERE m.order_status='delivered' GROUP BY 1,2"""
  x=pd.read_sql_query(q,c)
 x['opportunity_score']=100*(.30*pct(x.gmv)+.20*pct(x.orders)+.15*pct(x.aov)+.15*pct(x.review_score)+.10*(1-pct(x.late_rate))+.10*(1-pct(x.freight_burden)))
 x['opportunity_type']=pd.cut(x.opportunity_score,[0,40,65,100],labels=['Monitor','Develop','Prioritize'])
 out=ROOT/'outputs'; (out/'tables').mkdir(parents=True,exist_ok=True); x.to_csv(out/'tables'/'revenue_opportunities.csv',index=False)
 # Scenario simulations are arithmetic assumptions, not causal predictions.
 baseline=x.gmv.sum(); scenarios=pd.DataFrame({'scenario':['AOV +5%','AOV +10%','Order volume +5%','Freight burden reduction 10%'], 'projected_gmv':[baseline*1.05,baseline*1.10,baseline*1.05,baseline], 'incremental_gmv':[baseline*.05,baseline*.10,baseline*.05,0], 'assumption':['All else equal']*4}); scenarios.to_csv(out/'tables'/'scenario_analysis.csv',index=False)
 pb=ROOT/'powerbi'; pb.mkdir(exist_ok=True)
 with sqlite3.connect(ROOT/'data'/'olist.db') as c:
  for table,q in {'fact_orders':"SELECT order_id,customer_id,order_purchase_timestamp,order_status,order_total_value,items_price_total,freight_value_total,review_score,is_late FROM master_orders",'fact_order_items':"SELECT order_id,order_item_id,product_id,seller_id,price,freight_value FROM order_items",'dim_customer':"SELECT customer_id,customer_unique_id,customer_city,customer_state FROM customers",'dim_product':"SELECT product_id,product_category_name_english FROM products",'dim_seller':"SELECT seller_id,seller_city,seller_state FROM sellers"}.items(): pd.read_sql_query(q,c).to_csv(pb/f'{table}.csv',index=False)
 pd.read_csv(out/'tables'/'revenue_opportunities.csv').to_csv(pb/'fact_revenue_opportunities.csv',index=False); scenarios.to_csv(pb/'fact_scenarios.csv',index=False)
 if (out/'customer_segments.csv').exists(): pd.read_csv(out/'customer_segments.csv').to_csv(pb/'fact_customer_segments.csv',index=False)
 # Power BI needs backtest and future rows in one table so a single chart can show actual vs forecast.
 parts=[(out/'forecasts'/'holdout_backtest.csv','Backtest'),(out/'forecasts'/'future_28_day_forecast.csv','Future')]
 frames=[pd.read_csv(p).assign(period_type=label) for p,label in parts if p.exists()]
 if frames: pd.concat(frames,ignore_index=True).to_csv(pb/'fact_forecasts.csv',index=False)
 # Tableau has no DAX CALENDAR() equivalent, so the shared date dimension ships as a file.
 # Range covers order history (2016-09-04 to 2018-10-17) and the forecast horizon, in whole years.
 d=pd.DataFrame({'date':pd.date_range('2016-09-01','2018-12-31',freq='D')})
 d['year']=d.date.dt.year; d['month_number']=d.date.dt.month; d['month_name']=d.date.dt.strftime('%b')
 d['year_month']=d.date.dt.strftime('%Y-%m'); d['quarter']='Q'+d.date.dt.quarter.astype(str)
 d['day_of_week']=d.date.dt.strftime('%a'); d['day_of_week_number']=d.date.dt.dayofweek+1
 d['date']=d.date.dt.strftime('%Y-%m-%d'); d.to_csv(pb/'dim_date.csv',index=False)
 print(x.sort_values('opportunity_score',ascending=False).head(10)[['category','customer_state','opportunity_score']])
if __name__=='__main__': main()
