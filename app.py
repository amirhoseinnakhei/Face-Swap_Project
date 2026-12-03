import os
import cv2
import numpy as np
from flask import Flask, render_template, request, redirect, url_for, send_file
from werkzeug.utils import secure_filename
from face_swap import face_swap

app = Flask(__name__)
UPLOAD_FOLDER = 'static/uploads'
RESULT_FOLDER = 'static/results'
ALLOWED_EXT = {'jpg', 'jpeg', 'png', 'bmp'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['RESULT_FOLDER'] = RESULT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULT_FOLDER, exist_ok=True)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXT


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/swap', methods=['POST'])
def swap():
    if 'source' not in request.files or 'target' not in request.files:
        return render_template('index.html', error="هر دو تصویر رو آپلود کن!")

    source_file = request.files['source']
    target_file = request.files['target']

    if source_file.filename == '' or target_file.filename == '':
        return render_template('index.html', error="فایلی انتخاب نشده!")

    if not (allowed_file(source_file.filename) and allowed_file(target_file.filename)):
        return render_template('index.html', error="فرمت فایل پشتیبانی نمی‌شه!")

    # ذخیره‌ی فایل‌ها
    src_name = secure_filename(source_file.filename)
    tgt_name = secure_filename(target_file.filename)
    src_path = os.path.join(UPLOAD_FOLDER, 'src_' + src_name)
    tgt_path = os.path.join(UPLOAD_FOLDER, 'tgt_' + tgt_name)
    source_file.save(src_path)
    target_file.save(tgt_path)

    # خوندن تصاویر با OpenCV
    source_img = cv2.imread(src_path)
    target_img = cv2.imread(tgt_path)

    if source_img is None or target_img is None:
        return render_template('index.html', error="خطا در خوندن تصاویر!")

    # اجرای face swap
    result, message = face_swap(source_img, target_img)

    if result is None:
        return render_template('index.html', error=message)

    # ذخیره‌ی نتیجه
    result_name = 'result_' + tgt_name
    result_path = os.path.join(RESULT_FOLDER, result_name)
    cv2.imwrite(result_path, result)

    return render_template('result.html',
                           source=src_path,
                           target=tgt_path,
                           result=result_path)


@app.route('/download/<path:filename>')
def download(filename):
    path = os.path.join(RESULT_FOLDER, filename)
    return send_file(path, as_attachment=True)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)