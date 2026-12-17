import os
from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone
from ocrprocessor import processOCR
from werkzeug.utils import secure_filename
from processSearch import processVideo
from processSearchORB import processVideoOrb

app = Flask(__name__)
turso_url = os.environ.get("AWESOMEDB_TURSO_DATABASE_URL")
turso_token = os.environ.get("AWESOMEDB_TURSO_AUTH_TOKEN")

if turso_url and turso_token:
    turso_host = turso_url.removeprefix("libsql://")

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"sqlite+libsql://{turso_host}?secure=true"
    )

    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "connect_args": {
            "auth_token": turso_token
        }
    }
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///test.db"

db = SQLAlchemy(app)

# UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
# TEMP_VIDEO_FOLDER = os.path.join(app.root_path, "static", "TempVideos")
UPLOAD_FOLDER = "/tmp/uploads"
TEMP_VIDEO_FOLDER = "/tmp/TempVideos"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(TEMP_VIDEO_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["TEMP_VIDEO_FOLDER"] = TEMP_VIDEO_FOLDER

class Todo(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    content = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(200), nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    shelf_number = db.Column(db.Integer, nullable=False)
    book_status = db.Column(db.Boolean, nullable=False, default=False)
    book_cover = db.Column(db.String(200), nullable=True)
    def __repr__(self):
        return '<Task %r>' % self.id

with app.app_context():
    # db.drop_all()
    db.create_all()

@app.route('/', methods=['POST', 'GET'])
def index():
    tasks = Todo.query.order_by(Todo.date_created).all()
    return render_template('index.html', tasks=tasks)

@app.route('/create', methods=['POST', 'GET'])
def create():
    if request.method == 'POST':
        task_content = request.form['content']
        task_shelfnumber = request.form['shelfnumber']
        task_author = request.form['author']
        task_available = "available" in request.form
        task_book_cover_filename = request.form['book_cover_filename']
        if not task_content or not task_shelfnumber or not task_author or not task_book_cover_filename:
            return redirect('/')
        
        new_task = Todo(content=task_content, shelf_number=task_shelfnumber, author=task_author, book_status=task_available, book_cover=task_book_cover_filename)

        try:
            db.session.add(new_task)
            db.session.commit()
            return redirect('/')
        except:
             return "There was an issue adding your task"
        
    else:
        return render_template('create.html')

@app.route('/create-image', methods=['POST', 'GET'])
def createImage():
    if request.method == "POST":
        file = request.files.get("book_cover")
        if file and file.filename != "":
            filename = secure_filename(file.filename)
            saved_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(saved_path)
            # Cannot install tesseract ocr on vercel so its disabled there for now
            # result = processOCR(saved_path)
            result = ""
            return render_template('create.html', result=result, filename=filename)
    return redirect('/create')

@app.route('/search', methods=['POST', 'GET'])
def search():
    if request.method == "POST":
        file = request.files.get("videoFileInput")
        if file and file.filename != "":
            filename = secure_filename(file.filename)
            saved_path = os.path.join(app.config["TEMP_VIDEO_FOLDER"], filename)
            file.save(saved_path)
            try:
                searched_book_filename = processVideo(saved_path)
                book = Todo.query.filter_by(book_cover=searched_book_filename).first()
            finally:
                if os.path.exists(saved_path):
                    os.remove(saved_path)
            if book:
                return redirect(f'/update/{book.id}')
            else:
                return redirect('/')
    else:
        return render_template('search.html')

@app.route('/delete/<int:id>')
def delete(id):
    task_to_delete = Todo.query.get_or_404(id)
    try:
        db.session.delete(task_to_delete)
        db.session.commit()
        return redirect('/')
    except:
        return "There was a problem deleting that task"

@app.route('/update/<int:id>', methods=['GET', 'POST'])
def update(id):
    task = Todo.query.get_or_404(id)

    if request.method == "POST":
        task_content = request.form['content']
        task_shelfnumber = request.form['shelfnumber']
        task_author = request.form['author']
        task_available = "available" in request.form
        if not task_content or not task_shelfnumber or not task_author:
            return redirect('/')

        task.content = task_content
        task.shelf_number = task_shelfnumber
        task.author = task_author
        task.book_status = task_available

        try:
            db.session.commit()
            return redirect('/')
        except:
            return "There was an issue updating the book"
    else:
        return render_template('update.html', task=task)

    
if __name__ == "__main__":
    app.run(debug=True)