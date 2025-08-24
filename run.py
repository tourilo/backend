import os

from dotenv import load_dotenv
from app.extensions import celery
from app import create_app
from app.extensions import db
from app.models.user import User

load_dotenv()

app = create_app()

# with app.app_context():
#     if not User.query.filter_by(username="09924664362").first():
#         manager_user = User(username="09924664362", role="manager")
#         manager_user.set_password("12345678")
#         db.session.add(manager_user)
#         db.session.commit()

if __name__ == '__main__':
    port = int(os.getenv('FLASK_RUN_PORT', 5000))
    app.run(debug=os.getenv('FLASK_ENV') == 'development', port=port)
