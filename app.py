from datetime import date, timedelta

from flask import Flask, redirect, url_for
from flask_login import current_user

from config import Config
from extensions import db, login_manager
from models import User, Trek, Booking


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)


    from controllers.auth import auth_bp
    from controllers.admin import admin_bp
    from controllers.staff import staff_bp
    from controllers.user import user_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(user_bp)

    @app.route("/")
    def index():
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        return redirect(url_for(f"{current_user.role}.dashboard"))

    # create tables + seed data on first run
    with app.app_context():
        db.create_all()
        seed_data()

    return app


def seed_data():
    """Programmatically create the pre-existing admin and some demo data."""

    # ---- pre-existing admin (no admin registration allowed) ----
    if not User.query.filter_by(role="admin").first():
        admin = User(full_name="Administrator", email="admin@trek.com", role="admin", status="active")
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()

    # ---- demo data only when the DB is otherwise empty ----
    if User.query.filter_by(role="user").first() or Trek.query.first():
        return

    # sample approved staff
    staff = User(full_name="Vikas Singh", email="vikas@trek.com", role="staff",
                 status="approved", contact="9876543210")
    staff.set_password("staff123")

    # a staff member still awaiting approval
    pending_staff = User(full_name="Neha Joshi", email="neha@trek.com", role="staff",
                         status="pending", contact="9123456780")
    pending_staff.set_password("staff123")

    # sample user
    trekker = User(full_name="Amit Sharma", email="amit@trek.com", role="user",
                   status="active", contact="9998887776")
    trekker.set_password("user123")

    db.session.add_all([staff, pending_staff, trekker])
    db.session.commit()

    today = date.today()
    treks = [
        Trek(name="Everest Base Camp", location="Nepal", difficulty="Hard", duration=12,
             total_slots=10, available_slots=10, assigned_staff_id=staff.id, status="Open",
             start_date=today + timedelta(days=20), end_date=today + timedelta(days=32),
             description="A classic high-altitude trek to the foot of the world's tallest peak."),
        Trek(name="Roopkund Trek", location="Uttarakhand", difficulty="Moderate", duration=7,
             total_slots=15, available_slots=15, assigned_staff_id=staff.id, status="Open",
             start_date=today + timedelta(days=10), end_date=today + timedelta(days=17),
             description="A mysterious glacial lake trek famous for its skeletal remains."),
        Trek(name="Hampta Pass", location="Himachal", difficulty="Moderate", duration=5,
             total_slots=12, available_slots=12, status="Open",
             start_date=today + timedelta(days=15), end_date=today + timedelta(days=20),
             description="A dramatic crossover trek between two contrasting valleys."),
        Trek(name="Kedarkantha Trek", location="Uttarakhand", difficulty="Easy", duration=6,
             total_slots=20, available_slots=20, status="Closed",
             start_date=today + timedelta(days=40), end_date=today + timedelta(days=46),
             description="A popular winter summit trek, ideal for first-timers."),
    ]
    db.session.add_all(treks)
    db.session.commit()

    # a sample booking for the demo user
    booking = Booking(user_id=trekker.id, trek_id=treks[0].id, booking_date=today, status="Booked")
    treks[0].available_slots -= 1
    db.session.add(booking)
    db.session.commit()


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
