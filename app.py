

import os
from flask import Flask
from dotenv import load_dotenv

load_dotenv()

from models import db
from routes.dashboard_routes import dashboard_bp
from routes.webhook import webhook_bp


def create_app():
    app = Flask(__name__)

    app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///revy.db"
    )

    db.init_app(app)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(webhook_bp)

    with app.app_context():
        db.create_all()


    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)