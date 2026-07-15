from flask import (
    Blueprint, render_template, redirect, url_for, request, flash, abort,
)
from flask_login import current_user

from extensions import db
from models import Trek, Booking

staff_bp = Blueprint("staff", __name__, url_prefix="/staff")


@staff_bp.before_request
def require_staff():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    if current_user.role != "staff":
        abort(403)
    if current_user.status != "approved":
        # pending or blacklisted staff cannot use the dashboard
        abort(403)


@staff_bp.route("/dashboard")
def dashboard():
    treks = Trek.query.filter_by(assigned_staff_id=current_user.id).order_by(Trek.id).all()

    total_participants = 0
    for t in treks:
        t.participant_count = Booking.query.filter_by(trek_id=t.id, status="Booked").count()
        total_participants += t.participant_count

    open_treks = sum(1 for t in treks if t.status == "Open")

    return render_template(
        "staff/dashboard.html",
        treks=treks,
        assigned_count=len(treks),
        total_participants=total_participants,
        open_treks=open_treks,
    )


@staff_bp.route("/trek/<int:trek_id>", methods=["GET", "POST"])
def manage_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    # only the assigned staff member may manage the trek
    if trek.assigned_staff_id != current_user.id:
        abort(403)

    if request.method == "POST":
        action = request.form.get("action")

        if action == "update":
            available = request.form.get("available_slots", type=int)
            status = request.form.get("status")
            if available is not None:
                trek.available_slots = max(0, min(available, trek.total_slots))
            if status in ("Open", "Closed"):
                trek.status = status
            db.session.commit()
            flash("Trek details updated.", "success")

        elif action == "start":
            trek.status = "Started"
            db.session.commit()
            flash("Trek marked as started.", "success")

        elif action == "complete":
            trek.status = "Completed"
            Booking.query.filter_by(trek_id=trek.id, status="Booked").update(
                {"status": "Completed"}
            )
            db.session.commit()
            flash("Trek marked as completed. Participant bookings updated.", "success")

        return redirect(url_for("staff.manage_trek", trek_id=trek.id))

    participants = (
        Booking.query.filter_by(trek_id=trek.id)
        .filter(Booking.status != "Cancelled")
        .order_by(Booking.id)
        .all()
    )
    return render_template("staff/manage_trek.html", trek=trek, participants=participants)
