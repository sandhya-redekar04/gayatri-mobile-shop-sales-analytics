import pandas as pd
from db import get_db
from models.product_model import all_products

def operational_frame():
    rows=[]
    for o in get_db().orders.find({'status':{'$ne':'Cancelled'}}):
        for item in o.get('items',[]):
            qty=float(item.get('quantity',0)); price=float(item.get('price',0)); cost=float(item.get('cost',0))
            rows.append({'Order_ID':o.get('order_number',''),'Order_Date':o.get('created_at'),'Customer_ID':str(o.get('user_id','')),'Customer_Name':o.get('customer_name',''),'City':o.get('city',''),'Product_Name':item.get('name',''),'Category':item.get('category',''),'Brand':item.get('brand',''),'Quantity':qty,'Unit_Price':price,'Cost_Price':cost,'Sales_Amount':round(qty*price,2),'Profit':round(qty*(price-cost),2) if o.get('status')=='Delivered' else 0,'Payment_Method':o.get('payment_method',''),'Order_Status':o.get('status','')})
    return pd.DataFrame(rows)
def dataset_frame():
    from pathlib import Path
    from config import Config
    folder=Path(Config.UPLOAD_FOLDER)
    files=sorted(folder.glob('*_clean.csv'),key=lambda f:f.stat().st_mtime,reverse=True)
    if not files:return pd.DataFrame()
    try:return pd.read_csv(files[0],low_memory=False)
    except (OSError,ValueError,pd.errors.ParserError):return pd.DataFrame()
def source_frame(source='orders'):
    return dataset_frame() if source=='dataset' else operational_frame()
def filtered_frame(source='orders',filters=None):
    df=source_frame(source)
    if df.empty:return df
    f=filters or {}
    for key,col in [('category','Category'),('product','Product_Name'),('city','City'),('payment','Payment_Method'),('status','Order_Status')]:
        if f.get(key) and col in df:df=df[df[col].astype(str).str.casefold()==str(f[key]).casefold()]
    if 'Order_Date' in df:
        dates=pd.to_datetime(df['Order_Date'],errors='coerce',utc=True)
        if f.get('start'):df=df[dates>=pd.Timestamp(f['start'],tz='UTC')];dates=dates.loc[df.index]
        if f.get('end'):df=df[dates<pd.Timestamp(f['end'],tz='UTC')+pd.Timedelta(days=1)]
    return df
def calculate_kpis(df):
    if df.empty:return dict(revenue=0,profit=0,orders=0,customers=0,quantity=0,aov=0,margin=0)
    def total(c):return round(float(pd.to_numeric(df[c],errors='coerce').fillna(0).sum()),2) if c in df else 0
    revenue=total('Sales_Amount');profit=total('Profit');orders=df['Order_ID'].nunique() if 'Order_ID' in df else len(df)
    customers=df['Customer_ID'].nunique() if 'Customer_ID' in df else 0
    return dict(revenue=revenue,profit=profit,orders=int(orders),customers=int(customers),quantity=total('Quantity'),aov=round(revenue/orders,2) if orders else 0,margin=round(profit/revenue*100,2) if revenue else 0)
def group(df,column,value='Sales_Amount',limit=None):
    if df.empty or column not in df or value not in df:return {'labels':[],'values':[]}
    tmp=df.copy();tmp[value]=pd.to_numeric(tmp[value],errors='coerce').fillna(0)
    s=tmp.groupby(column,dropna=False)[value].sum().sort_values(ascending=False)
    if limit:s=s.head(limit)
    return {'labels':[str(x) for x in s.index.tolist()],'values':[round(float(x),2) for x in s.tolist()]}
def monthly_sales(df):
    if df.empty or 'Order_Date' not in df:return {'labels':[],'values':[]}
    a=df.copy();a['Month']=pd.to_datetime(a['Order_Date'],errors='coerce').dt.strftime('%Y-%m');return group(a.dropna(subset=['Month']),'Month')
def daily_sales(df):
    if df.empty or 'Order_Date' not in df:return {'labels':[],'values':[]}
    a=df.copy();a['Day']=pd.to_datetime(a['Order_Date'],errors='coerce').dt.strftime('%Y-%m-%d');return group(a.dropna(subset=['Day']),'Day')
def yearly_sales(df):
    if df.empty or 'Order_Date' not in df:return {'labels':[],'values':[]}
    a=df.copy();a['Year']=pd.to_datetime(a['Order_Date'],errors='coerce').dt.strftime('%Y');return group(a.dropna(subset=['Year']),'Year')
def category_sales(df):return group(df,'Category')
def product_sales(df):return group(df,'Product_Name')
def top_products(df):return group(df,'Product_Name',limit=10)
def customer_analysis(df):return group(df,'Customer_Name',limit=10)
def city_analysis(df):return group(df,'City',limit=10)
def payment_analysis(df):return group(df,'Payment_Method')
def order_status_analysis(df):return group(df,'Order_Status')
def profit_analysis(df):return group(df,'Category','Profit')
def inventory_analysis():
    rows=all_products();return {'stock_value':round(sum(p.get('cost',0)*p.get('stock',0) for p in rows),2),'low_stock':sum(0<p.get('stock',0)<=p.get('threshold',5) for p in rows),'out_of_stock':sum(p.get('stock',0)==0 for p in rows)}
def full_analytics(source='orders',filters=None):
    df=filtered_frame(source,filters)
    return dict(kpis=calculate_kpis(df),monthly=monthly_sales(df),daily=daily_sales(df),yearly=yearly_sales(df),categories=category_sales(df),products=top_products(df),bottom_products={'labels':product_sales(df)['labels'][-10:],'values':product_sales(df)['values'][-10:]},cities=city_analysis(df),payments=payment_analysis(df),statuses=order_status_analysis(df),profits=profit_analysis(df),customers=customer_analysis(df),inventory=inventory_analysis(),count=len(df))
