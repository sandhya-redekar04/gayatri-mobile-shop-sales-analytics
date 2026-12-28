from datetime import datetime, timezone
from db import get_db

def record_upload(filename,total_rows,clean_rows,duplicates,nulls,uploaded_by,columns=0,issues=0):
    doc={'filename':filename,'uploaded_at':datetime.now(timezone.utc),'total_rows':int(total_rows),'clean_rows':int(clean_rows),'duplicate_count':int(duplicates),'null_count':int(nulls),'columns':int(columns),'outliers_or_invalid':int(issues),'uploaded_by':uploaded_by,'status':'cleaned'}
    return get_db().analytics_uploads.insert_one(doc).inserted_id
def uploads():return list(get_db().analytics_uploads.find().sort('uploaded_at',-1))
