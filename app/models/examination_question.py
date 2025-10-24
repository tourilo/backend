from app.extensions import db

examination_question = db.Table(
    "examination_question",
    db.Column(
        "examination_id",
        db.String(36),
        db.ForeignKey("examination.id"),
        primary_key=True,
    ),
    db.Column(
        "question_id",
        db.String(36),
        db.ForeignKey("question.id"),
        primary_key=True,
    ),
    db.Column("order_number", db.Integer, nullable=True),
)
