import os
import click
from flask import Flask
from dotenv import load_dotenv
from flask.cli import with_appcontext

load_dotenv()

from models import db, Admin
from routes.dashboard_routes import dashboard_bp
from routes.webhook import webhook_bp
from routes.waha_webhook import waha_bp

def create_app():
    app = Flask(__name__)

    app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///revy.db"
    )

    db.init_app(app)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(webhook_bp)
    app.register_blueprint(waha_bp)

    with app.app_context():
        db.create_all()

    return app


app = create_app()


@app.cli.command("create-admin")
@click.option("--username", prompt=True)
@click.option("--password", prompt=True, hide_input=True)
@with_appcontext
def create_admin(username, password):
    existing = Admin.query.filter_by(username=username).first()
    if existing:
        print("Admin already exists")
        return
    admin = Admin(username=username, password=password)
    db.session.add(admin)
    db.session.commit()
    print("Admin created successfully")


@app.cli.command("delete-admin")
@click.option("--username", prompt=True)
@with_appcontext
def delete_admin(username):
    admin = Admin.query.filter_by(username=username).first()
    if not admin:
        print("Admin not found")
        return
    db.session.delete(admin)
    db.session.commit()
    print("Admin deleted successfully")


@app.cli.command("list-admins")
@with_appcontext
def list_admins():
    admins = Admin.query.all()
    if not admins:
        print("No admins found")
        return
    for a in admins:
        print(f"ID: {a.id} | Username: {a.username} | Created: {a.created_at}")


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=1519)