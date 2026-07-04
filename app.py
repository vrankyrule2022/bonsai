from flask import Flask

from config import *
from extensions import db, bcrypt

app = Flask(__name__)

app.secret_key = SECRET_KEY

app.config["SQLALCHEMY_DATABASE_URI"] = SQLALCHEMY_DATABASE_URI
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = SQLALCHEMY_TRACK_MODIFICATIONS

db.init_app(app)
bcrypt.init_app(app)

with app.app_context():
    import models

import routes

