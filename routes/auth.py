from flask import render_template, request,flash
from flask import redirect, url_for,Blueprint

from flask_login import login_user, logout_user

from config import  db
from models import User

bp  = Blueprint("auth", __name__, url_prefix="/auth")

@bp.route("/register", methods=["GET", "POST"])
def register():  # функция регистрации пользователя
    error = None
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        role = request.form.get("user_type") or "client"

        if not username or not password:
            error = "Введите логин и пароль"
        elif db.session.scalar(
                db.select(User).filter_by(username=username)) is not None:
            error = "Этот логин уже занят"
        else:
            user = User(username=username, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Вы зарегистрировались и вошли","success")
            return redirect(url_for("calendar.index"))
    return render_template("register.html", error=error)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        query = db.select(User).filter_by(username=username)
        user = db.session.scalar(query)
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("calendar.index"))
        error = "Неверный логин или пароль"

        return render_template("login.html", error=error)
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
