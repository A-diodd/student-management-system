from flask import Flask, request, jsonify,render_template
import json
import os

app = Flask(__name__)

# 使用JSON文件代替数据库
DATA_FILE = 'students.json'


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_data(students):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(students, f, ensure_ascii=False, indent=2)


@app.route('/')
def index():
    return render_template('index.html')

# 核心API - 今天必须完成
@app.route('/api/students', methods=['GET'])
def get_students():
    return jsonify(load_data())


@app.route('/api/students', methods=['POST'])
def add_student():
    data = request.json
    students = load_data()

    student_id = data.get('student_id')
    if student_id in students:
        return jsonify({'error': '学号已存在'}), 400

    students[student_id] = {
        'name': data.get('name'),
        'age': data.get('age'),
        'major': data.get('major')
    }
    save_data(students)
    return jsonify({'message': '添加成功'})


@app.route('/api/students/<student_id>', methods=['DELETE'])
def delete_student(student_id):
    students = load_data()
    if student_id in students:
        del students[student_id]
        save_data(students)
        return jsonify({'message':'删除成功'})
    return jsonify({'error':'学生不存在'}),404


if __name__ == '__main__':
    app.run(debug=True)