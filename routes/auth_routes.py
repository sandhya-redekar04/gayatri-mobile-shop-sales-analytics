import re
from functools import wraps
from flask import Blueprint,render_template,request,redirect,url_for,session,flash
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash
from models.user_model import by_email,by_id,create_user

auth_bp=Blueprint('auth',__name__)
def login_required(fn):
    @wraps(fn)
    def wrapper(*a,**kw):
        if not session.get('uid') or session.get('role') not in ('user','admin'):
            flash('Please log in.','warning');return redirect(url_for('auth.login'))
        return fn(*a,**kw)
    return wrapper
def admin_required(fn):
    @wraps(fn)
    def wrapper(*a,**kw):
        if session.get('role')!='admin' or not by_id(session.get('uid')) or by_id(session.get('uid')).get('status')!='active':
            session.clear();flash('Administrator access required.','danger');return redirect(url_for('auth.admin_login'))
        return fn(*a,**kw)
    return wrapper
def user_required(fn):
    @wraps(fn)
    def wrapper(*a,**kw):
        if session.get('role')!='user' or not by_id(session.get('uid')) or by_id(session.get('uid')).get('status')!='active':
            session.clear();flash('Please log in as an active customer.','warning');return redirect(url_for('auth.login'))
        return fn(*a,**kw)
    return wrapper
@auth_bp.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        form=request.form;name=form.get('name','').strip();email=form.get('email','').strip().lower();phone=form.get('phone','').strip();pw=form.get('password','');confirm=form.get('confirm','')
        if not name or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or not re.fullmatch(r'[0-9+ -]{10,16}',phone) or len(pw)<8 or pw!=confirm:
            flash('Enter a valid name, email, phone, matching passwords (8+ characters).','danger')
        elif by_email(email):flash('This email is already registered.','danger')
        else:
            try:
                create_user(name,email,phone,pw,form.get('city',''),form.get('address',''))
                flash('Registration successful. Please log in.','success');return redirect(url_for('auth.login'))
            except DuplicateKeyError:flash('Email already registered.','danger')
    return render_template('auth/register.html')
def handle_login(admin=False):
    if request.method=='POST':
        email=request.form.get('email','').strip().lower();password=request.form.get('password','')
        user=by_email(email)
        if user and user.get('role')==('admin' if admin else 'user') and user.get('status')=='active' and check_password_hash(user['password_hash'],password):
            session.clear();session['uid']=str(user['_id']);session['role']=user['role'];session.permanent=True
            return redirect(url_for('admin.dashboard' if admin else 'user.dashboard'))
        flash('Invalid credentials or inactive account.','danger')
    return render_template('admin/login.html' if admin else 'auth/login.html')
@auth_bp.route('/login',methods=['GET','POST'])
def login():return handle_login(False)
@auth_bp.route('/admin/login',methods=['GET','POST'])
def admin_login():return handle_login(True)
@auth_bp.route('/logout',methods=['POST'])
def logout():session.clear();flash('Logged out.','success');return redirect(url_for('index'))
