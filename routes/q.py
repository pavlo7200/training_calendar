from datetime import date
import calendar
from flask import render_template, request
from flask import redirect, url_for

from flask_login import login_required, current_user

from config import app, db
from models import User, Train
from flask import Blueprint
bp = Blueprint("q", __name__)

MONTHS = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]

WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


@bp.route("/")
@login_required
def index():
    today = date.today()
    year = request.args.get("year", default=today.year, type=int)
    month = request.args.get("month", default=today.month, type=int)
    selected_date = request.args.get("date")
    weeks = calendar.monthcalendar(year, month)
    weekend_days = {
        day
        for week in weeks
        for day in week
        if day != 0 and calendar.weekday(year, month, day) >= 5
    }
    if current_user.role == "trainer":
        client_ids = db.session.scalars(
            db.select(User.id).filter_by(trainer_id=current_user.id)
        ).all()
        if client_ids:
            rows = (Train.query
                    .filter(Train.user_id.in_(client_ids), Train.year == year, Train.month == month)
                    .order_by(Train.day, Train.time)
                    .all())
        else:
            rows = []
        rows += ((Train.query
                  .filter_by(user_id=current_user.id, year=year, month=month)
                  .order_by(Train.day, Train.time)
                  .all()))
    else:
        rows = (Train.query
                .filter_by(user_id=current_user.id, year=year, month=month)
                .order_by(Train.day, Train.time)
                .all())
    usernames = {}
    for u in db.session.scalars(db.select(User)).all():
        usernames[u.id] = u.username

    events = {}
    for e in rows:
        events.setdefault(e.day, []).append(
            (e.time, e.title, e.id, usernames.get(e.user_id, "—"), e.user_id)
        )

    prev_y, prev_m = (year - 1, 12) if month == 1 else (year, month - 1)
    next_y, next_m = (year + 1, 1) if month == 12 else (year, month + 1)

    return render_template(
        "calendar.html",
        weeks=weeks,
        year=year,
        month=month,
        month_name=MONTHS[month - 1],
        weekdays=WEEKDAYS,
        prev=(prev_y, prev_m),
        next=(next_y, next_m),
        events=events,
        today=today,
        selected_date=selected_date,
        is_trainer=(current_user.role == "trainer"),
        weekend_days=weekend_days,
    )


@bp.route("/add_training_day", methods=["POST"])
@login_required
def add_event():
    date_str = request.form.get("date")
    time_str = request.form.get("time")
    title = (request.form.get("title") or "").strip()

    if not date_str or not time_str or not title:
        return "Время и название события обязательны", 400

    try:
        d, m, y = map(int, date_str.split("."))
    except ValueError:
        return "Некорректная дата", 400

    db.session.add(Train(year=y, month=m, day=d, time=time_str, title=title, user_id=current_user.id))
    db.session.commit()

    return redirect(url_for("q.index", year=y, month=m))


@bp.route("/delete", methods=["POST"])  # удаление записи в календаре
@login_required
def delete_event():
    event_id = request.form.get("event_id")

    if not event_id:
        return "Не указан ID события", 400

    try:
        event_id = int(event_id)
    except ValueError:
        return "Некорректный ID", 400

    event = db.session.get(Train, event_id)

    if not event:
        return "Событие не найдено", 404

    if event.user_id != current_user.id:  # удаляет только владелец
        return "Можно удалять только свои тренировки"
    y, m = event.year, event.month
    db.session.delete(event)
    db.session.commit()
    return redirect(url_for("q.index", year=y, month=m))


from flask import render_template, request
from flask import redirect, url_for

from flask_login import login_required, current_user

from sqlalchemy import or_, and_
from models import Message

from config import app, db
from models import User


@bp.route("/chat")
@login_required
def chat_home():
    if current_user.role == "trainer":
        clients = db.session.scalars(
            db.select(User).filter_by(trainer_id=current_user.id).order_by(User.username)
        ).all()
        return render_template("chat_list.html", clients=clients)

    if not current_user.trainer_id:
        return "У вас пока не назначен тренер. Попросите тренера добавить вас.", 400

    return redirect(url_for("q.chat_with", user_id=current_user.trainer_id))


@bp.route("/chat/<int:user_id>")
@login_required
def chat_with(user_id):
    partner = db.session.get(User, user_id)
    if not partner:
        return "Пользователь не найден", 404

    if current_user.role == "client":
        if partner.id != current_user.trainer_id:
            return "Нет доступа к этому чату", 403
    else:
        if partner.trainer_id != current_user.id:
            return "Нет доступа к этому чату", 403

    return render_template("chat.html", partner=partner)


@bp.route("/chat/<int:user_id>/messages")
@login_required
def chat_messages(user_id):
    partner = db.session.get(User, user_id)
    if not partner:
        return "Пользователь не найден", 404

    if current_user.role == "client":
        if partner.id != current_user.trainer_id:
            return "Нет доступа", 403
    else:
        if partner.trainer_id != current_user.id:
            return "Нет доступа", 403

    messages = db.session.scalars(
        db.select(Message)
        .filter(or_(
            and_(Message.sender_id == current_user.id, Message.receiver_id == partner.id),
            and_(Message.sender_id == partner.id, Message.receiver_id == current_user.id),
        ))
        .order_by(Message.created_at)
    ).all()

    return render_template(
        "chat_messages.html", messages=messages, current_user=current_user
    )


