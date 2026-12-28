from pathlib import Path
from uuid import uuid4
import pandas as pd
from flask import Blueprint,render_template,request,flash,redirect,url_for,session,Response,abort
from werkzeug.utils import secure_filename
from config import Config
from routes.auth_routes import admin_required
from services.data_cleaning_service import clean_dataset
from services.analytics_service import full_analytics
from services.report_service import report_data,export_report
from models.analytics_model import record_upload,uploads

analytics_bp=Blueprint('analytics',__name__,url_prefix='/admin')
def query_filters():
    return {key:request.args.get(key,'').strip() for key in ('start','end','category','product','city','payment','status')}
@analytics_bp.route('/analytics')
@admin_required
def analytics():
    src=request.args.get('source','orders')
    if src not in ('orders','dataset'):src='orders'
    try:result=full_analytics(src,query_filters())
    except (ValueError,TypeError) as e:
        flash('Invalid date or filter: '+str(e),'danger');result=full_analytics(src)
    return render_template('admin/analytics.html',data=result,source=src)
@analytics_bp.route('/upload-dataset',methods=['GET','POST'])
@admin_required
def upload_dataset():
    if request.method=='POST':
        f=request.files.get('dataset')
        if not f or not f.filename:flash('Choose CSV or XLSX file.','danger')
        elif Path(f.filename).suffix.lower() not in ('.csv','.xlsx'):flash('Only CSV and XLSX are allowed.','danger')
        else:
            folder=Path(Config.UPLOAD_FOLDER);folder.mkdir(parents=True,exist_ok=True)
            filename=uuid4().hex[:10]+'_'+secure_filename(f.filename)
            path=folder/filename
            try:
                f.save(path)
                frame=pd.read_csv(path,low_memory=False) if path.suffix=='.csv' else pd.read_excel(path,engine='openpyxl')
                if not {'Order_Date','Product_Name','Quantity','Unit_Price'}.issubset({str(c).strip() for c in frame.columns}):raise ValueError('Columns Order_Date, Product_Name, Quantity, Unit_Price are required.')
                cleaned,summary=clean_dataset(frame)
                if cleaned.empty:raise ValueError('No usable data remains after cleaning.')
                cleaned.to_csv(folder/(path.stem+'_clean.csv'),index=False)
                record_upload(filename,summary['total_rows'],summary['clean_rows'],summary['duplicates_removed'],summary['null_values'],session['uid'],summary['columns'],summary['invalid_rows_removed']+summary['outliers_detected'])
                flash('Dataset uploaded and cleaned: '+str(summary),'success');return redirect(url_for('analytics.upload_dataset'))
            except (ValueError,UnicodeError,pd.errors.ParserError,KeyError, OSError, EOFError) as e:
                flash('Invalid dataset: '+str(e),'danger')
                path.unlink(missing_ok=True)
    return render_template('admin/upload_dataset.html',uploads=uploads())
@analytics_bp.route('/reports')
@admin_required
def reports():return render_template('admin/reports.html')
@analytics_bp.route('/reports/download')
@admin_required
def download_report():
    kind=request.args.get('kind','sales');fmt=request.args.get('format','csv');src=request.args.get('source','orders')
    if kind not in ('sales','orders','revenue','profit','product','category','customer','inventory','low_stock','payment','monthly') or fmt not in ('csv','xlsx','pdf') or src not in ('orders','dataset'):abort(400)
    try:
        df=report_data(kind,src,query_filters());content,mime=export_report(df,fmt,kind)
    except (ValueError,TypeError) as e:flash('Unable to export: '+str(e),'danger');return redirect(url_for('analytics.reports'))
    return Response(content,mimetype=mime,headers={'Content-Disposition':f'attachment; filename=gayatri_{kind}_report.{fmt}'})
