from datetime import datetime, timezone
from bson import ObjectId
from werkzeug.security import generate_password_hash
from db import get_db

def oid(value):
    try: return ObjectId(str(value))
    except (TypeError, ValueError): return None

def create_user(name,email,phone,password,city='',address='',role='user'):
    doc=dict(name=name.strip(),email=email.strip().lower(),phone=phone.strip(),password_hash=generate_password_hash(password),city=city.strip(),address=address.strip(),role=role,status='active',created_at=datetime.now(timezone.utc))
    return get_db().users.insert_one(doc).inserted_id

def by_email(email): return get_db().users.find_one({'email':str(email).strip().lower()})
def by_id(user_id):
    x=oid(user_id)
    return get_db().users.find_one({'_id':x}) if x else None
def customers(query=''):
    flt={'role':'user'}
    if query: flt['$or']=[{'name':{'$regex':query,'$options':'i'}},{'email':{'$regex':query,'$options':'i'}}]
    return list(get_db().users.find(flt).sort('created_at',-1))
def update_profile(uid,fields):
    x=oid(uid)
    if not x: return False
    fields={k:str(v).strip() for k,v in fields.items() if k in ('name','phone','city','address')}
    return bool(get_db().users.update_one({'_id':x},{'$set':fields}).matched_count)
def change_status(uid,status):
    x=oid(uid)
    return bool(x and get_db().users.update_one({'_id':x,'role':'user'},{'$set':{'status':status}}).matched_count)
def count_customers(): return get_db().users.count_documents({'role':'user'})
def order_summary(uid):
    x=oid(uid)
    if not x:return {'count':0,'spent':0}
    orders=list(get_db().orders.find({'user_id':x,'status':'Delivered'}))
    return {'count':len(orders),'spent':round(sum(o.get('total',0) for o in orders),2)}
