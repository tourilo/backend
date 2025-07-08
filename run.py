import os

from dotenv import load_dotenv

from app import create_app

load_dotenv()

app = create_app()


if __name__ == '__main__':
    port = int(os.getenv('FLASK_RUN_PORT', 5000))
    app.run(debug=os.getenv('FLASK_ENV') == 'development', port=port)

