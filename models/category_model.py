from db import get_db
from models.user_model import oid

def all_categories(active_only=False):
    return list(get_db().categories.find({'active':True} if active_only else {}).sort('name',1))
def find(category_id):
    x=oid(category_id)
    return get_db().categories.find_one({'_id':x}) if x else None
def create(name):
    return get_db().categories.insert_one({'name':name.strip(),'name_key':name.strip().casefold(),'active':True}).inserted_id
def edit(category_id,name,active):
    x=oid(category_id)
    return bool(x and get_db().categories.update_one({'_id':x},{'$set':{'name':name.strip(),'name_key':name.strip().casefold(),'active':active}}).matched_count)
def set_active(category_id,active):
    x=oid(category_id)
    return bool(x and get_db().categories.update_one({'_id':x},{'$set':{'active':active}}).matched_count)
