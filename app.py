import os
from datetime import date

from flask import (Flask, abort, flash, redirect, render_template, request,
                   url_for)
from flask_login import (LoginManager, UserMixin, current_user, login_required,
                         login_user, logout_user)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///tasks.db")

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

PRIORITIES = ["High", "Medium", "Low"]


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    done = db.Column(db.Boolean, default=False, nullable=False)
    priority = db.Column(db.String(10), default="Medium", nullable=False)
    due_date = db.Column(db.Date)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    @property
    def overdue(self):
        return (not self.done and self.due_date is not None
                and self.due_date < date.today())


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.route("/")
@login_required
def home():
    tasks = Task.query.filter_by(user_id=current_user.id).all()
    # Unfinished first, then earliest due date, then highest priority
    tasks.sort(key=lambda t: (t.done, t.due_date or date.max,
                              PRIORITIES.index(t.priority)))
    return render_template("home.html", tasks=tasks, priorities=PRIORITIES)


def get_my_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None or task.user_id != current_user.id:
        abort(404)
    return task


def save_form_to(task):
    """Copy the submitted form into a task. Returns False if it has no title."""
    title = request.form["title"].strip()
    if not title:
        return False
    task.title = title[:200]
    priority = request.form.get("priority")
    task.priority = priority if priority in PRIORITIES else "Medium"
    try:
        task.due_date = date.fromisoformat(request.form.get("due_date", ""))
    except ValueError:
        task.due_date = None
    return True


@app.route("/tasks/add", methods=["POST"])
@login_required
def add_task():
    task = Task(user_id=current_user.id)
    if save_form_to(task):
        db.session.add(task)
        db.session.commit()
    return redirect(url_for("home"))


@app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit_task(task_id):
    task = get_my_task(task_id)
    if request.method == "POST":
        if save_form_to(task):
            db.session.commit()
        return redirect(url_for("home"))
    return render_template("edit.html", task=task, priorities=PRIORITIES)


@app.route("/tasks/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle_task(task_id):
    task = get_my_task(task_id)
    task.done = not task.done
    db.session.commit()
    return redirect(url_for("home"))


@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    db.session.delete(get_my_task(task_id))
    db.session.commit()
    return redirect(url_for("home"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        if not username or len(password) < 8:
            flash("Enter a username and a password of at least 8 characters.")
        elif User.query.filter_by(username=username).first():
            flash("That username is already taken.")
        else:
            user = User(username=username,
                        password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            login_user(user)
            return redirect(url_for("home"))
    return render_template("auth.html", title="Register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(
            username=request.form["username"].strip()).first()
        if user and check_password_hash(user.password_hash,
                                        request.form["password"]):
            login_user(user)
            return redirect(url_for("home"))
        flash("Wrong username or password.")
    return render_template("auth.html", title="Login")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)