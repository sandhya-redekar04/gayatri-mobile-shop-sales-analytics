import os
from pathlib import Path
from datetime import datetime,timezone
from flask import Flask,render_template,session,request,flash,redirect,url_for
from config import Config
from db import ping,setup_indexes,get_db
from models.user_model import by_id
from routes.auth_routes import auth_bp
from routes.user_routes import user_bp
from routes.admin_routes import admin_bp
from routes.analytics_routes import analytics_bp

def create_app():
    app=Flask(__name__);app.config.from_object(Config)
    Path(Config.UPLOAD_FOLDER).mkdir(parents=True,exist_ok=True)
    Path(Config.REPORT_FOLDER).mkdir(parents=True,exist_ok=True)
    app.register_blueprint(auth_bp);app.register_blueprint(user_bp);app.register_blueprint(admin_bp);app.register_blueprint(analytics_bp)
    @app.context_processor
    def shared():
        user=None
        if session.get('uid'):
            try:user=by_id(session['uid'])
            except Exception:pass
        return {'current_user':user,'cart_count':sum(int(n) for n in session.get('cart',{}).values())}
    @app.route('/')
    def index():
        from models.product_model import all_products
        return render_template('index.html',products=all_products(active_only=True)[:8])
    @app.route('/about')
    def about():return render_template('about.html')
    @app.route('/contact',methods=['GET','POST'])
    def contact():
        if request.method=='POST':
            name=request.form.get('name','').strip();email=request.form.get('email','').strip();subject=request.form.get('subject','').strip();message=request.form.get('message','').strip()
            if not all([name,email,subject,message]) or len(message)>5000:flash('Complete all contact fields (maximum 5000 characters).','danger')
            else:
                get_db().contact_messages.insert_one({'name':name,'email':email,'subject':subject,'message':message,'created_at':datetime.now(timezone.utc)})
                flash('Message received. Thank you!','success');return redirect(url_for('contact'))
        return render_template('contact.html')
    @app.errorhandler(404)
    def missing(err):return render_template('404.html'),404
    @app.errorhandler(413)
    def too_large(err):flash('File exceeds 25 MB limit.','danger');return redirect(request.referrer or url_for('index'))
    @app.cli.command('init-db')
    def init_db():
        setup_indexes();print('Indexes created successfully.')
    @app.cli.command('create-admin')
    def create_admin():
        from models.user_model import by_email,create_user
        email=os.getenv('ADMIN_EMAIL','').strip().lower();password=os.getenv('ADMIN_PASSWORD','')
        if not email or len(password)<10 or password=='CHANGE_THIS_BEFORE_FIRST_RUN':raise SystemExit('Set ADMIN_EMAIL and strong ADMIN_PASSWORD (10+ chars) in .env first.')
        if by_email(email):raise SystemExit('This email already exists. Choose another admin email.')
        create_user('Gayatri Admin',email,'0000000000',password,role='admin');print('Admin created:',email)
    return app
app=create_app()
if __name__=='__main__':
    app.run(debug=os.getenv('FLASK_DEBUG')=='1')
