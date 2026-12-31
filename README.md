# SentinelPay – Smart Banking Transaction and Fraud Monitoring System

## Setup (Windows + VS Code)
1. Install Python 3.10+ (tick *Add to PATH*), VS Code, MySQL Server 8 and MySQL Workbench. Check: `python --version`.
2. Extract the ZIP, then in VS Code: File > Open Folder > `SentinelPay`.
3. In Workbench, open and run (lightning icon) these files **in this order**:
   `schema.sql`, `stored_procedures.sql`, `triggers.sql`, `views.sql`, `sample_data.sql`
   (schema.sql drops and recreates the `sentinelpay` database.)
4. In the VS Code terminal:
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```
   If activation is blocked: `Set-ExecutionPolicy -Scope Process RemoteSigned`
5. Edit `.env`: set `DB_PASSWORD` to your MySQL password and change `SECRET_KEY`.
6. `python app.py`, then open http://127.0.0.1:5000

Demo login (local use only): **admin / Admin@123** (stored hashed, created on first login).
Charts and the font load from a CDN, so they need internet.

## GitHub
`git init`, `git add .`, `git commit -m "SentinelPay"`, then push to a new repository. `.env` is ignored.

## Tests
Import the SQL files fresh, then run `python -m unittest discover tests`. Tests add rows, so re-import before your demo.
`documentation/queries.sql` holds 20 SQL queries.
