from datetime import datetime, date

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db, login_manager


class User(UserMixin, db.Model):
    """A single table for all roles: admin, staff and user (trekker)."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    contact = db.Column(db.String(30))

    # role: 'admin' | 'staff' | 'user'
    role = db.Column(db.String(20), nullable=False, default="user")

    # staff : 'pending' | 'approved' | 'blacklisted'
    # user  : 'active'  | 'blacklisted'
    # admin : 'active'
    status = db.Column(db.String(20), nullable=False, default="active")

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bookings = db.relationship(
        "Booking", backref="user", lazy=True,
        foreign_keys="Booking.user_id", cascade="all, delete-orphan",
    )
    assigned_treks = db.relationship(
        "Trek", backref="staff", lazy=True, foreign_keys="Trek.assigned_staff_id",
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.id} {self.email} ({self.role})>"


class Trek(db.Model):
    __tablename__ = "treks"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)          # Easy / Moderate / Hard
    duration = db.Column(db.Integer, nullable=False, default=1)    # in days
    total_slots = db.Column(db.Integer, nullable=False, default=0)
    available_slots = db.Column(db.Integer, nullable=False, default=0)
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    # Pending / Approved / Open / Closed / Started / Completed
    status = db.Column(db.String(20), nullable=False, default="Open")

    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bookings = db.relationship(
        "Booking", backref="trek", lazy=True, cascade="all, delete-orphan",
    )

    @property
    def active_participants(self):
        return [b for b in self.bookings if b.status in ("Booked", "Completed")]

    def __repr__(self):
        return f"<Trek {self.id} {self.name}>"


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey("treks.id"), nullable=False)
    booking_date = db.Column(db.Date, default=date.today)

    # Booked / Cancelled / Completed
    status = db.Column(db.String(20), nullable=False, default="Booked")

    def __repr__(self):
        return f"<Booking {self.id} user={self.user_id} trek={self.trek_id}>"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
