"""
dashboard_auth.py
"""

from functools import wraps
from flask import session, redirect, url_for


def login_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("dashboard.login"))
        return view_func(*args, **kwargs)
    return wrapper