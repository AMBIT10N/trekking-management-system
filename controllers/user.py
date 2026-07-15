from datetime import date

from flask import (
    Blueprint, render_template, redirect, url_for, request, flash, abort,
)
from flask_login import current_user

from extensions import db
from models import User, Trek, Booking

user_bp = Blueprint("user", __name__, url_prefix="/user")


@user_bp.before_request
def require_user():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    if current_user.role != "user":
        abort(403)
    if current_user.status == "blacklisted":
        abort(403)


def _filtered_open_treks():
    """Shared query for the dashboard and browse pages."""
    difficulty = request.args.get("difficulty", "")
    location = request.args.get("location", "")
    q = request.args.get("q", "").strip()

    query = Trek.query.filter_by(status="Open")
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if location:
        query = query.filter(Trek.location.ilike(f"%{location}%"))
    if q:
        query = query.filter(Trek.name.ilike(f"%{q}%"))

    treks = query.order_by(Trek.id).all()
    locations = [row[0] for row in db.session.query(Trek.location).distinct().all()]
    return treks, locations, {"difficulty": difficulty, "location": location, "q": q}


@user_bp.route("/dashboard")
def dashboard():
    treks, locations, filters = _filtered_open_treks()
    booked_ids = {
        b.trek_id for b in Booking.query.filter_by(user_id=current_user.id, status="Booked").all()
    }
    my_bookings = (
        Booking.query.filter_by(user_id=current_user.id)
        .order_by(Booking.id.desc())
        .limit(5)
        .all()
    )
    return render_template(
        "user/dashboard.html",
        treks=treks, locations=locations, filters=filters,
        booked_ids=booked_ids, my_bookings=my_bookings,
    )


@user_bp.route("/treks")
def treks():
    treks, locations, filters = _filtered_open_treks()
    booked_ids = {
        b.trek_id for b in Booking.query.filter_by(user_id=current_user.id, status="Booked").all()
    }
    return render_template(
        "user/treks.html",
        treks=treks, locations=locations, filters=filters, booked_ids=booked_ids,
    )


@user_bp.route("/trek/<int:trek_id>")
def trek_details(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    already_booked = (
        Booking.query.filter_by(
            user_id=current_user.id, trek_id=trek.id, status="Booked"
        ).first()
        is not None
    )
    return render_template(
        "user/trek_details.html", trek=trek, already_booked=already_booked
    )


@user_bp.route("/trek/<int:trek_id>/book", methods=["POST"])
def book_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    if trek.status != "Open":
        flash("This trek is not open for booking.", "danger")
        return redirect(url_for("user.trek_details", trek_id=trek.id))

    already = Booking.query.filter_by(
        user_id=current_user.id, trek_id=trek.id, status="Booked"
    ).first()
    if already:
        flash("You have already booked this trek.", "warning")
        return redirect(url_for("user.trek_details", trek_id=trek.id))

    if trek.available_slots <= 0:  # overbooking prevention
        flash("Sorry, this trek is fully booked.", "danger")
        return redirect(url_for("user.trek_details", trek_id=trek.id))

    booking = Booking(
        user_id=current_user.id, trek_id=trek.id,
        booking_date=date.today(), status="Booked",
    )
    trek.available_slots -= 1
    db.session.add(booking)
    db.session.commit()

    flash(f"You have booked {trek.name}.", "success")
    return redirect(url_for("user.bookings"))


@user_bp.route("/booking/<int:booking_id>/cancel", methods=["POST"])
def cancel_booking(booking_id):
    booking = Booking.query.filter_by(id=booking_id, user_id=current_user.id).first_or_404()
    if booking.status != "Booked":
        flash("Only active bookings can be cancelled.", "danger")
        return redirect(url_for("user.bookings"))

    booking.status = "Cancelled"
    trek = booking.trek
    if trek.available_slots < trek.total_slots:
        trek.available_slots += 1
    db.session.commit()
    flash("Booking cancelled.", "success")
    return redirect(url_for("user.bookings"))


@user_bp.route("/bookings")
def bookings():
    bookings = (
        Booking.query.filter_by(user_id=current_user.id)
        .order_by(Booking.id.desc())
        .all()
    )
    return render_template("user/bookings.html", bookings=bookings)


@user_bp.route("/history")
def history():
    bookings = (
        Booking.query.filter_by(user_id=current_user.id, status="Completed")
        .order_by(Booking.id.desc())
        .all()
    )
    return render_template("user/history.html", bookings=bookings)


@user_bp.route("/profile", methods=["GET", "POST"])
def profile():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        contact = request.form.get("contact", "").strip()
        password = request.form.get("password", "")

        if full_name:
            current_user.full_name = full_name
        current_user.contact = contact
        if password:
            if len(password) < 4:
                flash("Password must be at least 4 characters.", "danger")
                return redirect(url_for("user.profile"))
            current_user.set_password(password)

        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("user.profile"))

    return render_template("user/profile.html")
