# from flask import render_template, request
# from flask import redirect, url_for
#
# from flask_login import login_required, current_user
#
# from sqlalchemy import or_, and_
# from models import Message
#
# from config import app, db
# from models import User
#
#
# @app.route("/chat")
# @login_required
# def chat_home():
#     if current_user.role == "trainer":
#         clients = db.session.scalars(
#             db.select(User).filter_by(trainer_id=current_user.id).order_by(User.username)
#         ).all()
#         return render_template("chat_list.html", clients=clients)
#
#     if not current_user.trainer_id:
#         return "У вас пока не назначен тренер. Попросите тренера добавить вас.", 400
#
#     return redirect(url_for("chat_with", user_id=current_user.trainer_id))
#
#
# @app.route("/chat/<int:user_id>")
# @login_required
# def chat_with(user_id):
#     partner = db.session.get(User, user_id)
#     if not partner:
#         return "Пользователь не найден", 404
#
#     if current_user.role == "client":
#         if partner.id != current_user.trainer_id:
#             return "Нет доступа к этому чату", 403
#     else:
#         if partner.trainer_id != current_user.id:
#             return "Нет доступа к этому чату", 403
#
#     return render_template("chat.html", partner=partner)
#
#
# @app.route("/chat/<int:user_id>/messages")
# @login_required
# def chat_messages(user_id):
#     partner = db.session.get(User, user_id)
#     if not partner:
#         return "Пользователь не найден", 404
#
#     if current_user.role == "client":
#         if partner.id != current_user.trainer_id:
#             return "Нет доступа", 403
#     else:
#         if partner.trainer_id != current_user.id:
#             return "Нет доступа", 403
#
#     messages = db.session.scalars(
#         db.select(Message)
#         .filter(or_(
#             and_(Message.sender_id == current_user.id, Message.receiver_id == partner.id),
#             and_(Message.sender_id == partner.id, Message.receiver_id == current_user.id),
#         ))
#         .order_by(Message.created_at)
#     ).all()
#
#     return render_template(
#         "chat_messages.html", messages=messages, current_user=current_user
#     )
#
#
# @app.route("/chat/send/<int:receiver_id>", methods=["POST"])
# @login_required
# def send_message(receiver_id):
#     receiver = db.session.get(User, receiver_id)
#     if not receiver:
#         return "Получатель не найден", 404
#
#     if current_user.role == "client":
#         if receiver.id != current_user.trainer_id:
#             return "Нет доступа", 403
#     else:
#         if receiver.trainer_id != current_user.id:
#             return "Нет доступа", 403
#
#     text = (request.form.get("text") or "").strip()
#     if text:
#         db.session.add(Message(
#             sender_id=current_user.id,
#             receiver_id=receiver.id,
#             text=text,
#         ))
#         db.session.commit()
#
#     return redirect(url_for("chat_with", user_id=receiver.id))
