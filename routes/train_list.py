
from flask import render_template, request
from flask import redirect, url_for, Blueprint
from flask import flash
from flask_login import login_required, current_user

from config import db
from models import User, Train, TrainList, Comment

bp = Blueprint("train_list", __name__)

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
    flash("Упражнение добавлено","success")
    return redirect(url_for("train_list.train_page", train_id=train.id))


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
    flash("Упражнение удалено", "success")

    return redirect(url_for("train_list.train_page", train_id=train_id))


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
    flash("Комментарий добавлен", "success")
    return redirect(url_for("train_list.train_page", train_id=train.id))