import uuid
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db

user_favorite_plans = db.Table(
    'user_favorite_plans',
    db.Column('user_id', db.String(36), db.ForeignKey('user.id')),
    db.Column('plan_id', db.String(36), db.ForeignKey('plan.id'))
)

user_entity_ratings = db.Table(
    "user_entity_ratings",
    db.Column("user_id", db.String(36), db.ForeignKey("user.id"), primary_key=True),
    db.Column("entity_id", db.String(36), nullable=False, primary_key=True),
    db.Column("entity_type", db.String(50), nullable=False, primary_key=True),
    db.Column("rating", db.Integer, nullable=False, default=0)
)

user_favorite_tours = db.Table(
    'user_favorite_tours',
    db.Column('user_id', db.String(36), db.ForeignKey('user.id')),
    db.Column('tour_id', db.String(36), db.ForeignKey('tour.id'))
)


class User(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(100), nullable=False, unique=True)
    password_hash = db.Column(db.String(200), nullable=True)
    first_name = db.Column(db.String(100), nullable=True)
    last_name = db.Column(db.String(100), nullable=True)
    birthday = db.Column(db.Date, nullable=True)  # Changed to Date type for better date handling
    gender = db.Column(db.String(20), nullable=True)  # e.g., 'male', 'female', 'other'
    email = db.Column(db.String(100), nullable=True)
    role = db.Column(db.String(100), nullable=False)
    profile_image = db.Column(db.String(300), nullable=True)

    favorite_plans = db.relationship("Plan", secondary=user_favorite_plans, backref="liked_by_users")
    favorite_tours = db.relationship("Tour", secondary=user_favorite_tours, backref="liked_by_users")

    tickets = db.relationship("Ticket", backref="user", cascade="all, delete-orphan")

    def set_password(self, password):
        if password:
            self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        if self.password_hash:
            return check_password_hash(self.password_hash, password)
        return False

    def __repr__(self):
        return f"<User {self.username} ({self.role}) - ID: {self.id}>"

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "birthday": self.birthday.isoformat() if self.birthday else None,
            "gender": self.gender,
            "email": self.email,
            "role": self.role
        }
