from datetime import datetime

from flask import (
    Blueprint, render_template, redirect, url_for, request, flash, abort,
)
from flask_login import current_user

from extensions import db
from models import User, Trek, Booking

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

@admin_bp.before_request
def require_admin():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    if current_user.role != "admin":
        abort(403)


#  Dashboard

@admin_bp.route("/dashboard")
def dashboard():
    total_treks = Trek.query.count()
    total_users = User.query.filter_by(role="user").count()
    total_staff = User.query.filter_by(role="staff").count()
    total_bookings = Booking.query.count()

    recent_bookings = Booking.query.order_by(Booking.id.desc()).limit(5).all()

    # bar chart: bookings per trek

    trek_stats = (
        db.session.query(Trek.name, db.func.count(Booking.id))
        .outerjoin(Booking, Booking.trek_id == Trek.id)
        .group_by(Trek.id)
        .order_by(db.func.count(Booking.id).desc())
        .limit(5)
        .all()
    )
    max_count = max([c for _, c in trek_stats], default=0)

    return render_template(
        "admin/dashboard.html",
        total_treks=total_treks,
        total_users=total_users,
        total_staff=total_staff,
        total_bookings=total_bookings,
        recent_bookings=recent_bookings,
        trek_stats=trek_stats,
        max_count=max_count,
    )



#  Treks

@admin_bp.route("/treks")
def treks():
    q = request.args.get("q", "").strip()
    query = Trek.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(Trek.name.ilike(like), Trek.location.ilike(like))
        )
        # searching by numeric ID too

        if q.isdigit():
            query = Trek.query.filter(
                db.or_(Trek.name.ilike(like), Trek.location.ilike(like), Trek.id == int(q))
            )
    treks = query.order_by(Trek.id).all()
    return render_template("admin/treks.html", treks=treks, q=q)


def _parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def _save_trek(trek):
    name = request.form.get("name", "").strip()
    location = request.form.get("location", "").strip()
    difficulty = request.form.get("difficulty", "")
    duration = request.form.get("duration", type=int)
    total_slots = request.form.get("total_slots", type=int)
    assigned_staff_id = request.form.get("assigned_staff_id", type=int)
    status = request.form.get("status", "Open")
    description = request.form.get("description", "").strip()
    start_date = _parse_date(request.form.get("start_date", ""))
    end_date = _parse_date(request.form.get("end_date", ""))

    if not name or not location or not difficulty or not duration or total_slots is None:
        flash("Please fill in all required fields.", "danger")
        return redirect(request.url)
    if total_slots < 0:
        flash("Total slots cannot be negative.", "danger")
        return redirect(request.url)

    if trek is None:  
        trek = Trek(
            name=name, location=location, difficulty=difficulty, duration=duration,
            total_slots=total_slots, available_slots=total_slots,
            assigned_staff_id=assigned_staff_id or None, status=status,
            start_date=start_date, end_date=end_date, description=description,
        )
        db.session.add(trek)
        flash("Trek created successfully.", "success")
    else:  
        # keep booked count intact by shifting available slots by the delta

        delta = total_slots - trek.total_slots
        trek.name = name
        trek.location = location
        trek.difficulty = difficulty
        trek.duration = duration
        trek.total_slots = total_slots
        trek.available_slots = max(0, min(total_slots, trek.available_slots + delta))
        trek.assigned_staff_id = assigned_staff_id or None
        trek.status = status
        trek.start_date = start_date
        trek.end_date = end_date
        trek.description = description
        flash("Trek updated successfully.", "success")

    db.session.commit()
    return redirect(url_for("admin.treks"))


@admin_bp.route("/treks/add", methods=["GET", "POST"])
def add_trek():
    staff_list = User.query.filter_by(role="staff", status="approved").all()
    if request.method == "POST":
        return _save_trek(None)
    return render_template("admin/trek_form.html", trek=None, staff_list=staff_list)


@admin_bp.route("/treks/edit/<int:trek_id>", methods=["GET", "POST"])
def edit_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    staff_list = User.query.filter_by(role="staff", status="approved").all()
    if request.method == "POST":
        return _save_trek(trek)
    return render_template("admin/trek_form.html", trek=trek, staff_list=staff_list)


@admin_bp.route("/treks/delete/<int:trek_id>", methods=["POST"])
def delete_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    db.session.delete(trek)
    db.session.commit()
    flash("Trek removed.", "success")
    return redirect(url_for("admin.treks"))



#  Staff management


@admin_bp.route("/staff")
def staff():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "pending")
    if status not in ("pending", "approved", "blacklisted"):
        status = "pending"

    query = User.query.filter_by(role="staff", status=status)
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(User.full_name.ilike(like), User.email.ilike(like)))
        if q.isdigit():
            query = User.query.filter_by(role="staff", status=status).filter(
                db.or_(User.full_name.ilike(like), User.email.ilike(like), User.id == int(q))
            )

    staff_members = query.order_by(User.id).all()
    counts = {
        "pending": User.query.filter_by(role="staff", status="pending").count(),
        "approved": User.query.filter_by(role="staff", status="approved").count(),
        "blacklisted": User.query.filter_by(role="staff", status="blacklisted").count(),
    }
    return render_template(
        "admin/staff.html",
        staff_members=staff_members, status=status, counts=counts, q=q,
    )


@admin_bp.route("/staff/<int:staff_id>/approve", methods=["POST"])
def approve_staff(staff_id):
    s = User.query.filter_by(id=staff_id, role="staff").first_or_404()
    s.status = "approved"
    db.session.commit()
    flash(f"{s.full_name} approved.", "success")
    return redirect(request.referrer or url_for("admin.staff"))


@admin_bp.route("/staff/<int:staff_id>/blacklist", methods=["POST"])
def blacklist_staff(staff_id):
    s = User.query.filter_by(id=staff_id, role="staff").first_or_404()
    s.status = "blacklisted"
    # free up any treks assigned to this staff member
    for trek in list(s.assigned_treks):
        trek.assigned_staff_id = None
    db.session.commit()
    flash(f"{s.full_name} blacklisted and unassigned from treks.", "success")
    return redirect(request.referrer or url_for("admin.staff"))


# --------------------------------------------------------------------------- #
#  Users
# --------------------------------------------------------------------------- #
@admin_bp.route("/users")
def users():
    q = request.args.get("q", "").strip()
    query = User.query.filter_by(role="user")
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(User.full_name.ilike(like), User.email.ilike(like)))
        if q.isdigit():
            query = User.query.filter_by(role="user").filter(
                db.or_(User.full_name.ilike(like), User.email.ilike(like), User.id == int(q))
            )
    users = query.order_by(User.id).all()
    return render_template("admin/users.html", users=users, q=q)


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
def toggle_user(user_id):
    u = User.query.filter_by(id=user_id, role="user").first_or_404()
    u.status = "active" if u.status == "blacklisted" else "blacklisted"
    db.session.commit()
    flash(f"{u.full_name} is now {u.status}.", "success")
    return redirect(url_for("admin.users"))


# --------------------------------------------------------------------------- #
#  Bookings
# --------------------------------------------------------------------------- #
@admin_bp.route("/bookings")
def bookings():
    bookings = Booking.query.order_by(Booking.id.desc()).all()
    return render_template("admin/bookings.html", bookings=bookings)
