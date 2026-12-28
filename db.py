from functools import lru_cache
from pymongo import MongoClient, ASCENDING, DESCENDING
from config import Config
@lru_cache(maxsize=1)
def client():
    if not Config.MONGO_URI or 'USERNAME:PASSWORD' in Config.MONGO_URI or '@CLUSTER.' in Config.MONGO_URI:
        raise RuntimeError('Configure MONGO_URI in .env with your MongoDB Atlas connection string.')
    return MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=6000, connectTimeoutMS=6000)
def get_db():
    return client()[Config.DATABASE_NAME]
def ping():
    get_db().command('ping')
    return True
def setup_indexes():
    db=get_db()
    db.users.create_index('email',unique=True)
    db.categories.create_index('name_key',unique=True)
    db.products.create_index('sku',unique=True)
    db.products.create_index('category_id')
    db.orders.create_index('order_number',unique=True)
    db.orders.create_index([('created_at',DESCENDING)])
    db.orders.create_index([('user_id',ASCENDING),('created_at',DESCENDING)])
    db.analytics_uploads.create_index('uploaded_at')
