from flask import Flask
from flask_cors import CORS

from app.models.user import User
from app.routes.question.question_routes import question_bp
from app.routes.user.user_routes import user_bp
from app.routes.tour.tour_routes import tour_bp
from app.routes.plan.plan_routes import plan_bp
from app.routes.contact_message.contact_message_routes import contact_bp
from app.routes.examination.examination_routes import examination_bp
from .extensions import db, migrate, jwt, init_celery
from .models import user
from .routes.answer.answer_routes import answers_bp
from .routes.comment.comment_routes import comment_bp
from .routes.destination.destination_routes import destination_bp
from .routes.media.media_routes import media_bp
from .routes.page.page_routes import home_page_bp
from .routes.notification.notification_routes import notification_bp
from .routes.prompt.prompt_routes import prompt_bp
from .routes.rating.rating_routes import ratings_bp
from .routes.ticket.ticket_routes import ticket_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object('config.Config')

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    # Bind Celery to this app
    init_celery(app)

    # Register blueprints
    app.register_blueprint(user_bp)
    app.register_blueprint(question_bp)
    app.register_blueprint(examination_bp)
    app.register_blueprint(tour_bp)
    app.register_blueprint(plan_bp)
    app.register_blueprint(contact_bp)
    app.register_blueprint(home_page_bp)
    app.register_blueprint(notification_bp)
    app.register_blueprint(ticket_bp)
    app.register_blueprint(answers_bp)
    app.register_blueprint(prompt_bp)
    app.register_blueprint(destination_bp)
    app.register_blueprint(media_bp)
    app.register_blueprint(comment_bp)
    app.register_blueprint(ratings_bp)

    # Enable CORS
    CORS(app,
         origins=["https://tourilo.co", "www.tourilo.co", "https://www.tourilo.co"],
         methods=["GET", "POST", "PUT", "DELETE"],
         allow_headers=["Authorization", "Content-Type"])

    return app
