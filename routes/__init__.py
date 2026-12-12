from routes import auth,calendar, chat
from routes import client_list, train_list,errors


blueprints = [auth.bp, calendar.bp, chat.bp, client_list.bp, train_list.bp, errors.bp]