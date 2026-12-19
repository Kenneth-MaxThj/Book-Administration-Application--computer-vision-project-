import os
from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone
from ocrprocessor import processOCR
from werkzeug.utils import secure_filename
from processSearch import processVideo
from processSearchORB import processVideoOrb
from vercel.blob import sync as blob
import tempfile
from urllib.parse import urlparse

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
UPLOAD_FOLDER = "static/uploads"
TEMP_VIDEO_FOLDER = "static/TempVideos"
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
    book_cover = db.Column(db.Text, nullable=True)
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

            result = blob.put_blob(
                    f"book-covers/{filename}",
                    file.read(),
                    access='public',
                    add_random_suffix=True,
                    content_type=file.content_type
            )
            image_url = result.url
            extractedText = ""
            # Cannot install tesseract ocr on vercel so its disabled there for now
            # extractedText = processOCR(saved_path)
            return render_template('create.html', extractedText=extractedText, image_url=image_url)
    return redirect('/create')

@app.route('/search', methods=['POST', 'GET'])
def search():
    if request.method == "POST":
        file = request.files.get("videoFileInput")
        if file and file.filename != "":
            filename = secure_filename(file.filename)

            with tempfile.TemporaryDirectory() as temp_dir:
                video_path = os.path.join(temp_dir, filename)
                file.save(video_path)

                library_images = []

                books = Todo.query.filter(Todo.book_cover.isnot(None)).all()

                for book in books:
                    try:
                        image_result = blob.get_blob(
                            book.book_cover,
                            access="public"
                        )

                        extension = os.path.splitext(
                            urlparse(book.book_cover).path
                        )[1] or ".jpg"

                        image_path = os.path.join(
                            temp_dir,
                            f"{book.id}{extension}"
                        )

                        with open(image_path, "wb") as image_file:
                            image_file.write(image_result.body)

                        library_images.append(
                            (book.book_cover, image_path)
                        )

                    except Exception as e:
                        print(f"Failed to download book {book.id}: {e}")
                
                searched_book_url = processVideo(
                    video_path,
                    library_images
                )

                if searched_book_url:
                    book = Todo.query.filter_by(
                        book_cover=searched_book_url
                    ).first()

                    if book:
                        return redirect(f'/update/{book.id}')

            return redirect('/')

    return render_template('search.html')

@app.route('/searchORB', methods=['POST', 'GET'])
def searchORB():
    if request.method == "POST":
        file = request.files.get("videoFileInput")
        if file and file.filename != "":
            filename = secure_filename(file.filename)

            with tempfile.TemporaryDirectory() as temp_dir:
                video_path = os.path.join(temp_dir, filename)
                file.save(video_path)

                library_images = []

                books = Todo.query.filter(Todo.book_cover.isnot(None)).all()

                for book in books:
                    try:
                        image_result = blob.get_blob(
                            book.book_cover,
                            access="public"
                        )

                        extension = os.path.splitext(
                            urlparse(book.book_cover).path
                        )[1] or ".jpg"

                        image_path = os.path.join(
                            temp_dir,
                            f"{book.id}{extension}"
                        )

                        with open(image_path, "wb") as image_file:
                            image_file.write(image_result.body)

                        library_images.append(
                            (book.book_cover, image_path)
                        )

                    except Exception as e:
                        print(f"Failed to download book {book.id}: {e}")
                
                searched_book_url = processVideoOrb(
                    video_path,
                    library_images
                )

                if searched_book_url:
                    book = Todo.query.filter_by(
                        book_cover=searched_book_url
                    ).first()

                    if book:
                        return redirect(f'/update/{book.id}')

            return redirect('/')

    return render_template('searchOrb.html')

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