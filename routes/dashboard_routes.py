"""
routes/dashboard_routes.py
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from dashboard_auth import login_required
from models import Admin
from software_services.Admin_service import AdminService
from software_services.service_service import ServiceService
from software_services.about_service import AboutService
from software_services.booking_service import BookingService


dashboard_bp = Blueprint("dashboard", __name__)


# ── Signup (بيشتغل بس لو مفيش admin موجود أصلاً) ──────────────────────────
@dashboard_bp.route("/signup", methods=["GET", "POST"])
def signup():
    # لو فيه admin موجود بالفعل، امنع الوصول للصفحة خالص
    if Admin.query.first():
        flash("الادمن موجود بالفعل، سجل دخولك من هنا", "error")
        return redirect(url_for("dashboard.login"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            flash("لازم تكتب اسم مستخدم وكلمة مرور", "error")
            return render_template("signup.html")

        admin, message = AdminService.create_admin(username, password)

        if not admin:
            flash(message, "error")
            return render_template("signup.html")

        flash("تم إنشاء الحساب بنجاح، سجل دخولك دلوقتي", "success")
        return redirect(url_for("dashboard.login"))

    return render_template("signup.html")


# ── Login ────────────────────────────────────────────────────────────────
@dashboard_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        admin, message = AdminService.authenticate(username, password)

        if not admin:
            flash(message, "error")
            return render_template("login.html")

        session["admin_id"] = admin.id
        return redirect(url_for("dashboard.about"))

    return render_template("login.html")


@dashboard_bp.route("/logout")
def logout():
    session.pop("admin_id", None)
    return redirect(url_for("dashboard.login"))


# ── About (أول صفحة بعد الدخول) ───────────────────────────────────────────
@dashboard_bp.route("/", methods=["GET", "POST"])
@login_required
def about():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        about_text = request.form.get("about_text", "").strip()

        if title and about_text:
            AboutService.update_about(title, about_text)
            flash("تم حفظ المحتوى بنجاح", "success")
        else:
            flash("لازم تكتب العنوان والوصف", "error")

        return redirect(url_for("dashboard.about"))

    about_content = AboutService.get_about()
    return render_template(
        "about.html",
        title=about_content.title,
        about_text=about_content.about_text,
    )


# ── Services ──────────────────────────────────────────────────────────────
@dashboard_bp.route("/services", methods=["GET", "POST"])
@login_required
def services():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if name and description:
            ServiceService.create_service(name, description)
            flash("تم إضافة الخدمة بنجاح", "success")
        else:
            flash("لازم تكتب اسم ووصف للخدمة", "error")

        return redirect(url_for("dashboard.services"))

    all_services = ServiceService.get_all_services()
    return render_template("services.html", services=all_services)


@dashboard_bp.route("/services/<int:service_id>/edit", methods=["POST"])
@login_required
def edit_service(service_id):
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    updated = ServiceService.update_service(service_id, name=name, description=description)

    if updated:
        flash("تم تحديث الخدمة بنجاح", "success")
    else:
        flash("الخدمة غير موجودة", "error")

    return redirect(url_for("dashboard.services"))


@dashboard_bp.route("/services/<int:service_id>/delete", methods=["POST"])
@login_required
def delete_service(service_id):
    deleted = ServiceService.delete_service(service_id)

    if deleted:
        flash("تم حذف الخدمة", "success")
    else:
        flash("الخدمة غير موجودة", "error")

    return redirect(url_for("dashboard.services"))


@dashboard_bp.route("/bookings")
@login_required
def bookings():
    all_bookings = BookingService.get_all_bookings()
    return render_template("bookings.html", bookings=all_bookings)