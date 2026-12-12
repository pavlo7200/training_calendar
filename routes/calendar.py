from datetime import date
import calendar
from flask import render_template, request
from flask import redirect, url_for, flash

from flask_login import login_required, current_user

from config import db
from models import User, Train
from flask import Blueprint
bp = Blueprint("calendar", __name__)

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

    flash("Тренировка добавлена", "success")
    return redirect(url_for("calendar.index", year=y, month=m))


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
    y, m = event.year, event.month
    if event.user_id != current_user.id:  # удаляет только владелец
        flash("Можно удалять только свои тренировки", "error")
        return redirect(url_for("calendar.index", year=y, month=m))
    db.session.delete(event)
    db.session.commit()
    flash("Тренировка удалена", "success")
    return redirect(url_for("calendar.index", year=y, month=m))
