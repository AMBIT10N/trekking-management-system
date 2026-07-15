# Trekking Management Application

A role-based web application (Admin / Trek Staff / User) built with **Flask + Jinja2 +
Bootstrap + SQLite**. The database is created **programmatically** on first run and seeded
with a pre-existing admin plus a little demo data.

## Tech stack
- Flask (backend)
- Jinja2 + HTML + CSS + Bootstrap 5 (frontend)
- SQLite via Flask-SQLAlchemy (models create the tables automatically)
- Flask-Login for role-based sessions
- No JavaScript is used for any core functionality (all actions are plain HTML forms)

## Setup

```bash
# 1. create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. run
python app.py
```

Then open http://127.0.0.1:5000

The SQLite file `trekking.db` is created automatically the first time you run the app.
Delete it if you ever want to reset to a fresh database.

## Demo accounts

| Role          | Email           | Password  | Notes                              |
|---------------|-----------------|-----------|------------------------------------|
| Admin         | admin@trek.com  | admin123  | Pre-created, cannot self-register  |
| Trek Staff    | vikas@trek.com  | staff123  | Already approved                   |
| Trek Staff    | neha@trek.com   | staff123  | Pending — approve from Admin > Staff|
| User          | amit@trek.com   | user123   | Has one sample booking             |

You can also register new Staff / User accounts from the Register page.
New staff must be approved by the admin before they can log in.

## Project structure

```
trekking_management/
├── app.py                 # app factory, blueprint registration, DB create + seed
├── config.py              # configuration (SQLite path, secret key)
├── extensions.py          # db + login_manager instances
├── models.py              # User, Trek, Booking models
├── requirements.txt
├── controllers/           # route handlers (blueprints)
│   ├── __init__.py        # role_required decorator
│   ├── auth.py            # login / register / logout
│   ├── admin.py           # admin functionality
│   ├── staff.py           # staff functionality
│   └── user.py            # trekker functionality
├── templates/             # Jinja2 templates
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── _flash.html
│   ├── _macros.html
│   ├── admin/  staff/  user/
└── static/css/style.css
```

## Feature checklist
- Authentication with login/register; admin pre-exists, no admin registration.
- Admin: dashboard stats, trek CRUD, approve/blacklist staff, assign staff,
  view/search users & staff & treks, view all bookings, CSS-only chart.
- Staff: self-register (needs approval), dashboard of assigned treks,
  update slots & status, view participants, mark started/completed.
- User: self-register, browse/search/filter open treks, book (no overbooking),
  view booking status, cancel, trekking history, edit profile.
- Rules enforced: no overbooking beyond available slots, only the assigned
  staff can manage a trek, users can only book Open treks, full booking history.
