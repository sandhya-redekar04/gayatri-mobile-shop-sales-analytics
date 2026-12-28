import pandas as pd
import numpy as np

NUMERIC=['Quantity','Unit_Price','Cost_Price','Discount','Sales_Amount','Profit','Age']
TEXT=['Customer_Name','Gender','City','State','Product_Name','Category','Brand','Payment_Method','Order_Status']
def clean_dataset(df):
    if df.empty:raise ValueError('Dataset is empty')
    before=len(df); cols=len(df.columns); nulls=int(df.isna().sum().sum())
    df=df.copy();df.columns=[str(c).strip() for c in df.columns]
    duplicates=int(df.duplicated().sum());df=df.drop_duplicates()
    for col in TEXT:
        if col in df:
            df[col]=df[col].astype('string').str.strip().str.replace(r'\s+',' ',regex=True).str.title()
            df[col]=df[col].replace({'':pd.NA,'Nan':pd.NA,'None':pd.NA})
            df[col]=df[col].fillna('Unknown')
    for col in NUMERIC:
        if col in df:
            df[col]=pd.to_numeric(df[col],errors='coerce')
    for col in ('Order_Date','Date'):
        if col in df:df[col]=pd.to_datetime(df[col],errors='coerce')
    invalid=pd.Series(False,index=df.index)
    for col in ('Quantity','Unit_Price','Cost_Price','Sales_Amount'):
        if col in df:invalid|=df[col].isna() | (df[col]<0)
    if 'Quantity' in df: invalid|=(df['Quantity']==0) | (df['Quantity']>1000)
    if 'Unit_Price' in df:invalid|=df['Unit_Price']>10000000
    if 'Order_Date' in df:invalid|=df['Order_Date'].isna()
    invalid_count=int(invalid.sum());df=df.loc[~invalid].copy()
    for col in NUMERIC:
        if col in df:df[col]=df[col].fillna(0)
    if 'Discount' in df:df['Discount']=df['Discount'].clip(lower=0)
    if {'Quantity','Unit_Price'}.issubset(df):
        gross=df['Quantity']*df['Unit_Price']
        if 'Sales_Amount' not in df:df['Sales_Amount']=gross
        else:df['Sales_Amount']=df['Sales_Amount'].where(df['Sales_Amount'].notna(),gross)
        if 'Cost_Price' in df:
            df['Profit']=df['Sales_Amount']-df['Quantity']*df['Cost_Price']
    outliers=0
    if 'Unit_Price' in df and len(df)>20:
        q1,q3=df['Unit_Price'].quantile([.25,.75]);iqr=q3-q1
        if iqr>0:outliers=int((df['Unit_Price']>q3+3*iqr).sum())
    df=df.replace([np.inf,-np.inf],np.nan)
    return df,{'total_rows':before,'columns':cols,'null_values':nulls,'duplicates_removed':duplicates,'invalid_rows_removed':invalid_count,'outliers_detected':outliers,'clean_rows':len(df)}
