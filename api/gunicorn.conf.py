import app as application

bind = "0.0.0.0:5000"
workers = 2
accesslog = "-"


def on_starting(server):
    application.wait_for_db()
