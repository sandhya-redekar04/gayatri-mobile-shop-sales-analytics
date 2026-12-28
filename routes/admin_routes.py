from datetime import datetime,timezone,timedelta
from pathlib import Path
import re
from flask import Blueprint,render_template,request,redirect,url_for,flash,session,abort
from pymongo.errors import DuplicateKeyError
from werkzeug.utils import secure_filename
from db import get_db
from models.user_model import by_id,oid,customers,change_status
from models.product_model import all_products,find as product_find,save
from models.category_model import all_categories,find as category_find,create as create_category,edit as edit_category,set_active
from models.order_model import all_orders,find as find_order
from services.analytics_service import full_analytics
from routes.auth_routes import admin_required

admin_bp=Blueprint('admin',__name__,url_prefix='/admin')
def log(action,detail=''):
    get_db().activity_logs.insert_one({'admin_id':session.get('uid'),'action':action,'detail':str(detail)[:200],'created_at':datetime.now(timezone.utc)})


@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    db = get_db()
    products = all_products()
    orders = all_orders()

    delivered_orders = [
        o for o in orders
        if o.get('status') == 'Delivered'
    ]

    revenue = 0.0
    profit = 0.0
    missing_cost_items = 0

    for order in delivered_orders:
        for item in order.get('items', []):
            quantity = int(item.get('quantity', 0))
            price = float(item.get('price', 0))

            revenue += price * quantity

            cost_value = item.get('cost')

            if cost_value is None:
                missing_cost_items += 1
                continue

            cost = float(cost_value)
            profit += quantity * (price - cost)

    stats = {
        'products': len(products),
        'categories': len(all_categories()),
        'customers': db.users.count_documents(
            {'role': 'user'}
        ),
        'orders': len(orders),
        'revenue': round(revenue, 2),
        'profit': round(profit, 2),
        'missing_cost_items': missing_cost_items,
        'low': sum(
            0 < p.get('stock', 0) <= p.get('threshold', 5)
            for p in products
        ),
        'out': sum(
            p.get('stock', 0) == 0 for p in products
        ),
        'today': sum(
            o.get('created_at')
            and o['created_at'].date()
            == datetime.now(timezone.utc).date()
            for o in orders
        )
    }

    return render_template(
        'admin/dashboard.html',
        stats=stats,
        orders=orders[:8],
        charts=full_analytics()
    )

@admin_bp.route('/categories',methods=['GET','POST'])
@admin_required
def categories():
    if request.method=='POST':
        name=request.form.get('name','').strip();cid=request.form.get('id','').strip()
        if not name:flash('Enter category name.','danger')
        else:
            try:
                if cid:
                    if get_db().categories.count_documents({'name_key':name.casefold(),'_id':{'$ne':oid(cid)}}):raise ValueError('Duplicate category name')
                    edit_category(cid,name,request.form.get('active')=='on')
                else:create_category(name)
                log('category_saved',name);flash('Category saved.','success')
            except (DuplicateKeyError,ValueError):flash('Category already exists.','danger')
        return redirect(url_for('admin.categories'))
    return render_template('admin/categories.html',categories=all_categories())
@admin_bp.route('/categories/<cid>/toggle',methods=['POST'])
@admin_required
def toggle_category(cid):
    c=category_find(cid)
    if not c:abort(404)
    set_active(cid,not c.get('active',True));log('category_status',cid);return redirect(url_for('admin.categories'))
@admin_bp.route('/products')
@admin_required
def products():return render_template('admin/products.html',products=all_products(),q=request.args.get('q',''))
@admin_bp.route('/products/new',methods=['GET','POST'])
@admin_bp.route('/products/<pid>/edit',methods=['GET','POST'])
@admin_required
def product_form(pid=None):
    p=product_find(pid) if pid else None
    if pid and not p:abort(404)
    if request.method=='POST':
        f=request.form;category=category_find(f.get('category_id',''))
        try:
            price=float(f.get('price',''));cost=float(f.get('cost',''));stock=int(f.get('stock',''));threshold=int(f.get('threshold','5'))
            assert price>0 and cost>=0 and stock>=0 and threshold>=0
            assert category and category.get('active')
            assert f.get('name','').strip() and f.get('brand','').strip()
            sku=f.get('sku','').strip().upper() if p else 'GM-'+__import__('uuid').uuid4().hex[:10].upper()
            assert re.fullmatch(r'[A-Z0-9-]{4,40}',sku)
            image_name=p.get('image','') if p else ''
            image=request.files.get('image')
            if image and image.filename:
                ext=Path(image.filename).suffix.lower()
                if ext not in ('.jpg','.jpeg','.png','.webp'):raise ValueError('Image must be JPG, PNG or WebP.')
                image_name='product_'+__import__('uuid').uuid4().hex[:18]+ext
                dest=Path(__file__).resolve().parent.parent/'static'/'images'/'products';dest.mkdir(parents=True,exist_ok=True)
                image.save(dest/image_name)
            data={'sku':sku,'name':f['name'].strip(),'category_id':category['_id'],'category_name':category['name'],'brand':f['brand'].strip(),'price':round(price,2),'cost':round(cost,2),'stock':stock,'threshold':threshold,'description':f.get('description','').strip(),'image':image_name,'active':f.get('active')=='on','updated_at':datetime.now(timezone.utc)}
            save(data,pid);log('product_saved',sku);flash('Product saved.','success');return redirect(url_for('admin.products'))
        except (ValueError,TypeError,AssertionError,DuplicateKeyError) as e:flash('Check fields, category and unique SKU. '+str(e),'danger')
    return render_template('admin/product_form.html',p=p,categories=all_categories(True))
