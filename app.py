from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import requests
import os

app = Flask(__name__)
app.config["SECRET_KEY"] = "kutubxona-maxfiy-kalit-2026"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///kutubxona.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# 1. KITOBLAR JADVALI
class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    quantity = db.Column(db.Integer, default=1)


# 2. O'QUVCHILAR JADVALI
class Reader(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)


# 3. KITOB BERISH VA QAYTARISH JADVALI
class Loan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey("book.id"), nullable=False)
    reader_id = db.Column(db.Integer, db.ForeignKey("reader.id"), nullable=False)
    loan_date = db.Column(db.Date, default=datetime.utcnow)
    return_date = db.Column(db.Date, nullable=True)
    returned = db.Column(db.Boolean, default=False)

    book = db.relationship("Book", backref="loans")
    reader = db.relationship("Reader", backref="loans")


# BOSH SAHIFA
@app.route("/")
def index():
    search = request.args.get("search", "").strip()

    books_query = Book.query
    if search:
        books_query = books_query.filter(
            db.or_(
                Book.title.ilike(f"%{search}%"),
                Book.author.ilike(f"%{search}%"),
                Book.category.ilike(f"%{search}%")
            )
        )

    books = books_query.order_by(Book.id.desc()).all()
    readers = Reader.query.order_by(Reader.id.desc()).all()
    loans = Loan.query.order_by(Loan.id.desc()).all()

    return render_template(
        "index.html",
        books=books,
        readers=readers,
        loans=loans,
        search=search
    )


# KITOB QO'SHISH
@app.route("/book/add", methods=["POST"])
def add_book():
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    category = request.form.get("category", "").strip()
    quantity = request.form.get("quantity", "1")

    if not title or not author or not category:
        flash("Barcha kitob maydonlarini to'ldiring!", "error")
        return redirect(url_for("index"))

    try:
        quantity = int(quantity)
        if quantity < 0:
            raise ValueError
    except ValueError:
        flash("Kitob soni manfiy bo'lmasligi va butun son bo'lishi kerak!", "error")
        return redirect(url_for("index"))

    db.session.add(Book(
        title=title,
        author=author,
        category=category,
        quantity=quantity
    ))
    db.session.commit()
    flash("Kitob muvaffaqiyatli qo'shildi!", "success")
    return redirect(url_for("index"))


# KITOBNI O'CHIRISH
@app.route("/book/delete/<int:book_id>", methods=["POST"])
def delete_book(book_id):
    book = db.get_or_404(Book, book_id)

    if book.loans:
        flash("Bu kitobga bog'langan berish yozuvlari mavjud. Avval ularni tekshiring.", "error")
    else:
        db.session.delete(book)
        db.session.commit()
        flash("Kitob o'chirildi!", "success")

    return redirect(url_for("index"))


# O'QUVCHI QO'SHISH
@app.route("/reader/add", methods=["POST"])
def add_reader():
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()

    if not full_name or not phone:
        flash("O'quvchi ismi va telefonini kiriting!", "error")
        return redirect(url_for("index"))

    db.session.add(Reader(full_name=full_name, phone=phone))
    db.session.commit()
    flash("O'quvchi qo'shildi!", "success")
    return redirect(url_for("index"))


# O'QUVCHINI O'CHIRISH
@app.route("/reader/delete/<int:reader_id>", methods=["POST"])
def delete_reader(reader_id):
    reader = db.get_or_404(Reader, reader_id)

    if reader.loans:
        flash("Bu o'quvchiga bog'langan yozuvlar mavjud. Avval ularni tekshiring.", "error")
    else:
        db.session.delete(reader)
        db.session.commit()
        flash("O'quvchi o'chirildi!", "success")

    return redirect(url_for("index"))


# KITOB BERISH
@app.route("/loan/add", methods=["POST"])
def add_loan():
    book_id = request.form.get("book_id", type=int)
    reader_id = request.form.get("reader_id", type=int)

    book = db.session.get(Book, book_id) if book_id else None
    reader = db.session.get(Reader, reader_id) if reader_id else None

    if not book or not reader:
        flash("Kitob va o'quvchini to'g'ri tanlang!", "error")
    elif book.quantity <= 0:
        flash("Ushbu kitob hozir mavjud emas!", "error")
    else:
        book.quantity -= 1
        loan = Loan(book_id=book.id, reader_id=reader.id)
        db.session.add(loan)
        db.session.commit()
        flash("Kitob o'quvchiga berildi!", "success")

    return redirect(url_for("index"))

# MIKROSERVIS ORQALI KITOB QAYTARISH ESLATMASI
@app.route("/loan/reminder/<int:loan_id>", methods=["POST"])
def send_reminder(loan_id):
    loan = db.get_or_404(Loan, loan_id)

    if loan.returned:
        flash("Bu kitob allaqachon qaytarilgan!", "error")
        return redirect(url_for("index"))

    data = {
        "reader": loan.reader.full_name,
        "book": loan.book.title,
        "return_date": "2026-12-15"
    }

    try:
        response = requests.post(
            "https://kutubxona-eslatma.onrender.com/reminder",
            json=data,
            timeout=90
        )
        response.raise_for_status()
        result = response.json()
        flash("Mikroservis: " + result["message"], "success")

    except requests.RequestException as e:
        flash("Mikroservis bilan bog'lanib bo'lmadi: " + str(e), "error")

    return redirect(url_for("index"))

# KITOBNI QAYTARISH
@app.route("/loan/return/<int:loan_id>", methods=["POST"])
def return_loan(loan_id):
    loan = db.get_or_404(Loan, loan_id)

    if not loan.returned:
        loan.returned = True
        loan.return_date = datetime.utcnow().date()
        loan.book.quantity += 1
        db.session.commit()
        flash("Kitob qaytarildi!", "success")
    else:
        flash("Bu kitob avval qaytarilgan!", "error")

    return redirect(url_for("index"))


# MA'LUMOTLAR BAZASINI YARATISH
with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
