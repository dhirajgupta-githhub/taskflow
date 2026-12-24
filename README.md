# TaskFlow

A task manager web app where each user has their own private task list.

**Live demo:** https://taskflow-mj7r.onrender.com/login?next=%2F

The demo runs on a free server, so the first load can take about a minute. Demo accounts are cleared from time to time.

## Features

- Register, log in and log out, with hashed passwords
- Add, edit, complete and delete tasks
- High, medium and low priority
- Due dates, with overdue tasks shown in red
- Tasks sorted by due date, then priority
- Users can only see and change their own tasks
- Works on phones and laptops

## Built with

Python, Flask, SQLAlchemy, SQLite, Flask-Login, HTML and CSS. Deployed on Render.

## Run it on your computer

These commands are for Windows:

```
git clone https://github.com/dhirajguptatech/taskflow.git
cd taskflow
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000