@admin_bp.route('/products/<pid>/toggle',methods=['POST'])
@admin_required
def toggle_product(pid):
    p=product_find(pid)
    if not p:abort(404)
    get_db().products.update_one({'_id':p['_id']},{'$set':{'active':not p.get('active',True)}});log('product_status',pid)
    return redirect(url_for('admin.products'))
@admin_bp.route('/products/<pid>/delete',methods=['POST'])
@admin_required
def delete_product(pid):
    p=product_find(pid)
    if not p:abort(404)
    if get_db().orders.count_documents({'items.product_id':p['_id']}):
        get_db().products.update_one({'_id':p['_id']},{'$set':{'active':False}});flash('Product used in orders: deactivated to preserve history.','warning')
    else:get_db().products.delete_one({'_id':p['_id']});flash('Product deleted.','success')
    log('product_deleted_or_archived',pid);return redirect(url_for('admin.products'))
@admin_bp.route('/customers')
@admin_required
def customers_page():return render_template('admin/customers.html',customers=customers(request.args.get('q','')))
@admin_bp.route('/customers/<uid>')
@admin_required
def customer_details(uid):
    c=by_id(uid)
    if not c or c.get('role')!='user':abort(404)
    orders=all_orders({'user_id':c['_id']});return render_template('admin/customer_details.html',c=c,orders=orders,total=sum(o['total'] for o in orders if o['status']=='Delivered'))
@admin_bp.route('/customers/<uid>/toggle',methods=['POST'])
@admin_required
def toggle_customer(uid):
    c=by_id(uid)
    if not c or c.get('role')!='user':abort(404)
    change_status(uid,'inactive' if c.get('status')=='active' else 'active');log('customer_status',uid)
    return redirect(url_for('admin.customer_details',uid=uid))
@admin_bp.route('/orders')
@admin_required
def orders():
    f={};a=request.args
    if a.get('status'):f['status']=a['status']
    if a.get('payment'):f['payment_method']=a['payment']
    if a.get('start') or a.get('end'):
        d={}
        try:
            if a.get('start'):d['$gte']=datetime.fromisoformat(a['start'])
            if a.get('end'):d['$lt']=datetime.fromisoformat(a['end'])+timedelta(days=1)
        except ValueError:flash('Invalid date filter.','warning')
        if d:f['created_at']=d
    if a.get('q'):f['$or']=[{'order_number':{'$regex':re.escape(a['q']),'$options':'i'}},{'customer_name':{'$regex':re.escape(a['q']),'$options':'i'}}]
    return render_template('admin/orders.html',orders=all_orders(f))
@admin_bp.route('/orders/<oid>',methods=['GET','POST'])
@admin_required
def order_details(oid):
    o=find_order(oid)
    if not o:abort(404)
    if request.method=='POST':
        target=request.form.get('status','')
        stages=['Placed','Confirmed','Packed','Shipped','Delivered']
        old=o['status']
        if target=='Cancelled' and old not in ('Delivered','Cancelled'):
            # Return reserved stock only once when cancelling.
            update=get_db().orders.update_one({'_id':o['_id'],'status':old},{'$set':{'status':'Cancelled','updated_at':datetime.now(timezone.utc)}})
            if update.modified_count:
                for i in o['items']:get_db().products.update_one({'_id':i['product_id']},{'$inc':{'stock':i['quantity']}})
                log('order_cancelled',oid)
        elif target in stages and old in stages and stages.index(target)>=stages.index(old):
            changes={'status':target,'updated_at':datetime.now(timezone.utc)}
            if target=='Delivered' and o['payment_method']=='Cash on Delivery':changes['payment_status']='Collected (Demo)'
            get_db().orders.update_one({'_id':o['_id']},{'$set':changes});log('order_status',target)
        else:flash('Invalid order status transition.','danger')
        return redirect(url_for('admin.order_details',oid=oid))
    return render_template('admin/order_details.html',o=o)
@admin_bp.route('/inventory',methods=['GET','POST'])
@admin_required
def inventory():
    if request.method=='POST':
        p=product_find(request.form.get('id',''))
        try:
            stock=int(request.form.get('stock',''));threshold=int(request.form.get('threshold',''))
            if stock<0 or threshold<0 or not p:raise ValueError()
            get_db().products.update_one({'_id':p['_id']},{'$set':{'stock':stock,'threshold':threshold}});log('inventory_updated',p['sku']);flash('Inventory updated.','success')
        except ValueError:flash('Invalid inventory values.','danger')
        return redirect(url_for('admin.inventory'))
    return render_template('admin/inventory.html',products=all_products())
@admin_bp.route('/profile',methods=['GET','POST'])
@admin_required
def profile():
    from models.user_model import update_profile
    if request.method=='POST':
        if request.form.get('name','').strip():update_profile(session['uid'],request.form);flash('Profile updated.','success')
        return redirect(url_for('admin.profile'))
    return render_template('admin/profile.html',user=by_id(session['uid']))
