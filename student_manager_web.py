from flask import Flask, request, jsonify, session, render_template
from models import db, User, Student
from functools import wraps
import os

# 初始化Flask应用
app = Flask(__name__)

# 数据库配置 - 使用SQLite
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'student_system.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-2024'

# 初始化数据库
db.init_app(app)

# 创建数据库表
with app.app_context():
    db.create_all()
    print("✅ 数据库初始化完成")


# 登录验证装饰器
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录'}), 401
        return f(*args, **kwargs)

    return decorated_function


# ==================== 用户认证API ====================
@app.route('/api/register', methods=['POST'])
def register():
    """用户注册"""
    data = request.json

    # 输入验证
    if not data.get('username') or not data.get('password'):
        return jsonify({'error': '用户名和密码不能为空'}), 400

    if len(data['username']) < 3:
        return jsonify({'error': '用户名至少3个字符'}), 400

    if len(data['password']) < 6:
        return jsonify({'error': '密码长度至少6位'}), 400

    # 检查用户名是否已存在
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': '用户名已存在'}), 400

    # 创建新用户
    user = User(username=data['username'])
    user.set_password(data['password'])

    try:
        db.session.add(user)
        db.session.commit()
        return jsonify({'message': '注册成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '注册失败'}), 500


@app.route('/api/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.json

    if not data.get('username') or not data.get('password'):
        return jsonify({'error': '用户名和密码不能为空'}), 400

    # 查找用户并验证密码
    user = User.query.filter_by(username=data['username']).first()

    if user and user.check_password(data['password']):
        session['user_id'] = user.id
        return jsonify({
            'message': '登录成功',
            'user': {
                'id': user.id,
                'username': user.username
            }
        })

    return jsonify({'error': '用户名或密码错误'}), 401


@app.route('/api/logout', methods=['POST'])
def logout():
    """用户退出"""
    session.pop('user_id', None)
    return jsonify({'message': '退出成功'})


@app.route('/api/check_auth', methods=['GET'])
def check_auth():
    """检查认证状态"""
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            return jsonify({
                'authenticated': True,
                'user': {
                    'id': user.id,
                    'username': user.username
                }
            })
    return jsonify({'authenticated': False})


# ==================== 学生管理API ====================
@app.route('/api/students', methods=['GET'])
@login_required
def get_students():
    """获取当前用户的所有学生"""
    students = Student.query.filter_by(user_id=session['user_id']).all()

    # 转换为前端需要的格式
    students_dict = {}
    for student in students:
        students_dict[student.student_id] = {
            'name': student.name,
            'age': student.age,
            'major': student.major,
            'created_at': student.created_at.isoformat() if student.created_at else None
        }

    return jsonify(students_dict)


@app.route('/api/students', methods=['POST'])
@login_required
def add_student():
    """添加新学生"""
    data = request.json

    # 输入验证
    if not all([data.get('student_id'), data.get('name'), data.get('age'), data.get('major')]):
        return jsonify({'error': '所有字段都必须填写'}), 400

    # 验证学号格式
    if not data['student_id'].isdigit():
        return jsonify({'error': '学号必须是数字'}), 400

    # 验证年龄范围
    try:
        age = int(data['age'])
        if age < 16 or age > 30:
            return jsonify({'error': '年龄必须在16-30之间'}), 400
    except ValueError:
        return jsonify({'error': '年龄必须是有效数字'}), 400

    # 检查学号是否已存在
    existing_student = Student.query.filter_by(student_id=data['student_id']).first()
    if existing_student:
        return jsonify({'error': '学号已存在'}), 400

    # 创建新学生记录
    student = Student(
        student_id=data['student_id'],
        name=data['name'].strip(),
        age=age,
        major=data['major'].strip(),
        user_id=session['user_id']
    )

    try:
        db.session.add(student)
        db.session.commit()
        return jsonify({'message': '学生添加成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '添加失败，请重试'}), 500


@app.route('/api/students/<student_id>', methods=['DELETE'])
@login_required
def delete_student(student_id):
    """删除学生"""
    # 确保只能删除自己的学生
    student = Student.query.filter_by(
        student_id=student_id,
        user_id=session['user_id']
    ).first()

    if not student:
        return jsonify({'error': '学生不存在或无权操作'}), 404

    try:
        db.session.delete(student)
        db.session.commit()
        return jsonify({'message': '删除成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '删除失败'}), 500


@app.route('/api/students/stats', methods=['GET'])
@login_required
def get_statistics():
    """获取统计信息"""
    students = Student.query.filter_by(user_id=session['user_id']).all()

    if not students:
        return jsonify({
            'total': 0,
            'message': '暂无学生数据'
        })

    total = len(students)
    avg_age = sum(student.age for student in students) / total

    # 专业统计
    major_count = {}
    for student in students:
        major_count[student.major] = major_count.get(student.major, 0) + 1

    return jsonify({
        'total': total,
        'average_age': round(avg_age, 1),
        'major_distribution': major_count
    })


# ==================== 页面路由 ====================
@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')


@app.route('/login')
def login_page():
    """登录页面"""
    return render_template('login.html')


# ==================== 错误处理 ====================
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': '接口不存在'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': '服务器内部错误'}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)