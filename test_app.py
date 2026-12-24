import os
from datetime import date, timedelta

# Use a temporary in-memory database, so tests never touch real data
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest

from app import Task, User, app, db


@pytest.fixture(autouse=True)
def clean_database():
    with app.app_context():
        db.drop_all()
        db.create_all()


@pytest.fixture
def client():
    return app.test_client()


@pytest.fixture
def user(client):
    register(client, "asha")
    return client


def register(client, username, password="password1"):
    return client.post("/register", follow_redirects=True,
                       data={"username": username, "password": password})


def login(client, username, password):
    return client.post("/login", follow_redirects=True,
                       data={"username": username, "password": password})


def add_task(client, title, priority="Medium", due_date=""):
    return client.post("/tasks/add", follow_redirects=True,
                       data={"title": title, "priority": priority,
                             "due_date": due_date})


def first_task():
    with app.app_context():
        return Task.query.first()


# Accounts

def test_home_needs_login(client):
    response = client.get("/")
    assert response.status_code == 302
    assert "/login" in response.location


def test_register_logs_you_in(client):
    assert "Welcome, asha" in register(client, "asha").text


def test_short_password_is_rejected(client):
    assert "at least 8 characters" in register(client, "asha", "short").text


def test_duplicate_username_is_rejected(user):
    assert "already taken" in register(app.test_client(), "asha").text


def test_password_is_stored_hashed(user):
    with app.app_context():
        assert User.query.first().password_hash != "password1"


def test_login_with_correct_password(user):
    page = login(app.test_client(), "asha", "password1")
    assert "Welcome, asha" in page.text


def test_login_with_wrong_password(user):
    page = login(app.test_client(), "asha", "wrongpass")
    assert "Wrong username or password" in page.text


def test_logout(user):
    user.get("/logout")
    assert user.get("/").status_code == 302


# Tasks

def test_add_task(user):
    assert "Buy milk" in add_task(user, "Buy milk").text


def test_blank_task_is_not_added(user):
    add_task(user, "   ")
    assert first_task() is None


def test_unknown_priority_becomes_medium(user):
    add_task(user, "Buy milk", priority="Urgent")
    assert first_task().priority == "Medium"


def test_edit_task(user):
    add_task(user, "Buy milk")
    user.post("/tasks/1/edit", data={"title": "Buy bread", "priority": "High",
                                     "due_date": "2030-01-15"})
    task = first_task()
    assert task.title == "Buy bread"
    assert task.priority == "High"
    assert task.due_date == date(2030, 1, 15)


def test_edit_page_shows_task(user):
    add_task(user, "Buy milk")
    assert "Buy milk" in user.get("/tasks/1/edit").text


def test_mark_done_and_undo(user):
    add_task(user, "Buy milk")
    user.post("/tasks/1/toggle")
    assert first_task().done is True
    user.post("/tasks/1/toggle")
    assert first_task().done is False


def test_delete_task(user):
    add_task(user, "Buy milk")
    user.post("/tasks/1/delete")
    assert first_task() is None


def test_past_due_date_is_overdue(user):
    yesterday = date.today() - timedelta(days=1)
    assert "Overdue" in add_task(user, "Late", due_date=str(yesterday)).text


def test_tasks_are_sorted_by_due_date(user):
    add_task(user, "Second", due_date="2030-02-01")
    page = add_task(user, "First", due_date="2030-01-01").text
    assert page.index("First") < page.index("Second")


def test_cannot_touch_another_users_task(user):
    add_task(user, "Private task")
    other = app.test_client()
    register(other, "ravi")
    assert "Private task" not in other.get("/").text
    assert other.get("/tasks/1/edit").status_code == 404
    assert other.post("/tasks/1/toggle").status_code == 404
    assert other.post("/tasks/1/delete").status_code == 404