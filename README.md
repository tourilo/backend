# 📦 Flask Application

A simple Flask-based web application with SQLAlchemy for ORM and Flask-Migrate for handling database migrations. This project is configured to use environment variables and connects to a PostgreSQL database.

---

## 🚀 Features

- 🧩 Flask web framework
- 🗃️ SQLAlchemy ORM
- 🔄 Flask-Migrate for database migrations
- 🔐 Environment configuration with `python-dotenv`
- 🐘 PostgreSQL database support

---

## 📁 Project Structure


---

## 🛠️ Setup Instructions

### 1. Clone the repository

```bash

python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate

pip install -r requirements.txt

flask db init
flask db migrate -m "Initial migration"
flask db upgrade

python run.py
```

🧪 Testing
You can write and run tests using pytest or any testing framework of your choice.

