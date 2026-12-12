
from flask import render_template, request,flash
from flask import redirect, url_for,Blueprint

from flask_login import login_required, current_user

from config import  db
from models import User

bp = Blueprint("client_list", __name__)

@bp.route("/clients")
@login_required
def clients_page():
    if current_user.role != "trainer":
        return "Только тренер может управлять клиентами", 403

    clients = db.session.scalars(
        db.select(User).filter_by(trainer_id=current_user.id).order_by(User.username)
    ).all()

    return render_template("clients.html", clients=clients)


@bp.route("/trainer/add_client", methods=["POST"])
@login_required
def add_client():
    if current_user.role != "trainer":
        return "Только тренер может добавлять клиентов", 403

    username = (request.form.get("username") or "").strip()
    error = None

    if not username:
        error = "Введите ник клиента"
    else:
        client = db.session.scalar(
            db.select(User).filter_by(username=username, role="client")
        )

        if not client:
            error = "Клиент с таким ником не найден"
        elif client.trainer_id is not None:
            error = "У этого клиента уже есть тренер"

    if error:
        clients = db.session.scalars(
            db.select(User).filter_by(trainer_id=current_user.id).order_by(User.username)
        ).all()
        return render_template("clients.html", clients=clients, error=error)

    client.trainer_id = current_user.id
    db.session.commit()
    flash("Вы добавили клиента","success")
    return redirect(url_for("client_list.clients_page"))


@bp.route("/trainer/remove_client/<int:client_id>", methods=["POST"])
@login_required
def remove_client(client_id):
    if current_user.role != "trainer":
        return "Только тренер может откреплять клиентов", 403

    client = db.session.get(User, client_id)
    if not client or client.trainer_id != current_user.id:
        return "Клиент не найден или не ваш", 404

    client.trainer_id = None
    db.session.commit()
    flash("Вы открепили клиента", "success")
    return redirect(url_for("client_list.clients_page"))