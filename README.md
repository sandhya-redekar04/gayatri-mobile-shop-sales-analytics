# Gayatri Mobile Shop — Mobile Phone Sales Management & Data Analytics

An end-to-end college project combining a Flask storefront, MongoDB Atlas, stock-controlled checkout, separate administrator portal, Pandas/NumPy analytics, Chart.js and downloadable reports.

## Technologies
Python 3.10+, Flask, PyMongo/MongoDB Atlas, Jinja2, Bootstrap 5, JavaScript, Chart.js, Pandas, NumPy, OpenPyXL, ReportLab. PyCharm supported.

## Features
- Public home/about/contact pages; customer registration, login, logout and profile
- Searchable live smartphone catalog; categories, brand and price filters; product images
- Session cart, quantity management, demo checkout, stock validation, order history
- Admin category/product/customer/order/inventory management and activity logs
- Real analytics of orders or latest cleaned CSV/XLSX; date/category/product/city/payment/status filters
- Revenue, profit, orders, AOV, margin and charts; downloadable CSV/XLSX/PDF reports
- Upload metadata and cleaned data summaries; 25MB file limit

## Folder structure
app.py, config.py, db.py, models/, routes/, services/, templates/, static/, uploads/datasets/, reports/, data/sample_sales_data.csv.
All folders in the original requested structure are retained. New README.md is documentation only.

## MongoDB Atlas setup
1. Create a MongoDB Atlas free cluster and a **Database Access** username/password.
2. In **Network Access**, allow your current IP address (preferred). Avoid allowing all IPs unless needed for testing.
3. Under Connect > Drivers, copy the Python SRV connection string. URL-encode special characters in the password.
4. Edit `.env` and set MONGO_URI, DATABASE_NAME=gayatri_mobile_analytics and a long unique SECRET_KEY. Replace ADMIN_EMAIL and ADMIN_PASSWORD too. Never commit real secrets.
5. The app uses collections: users, categories, products, orders, analytics_uploads, activity_logs, contact_messages. Collections are created on first write.

## PyCharm / Windows setup
Open the extracted `mobile_phone_sales_analytics` folder in PyCharm, set Python interpreter, open terminal:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
flask --app app init-db
flask --app app create-admin
python app.py
```

macOS/Linux activation: `source .venv/bin/activate`.
Visit http://127.0.0.1:5000 .

## User and admin login
Users register at `/register` and sign in at `/login`. No default users or default password exist.
Admin is created by the CLI command above using ADMIN_EMAIL/ADMIN_PASSWORD from `.env`, not hardcoded in code. Admin signs in at `/admin/login`. Change ADMIN_PASSWORD before first use. Once created, changing `.env` will **not** change that existing account password.

## First use
1. Admin login, open Categories, add categories such as Smartphones, Feature Phones, Accessories.
2. Open Products, add phone inventory; SKU generates automatically. Choose the existing category, set prices, stock, optional image.
3. Register a customer and place a simulated purchase. Order appears in admin Orders; advance it to Delivered to count revenue/profit on the admin dashboard.
4. Upload `data/sample_sales_data.csv` at Upload Dataset and view Analytics using Latest Dataset; export reports via Reports.

## Data conventions and reporting
Live-order analytics exclude cancelled orders; revenue includes placed but non-cancelled order commitments, while operational profit counts only delivered orders. Admin KPI revenue and profit count delivered orders. Dataset analytics uses actual cleaned uploaded records, not operational orders. Uploaded data does not automatically create products/customers/orders in MongoDB; the two sources are deliberately separated. Dataset cleaning trims labels, removes exact duplicates, rejects clearly invalid rows, preserves reasonable missing entries, and flags potential price outliers.

Stock reductions use atomic conditional MongoDB updates. This introductory project compensates stock on errors but does not use a multi-document MongoDB transaction; for concurrent production sales use transaction sessions and idempotent checkout. No real payment is processed.

## Troubleshooting
- `Configure MONGO_URI`: replace placeholders in `.env`.
- Server selection / SSL errors: confirm Atlas IP allowlist, DB username/password, connection string, internet/DNS.
- Duplicate key on `init-db`: remove conflicting duplicate data from an existing database before indexing.
- Product category dropdown empty: create and activate a category first.
- Empty charts: make orders or upload dataset and choose Latest Dataset.
- PDF exports are intended for concise tables; first 1500 rows are rendered.
- Bootstrap and Chart.js use public CDN links: internet access required for styling/scripts (Flask itself runs locally).

## Important security note
This college application includes hashed passwords and access checks. Before any real deployment add CSRF protection, server-side cart / reservation records, image content verification, rate limiting, secure cookies under HTTPS, session rotation, full database transactions and admin password reset controls.
