from io import BytesIO
import pandas as pd
from reportlab.lib.pagesizes import A4,landscape
from reportlab.pdfgen.canvas import Canvas
from services.analytics_service import filtered_frame
from db import get_db

def report_data(kind,source='orders',filters=None):
    if kind=='inventory':
        return pd.DataFrame([{'SKU':p.get('sku'),'Name':p.get('name'),'Stock':p.get('stock',0),'Cost':p.get('cost',0),'Stock_Value':round(p.get('stock',0)*p.get('cost',0),2)} for p in get_db().products.find()])
    if kind=='low_stock':
        a=report_data('inventory');return a[a['Stock']<=5] if not a.empty else a
    df=filtered_frame(source,filters)
    if df.empty:return df
    groupcols={'product':['Product_Name'],'category':['Category'],'customer':['Customer_Name'],'payment':['Payment_Method'],'monthly':['Order_Date']}
    if kind=='monthly':
        df=df.copy();df['Month']=pd.to_datetime(df['Order_Date'],errors='coerce').dt.strftime('%Y-%m');groupcols['monthly']=['Month']
    if kind in groupcols:
        by=[c for c in groupcols[kind] if c in df]
        if by:return df.groupby(by,as_index=False).agg(**{c:(c,'sum') for c in ['Sales_Amount','Profit','Quantity'] if c in df})
    if kind=='orders':
        return df[[c for c in ['Order_ID','Order_Date','Customer_Name','City','Sales_Amount','Payment_Method','Order_Status'] if c in df]]
    if kind=='profit':return df[[c for c in ['Order_ID','Product_Name','Profit','Sales_Amount'] if c in df]]
    if kind=='revenue':return df[[c for c in ['Order_Date','Order_ID','Sales_Amount'] if c in df]]
    return df

def export_report(df,format,kind):
    buf=BytesIO()
    if format=='csv':
        return df.to_csv(index=False).encode('utf-8-sig'),'text/csv'
    if format=='xlsx':
        with pd.ExcelWriter(buf,engine='openpyxl') as w:df.to_excel(w,index=False,sheet_name='Report')
        return buf.getvalue(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    if format=='pdf':
        c=Canvas(buf,pagesize=landscape(A4));width,height=landscape(A4)
        c.setFont('Helvetica-Bold',15);c.drawString(35,height-35,'Gayatri Mobile Shop - '+kind.replace('_',' ').title()+' Report')
        y=height-65;c.setFont('Helvetica',8)
        cols=list(df.columns)[:7]
        def head(y):
            c.setFont('Helvetica-Bold',8)
            for i,col in enumerate(cols):c.drawString(35+i*110,y,str(col)[:17])
            return y-17
        y=head(y);c.setFont('Helvetica',8)
        for row in df.head(1500).itertuples(index=False,name=None):
            if y<35:c.showPage();y=height-35;y=head(y);c.setFont('Helvetica',8)
            for i,v in enumerate(row[:7]):c.drawString(35+i*110,y,str(v)[:19])
            y-=14
        c.save();return buf.getvalue(),'application/pdf'
    raise ValueError('Invalid report format')
