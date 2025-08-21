from celery import Celery
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
jwt_blacklist = set()

celery = Celery("planner")


def init_celery(app):
    celery.conf.update(
        broker_url="redis://localhost:6379/0",
        result_backend="redis://localhost:6379/0",
        timezone="Asia/Tehran",
        enable_utc=False,
        task_time_limit=240,
        task_soft_time_limit= 180,
        task_always_eager=False,
        task_default_queue="default",
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        imports=("app.tasks.gpt_task",),
        broker_connection_retry_on_startup=True,
        task_track_started=True
    )

    class AppContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            from flask import current_app
            # Ensure we have an app context for db, current_app, etc.
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = AppContextTask
    return celery
