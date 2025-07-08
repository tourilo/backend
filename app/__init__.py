from flask import Flask
from flask_cors import CORS

from app.models.user import User
from app.routes.question.question_routes import question_bp
from app.routes.user.user_routes import user_bp
from app.routes.examination.examination_routes import examination_bp
from .extensions import db, migrate, jwt
from .models import user


def create_app():
    app = Flask(__name__)
    app.config.from_object('config.Config')

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    # Register blueprints
    app.register_blueprint(user_bp)
    app.register_blueprint(question_bp)
    app.register_blueprint(examination_bp)

    # Enable CORS
    CORS(app,
         origins=["http://localhost:3000"],
         methods=["GET", "POST", "PUT", "DELETE"],
         allow_headers=["Authorization", "Content-Type"])

    with app.app_context():
        if not User.query.filter_by(username="manager").first():
            manager_user = User(username="manager", role="manager")
            manager_user.set_password("manager")
            db.session.add(manager_user)
            db.session.commit()

    return app
