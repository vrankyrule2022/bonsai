from urllib.parse import quote_plus

SECRET_KEY = "change-this-to-a-long-random-string"

DB_USER = "root"
DB_PASSWORD = quote_plus("Mysql@265254")
DB_HOST = "localhost"
DB_NAME = "mydb"

SQLALCHEMY_DATABASE_URI = (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}"
)

SQLALCHEMY_TRACK_MODIFICATIONS = False