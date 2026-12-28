from db import get_db
from models.user_model import oid

def by_user(uid):
    x=oid(uid)
    return list(get_db().orders.find({'user_id':x}).sort('created_at',-1)) if x else []
def find(order_id):
    x=oid(order_id)
    return get_db().orders.find_one({'_id':x}) if x else None
def all_orders(filters=None):
    return list(get_db().orders.find(filters or {}).sort('created_at',-1))
