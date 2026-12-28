from datetime import datetime,timezone
from uuid import uuid4
from flask import Blueprint,render_template,request,redirect,url_for,session,flash,abort
from pymongo import ReturnDocument
from db import get_db
from models.user_model import by_id,update_profile,oid
from models.product_model import all_products,find as find_product
from models.category_model import all_categories
from models.order_model import by_user,find as find_order
from routes.auth_routes import user_required

user_bp=Blueprint('user',__name__,url_prefix='/user')
def positive_int(v):
    try:
        n=int(v);return n if 1<=n<=999 else None
    except (ValueError,TypeError):return None
def cart_items():
    cart=session.get('cart',{});items=[];total=0
    for pid,qty in cart.items():
        p=find_product(pid)
        if not p or not p.get('active') or not isinstance(qty,int) or qty<1:continue
        q=min(qty,max(0,int(p.get('stock',0))));sub=round(q*float(p['price']),2)
        items.append({'product':p,'quantity':q,'subtotal':sub,'requested':qty});total+=sub
    return items,round(total,2)
@user_bp.route('/dashboard')
@user_required
def dashboard():
    orders=by_user(session['uid']);paid=[o for o in orders if o['status']=='Delivered']
    return render_template('user/dashboard.html',orders=orders[:5],count=len(orders),spent=round(sum(o['total'] for o in paid),2),pending=sum(o['status'] not in ('Delivered','Cancelled') for o in orders),delivered=len(paid))
@user_bp.route('/products')
def products():
    form=request.args
    def amount(n):
        try:return max(0,float(n)) if n else None
        except ValueError:return None
    return render_template('user/products.html',products=all_products(True,form.get('q',''),form.get('category',''),form.get('brand',''),amount(form.get('min_price')),amount(form.get('max_price'))),categories=all_categories(True),brands=sorted({p.get('brand','') for p in all_products(True) if p.get('brand')}))
@user_bp.route('/products/<pid>')
def product_details(pid):
    p=find_product(pid)
    if not p or not p.get('active'):abort(404)
    return render_template('user/product_details.html',p=p)
@user_bp.route('/cart')
@user_required
def cart():
    items,total=cart_items();return render_template('user/cart.html',items=items,total=total)
@user_bp.route('/cart/add/<pid>',methods=['POST'])
@user_required
def cart_add(pid):
    p=find_product(pid);qty=positive_int(request.form.get('quantity',1))
    if not p or not p.get('active') or not qty:flash('Invalid product or quantity.','danger')
    else:
        c=dict(session.get('cart',{}));new=c.get(pid,0)+qty
        if new>p.get('stock',0):flash('Not enough stock available.','danger')
        else:c[pid]=new;session['cart']=c;flash('Added to cart.','success')
    return redirect(url_for('user.cart'))
@user_bp.route('/cart/update/<pid>',methods=['POST'])
@user_required
def cart_update(pid):
    c=dict(session.get('cart',{}));action=request.form.get('action','set')
    if pid in c:
        p=find_product(pid);n=positive_int(request.form.get('quantity')) if action=='set' else c[pid]+(1 if action=='increase' else -1)
        if action=='remove' or n is not None and n<=0:c.pop(pid,None)
        elif n is None or not p or n>p.get('stock',0):flash('Invalid quantity or insufficient stock.','danger')
        else:c[pid]=n
        session['cart']=c
    return redirect(url_for('user.cart'))
@user_bp.route('/cart/clear',methods=['POST'])
@user_required
def cart_clear():session.pop('cart',None);return redirect(url_for('user.cart'))
@user_bp.route('/checkout',methods=['GET','POST'])
@user_required
def checkout():
    items,total=cart_items();user=by_id(session['uid'])
    if not items or any(i['quantity']==0 or i['quantity']!=i['requested'] for i in items):
        flash('Cart is empty or stock changed. Review your cart.','warning');return redirect(url_for('user.cart'))
    if request.method=='POST':
        name=request.form.get('name','').strip();phone=request.form.get('phone','').strip();address=request.form.get('address','').strip();city=request.form.get('city','').strip();payment=request.form.get('payment','')
        if not all([name,phone,address,city]) or payment not in ('Cash on Delivery','UPI','Card'):
            flash('Provide valid delivery details and payment method.','danger')
        else:
            db=get_db();reserved=[]
            try:
                # Conditional atomic stock decrements stop overselling per item.
                for i in items:
                    p=i['product'];q=i['quantity']
                    result=db.products.find_one_and_update({'_id':p['_id'],'active':True,'stock':{'$gte':q}},{'$inc':{'stock':-q}},return_document=ReturnDocument.BEFORE)
                    if not result:raise ValueError('Stock changed for '+p['name'])
                    reserved.append((p['_id'],q))
                # Re-read reserved documents' original prices for persisted snapshots.

                snapshots = []

                for i in items:
                    product = i['product']

                    if product.get('cost') is None:
                        raise ValueError(
                            f"Purchase cost is missing for {product['name']}. "
                            "Update the product cost before placing the order."
                        )

                    price = round(float(product['price']), 2)
                    cost = round(float(product['cost']), 2)
                    quantity = i['quantity']

                    snapshots.append({
                        'product_id': product['_id'],
                        'sku': product['sku'],
                        'name': product['name'],
                        'category': product.get('category_name', ''),
                        'brand': product.get('brand', ''),
                        'price': price,
                        'cost': cost,
                        'quantity': quantity,
                        'subtotal': round(price * quantity, 2)
                    })
                order={'order_number':'GM-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid4().hex[:9].upper(),'user_id':oid(session['uid']),'customer_name':name,'phone':phone,'address':address,'city':city,'items':snapshots,'subtotal':total,'discount':0,'total':total,'payment_method':payment,'payment_status':'Pending' if payment=='Cash on Delivery' else 'Demo - Not Charged','status':'Placed','created_at':datetime.now(timezone.utc),'updated_at':datetime.now(timezone.utc)}
                order_id=db.orders.insert_one(order).inserted_id
                session.pop('cart',None);flash('Order placed successfully. Payment is a demo; no money charged.','success');return redirect(url_for('user.order_details',oid=str(order_id)))
            except Exception as exc:
                for pid,qty in reserved:db.products.update_one({'_id':pid},{'$inc':{'stock':qty}})
                flash('Unable to place order: '+str(exc),'danger')
    return render_template('user/checkout.html',items=items,total=total,user=user)
@user_bp.route('/orders')
@user_required
def orders():return render_template('user/orders.html',orders=by_user(session['uid']))
@user_bp.route('/orders/<oid>')
@user_required
def order_details(oid):
    order=find_order(oid)
    if not order or order['user_id']!=__import__('bson').ObjectId(session['uid']):abort(404)
    return render_template('user/order_details.html',o=order)
@user_bp.route('/profile',methods=['GET','POST'])
@user_required
def profile():
    if request.method=='POST':
        if not request.form.get('name','').strip() or not request.form.get('phone','').strip():flash('Name and phone required.','danger')
        else:update_profile(session['uid'],request.form);flash('Profile saved.','success');return redirect(url_for('user.profile'))
    return render_template('user/profile.html',user=by_id(session['uid']))
