from datetime import datetime, timezone
from db import get_db
from models.user_model import oid

def all_products(active_only=False,query='',category='',brand='',min_price=None,max_price=None):
    f={'active':True} if active_only else {}
    if query:f['$or']=[{'name':{'$regex':query,'$options':'i'}},{'brand':{'$regex':query,'$options':'i'}},{'sku':{'$regex':query,'$options':'i'}}]
    if category and oid(category):f['category_id']=oid(category)
    if brand:f['brand']=brand
    prices={}
    if min_price is not None:prices['$gte']=min_price
    if max_price is not None:prices['$lte']=max_price
    if prices:f['price']=prices
    return list(get_db().products.find(f).sort('created_at',-1))
def find(pid):
    x=oid(pid)
    return get_db().products.find_one({'_id':x}) if x else None
def save(data,pid=None):
    x=oid(pid) if pid else None
    if x:
        return bool(get_db().products.update_one({'_id':x},{'$set':data}).matched_count)
    data.update(created_at=datetime.now(timezone.utc))
    return get_db().products.insert_one(data).inserted_id