@bp.route("/chat/send/<int:receiver_id>", methods=["POST"])
@login_required
def send_message(receiver_id):
    receiver = db.session.get(User, receiver_id)
    if not receiver:
        return "Получатель не найден", 404

    if current_user.role == "client":
        if receiver.id != current_user.trainer_id:
            return "Нет доступа", 403
    else:
        if receiver.trainer_id != current_user.id:
            return "Нет доступа", 403

    text = (request.form.get("text") or "").strip()
    if text:
        db.session.add(Message(
            sender_id=current_user.id,
            receiver_id=receiver.id,
            text=text,
        ))
        db.session.commit()

    return redirect(url_for("q.chat_with", user_id=receiver.id))
from flask import render_template, request
from flask import redirect, url_for

from flask_login import login_required, current_user

from config import app, db
from models import User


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
    return redirect(url_for("q.clients_page"))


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
    return redirect(url_for("q.clients_page"))
from flask import render_template, request
from flask import redirect, url_for

from flask_login import login_required, current_user

from config import app, db
from models import User, Train, TrainList, Comment


@bp.route("/train/<int:train_id>")
@login_required
def train_page(train_id):  # страница конкретной тренировки
    train = db.session.get(Train, train_id)
    user = db.session.get(User, train.user_id)
    if not train:
        return "Тренировка не найдена", 404

    if current_user.role != "trainer" and train.user_id != current_user.id:
        return "Нет доступа к этой тренировке", 403

    exercises = db.session.scalars(
        db.select(TrainList).filter_by(train_id=train.id).order_by(TrainList.id)
    ).all()
    comments = db.session.scalars(
        db.select(Comment).filter_by(train_id=train.id).order_by(Comment.created_at)
    ).all()

    return render_template(
        "training_list.html",
        train=train,
        user=user,
        exercises=exercises,
        comments=comments,
        is_owner=(train.user_id == current_user.id),
        is_trainer=(current_user.role == "trainer"),
    )


@bp.route("/add_training", methods=["POST"])  # добавляет упражнение в тренировку
@login_required
def add_training():
    train_id_str = request.form.get("train_id")
    name_of_exercise = (request.form.get("name_of_exercise") or "").strip()
    sets_str = request.form.get("sets")
    reps_str = request.form.get("reps")
    kg_str = request.form.get("kg")

    if not train_id_str or not name_of_exercise or not sets_str or not reps_str or not kg_str:
        return "Нет данных об упражнении", 400

    train = db.session.get(Train, int(train_id_str))
    if not train:
        return "Тренировка не найдена", 404
    if current_user.role != "trainer" and train.user_id != current_user.id:
        return "Это не ваша тренировка", 403

    try:
        sets = int(sets_str)
        reps = int(reps_str)
        kg = int(kg_str)
    except ValueError:
        return "Подходы, повторения и вес должны быть числами", 400

    if sets <= 0 or reps <= 0 or kg <= 0:
        return "Числа должны быть больше нуля", 400

    db.session.add(TrainList(
        name_of_exercise=name_of_exercise,
        sets=sets,
        reps=reps,
        kg=kg,
        train_id=train.id,
        user_id=current_user.id,
    ))
    db.session.commit()

    return redirect(url_for("q.train_page", train_id=train.id))


@bp.route("/delete_exercise", methods=["POST"])  # удаление упражнения
@login_required
def delete_exercise():
    exercise_id = request.form.get("exercise_id")

    if not exercise_id:
        return "Не указан ID упражнения", 400

    try:
        exercise_id = int(exercise_id)
    except ValueError:
        return "Некорректный ID", 400

    exercise = db.session.get(TrainList, exercise_id)

    if not exercise:
        return "Упражнение не найдено", 404
    if exercise.train.user_id != current_user.id:  # можно удалять только из своей тренировки
        return "Можно удалять только из своей тренировки", 403

    train_id = exercise.train_id
    db.session.delete(exercise)
    db.session.commit()

    return redirect(url_for("q.train_page", train_id=train_id))


@bp.route("/add_comment", methods=["POST"])  # комментарий тренера к тренировке
@login_required
def add_comment():
    if current_user.role != "trainer":
        return "Комментировать может только тренер", 403

    train_id = request.form.get("train_id")
    text = (request.form.get("text") or "").strip()
    if not train_id or not text:
        return "Нужен ID тренировки и текст комментария", 400

    train = db.session.get(Train, int(train_id))
    if not train:
        return "Тренировка не найдена", 404

    db.session.add(Comment(train_id=train.id, author_id=current_user.id, text=text))
    db.session.commit()
    return redirect(url_for("q.train_page", train_id=train.id))
