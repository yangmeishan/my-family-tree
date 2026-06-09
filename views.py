# views.py
from auth import login_required, role_required
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import uuid
# 【关键】从 extensions 导入 db，避免循环导入
from extensions import db
from models import User, FamilyMember, SpouseInfo, FamilyConfig  # 注意：User 也需要在 models.py 中定义
from utils import build_tree_data
from logger import log_login, log_operation, get_login_logs, get_operation_logs
from backup import create_backup, get_backup_records, restore_backup

main = Blueprint('main', __name__)

# 头像上传配置
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp'}
AVATAR_FOLDER = 'static/uploads/avatars'

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- 头像上传路由 ---
@main.route('/api/upload-avatar', methods=['POST'])
@login_required
def upload_avatar():
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '没有选择文件'})
    
    file = request.files['file']
    member_id = request.form.get('member_id')
    
    if not member_id:
        return jsonify({'success': False, 'message': '缺少成员ID'})
    
    if file.filename == '':
        return jsonify({'success': False, 'message': '没有选择文件'})
    
    if file and allowed_file(file.filename):
        # 生成唯一文件名
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{member_id}_{uuid.uuid4().hex[:8]}.{ext}"
        filepath = os.path.join(AVATAR_FOLDER, filename)
        
        # 保存文件
        file.save(filepath)
        
        # 更新成员记录
        member = FamilyMember.query.get(member_id)
        if member:
            # 删除旧头像
            if member.avatar and os.path.exists(member.avatar):
                os.remove(member.avatar)
            member.avatar = filepath
            db.session.commit()
        
        return jsonify({
            'success': True, 
            'message': '上传成功',
            'avatar_url': '/' + filepath
        })
    
    return jsonify({'success': False, 'message': '不支持的文件格式'})

@main.route('/api/remove-avatar/<int:member_id>', methods=['POST'])
@login_required
def remove_avatar(member_id):
    member = FamilyMember.query.get(member_id)
    if member and member.avatar:
        # 删除文件
        if os.path.exists(member.avatar):
            os.remove(member.avatar)
        member.avatar = None
        db.session.commit()
        return jsonify({'success': True, 'message': '删除成功'})
    return jsonify({'success': False, 'message': '没有头像可删除'})

# --- 认证路由 ---
@main.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # 获取客户端信息
        login_ip = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            
            # 更新用户登录信息
            user.last_login_at = datetime.now()
            user.last_login_ip = login_ip
            user.login_count = (user.login_count or 0) + 1
            db.session.commit()
            
            # 记录登录日志
            log_login(user.id, username, login_ip, user_agent, success=True)
            
            flash('登录成功！', 'success')
            return redirect(url_for('main.index'))
        else:
            # 记录登录失败日志
            log_login(0 if not user else user.id, username, login_ip, user_agent, 
                      success=False, reason='用户名或密码错误')
            flash('用户名或密码错误', 'error')
    
    return render_template('login.html')

@main.route('/logout')
@login_required
def logout():
    session.pop('user_id', None)
    flash('已退出登录', 'info')
    return redirect(url_for('main.login'))

def get_config_value(config_key, default_value=''):
    """获取配置值的辅助函数"""
    config = FamilyConfig.query.filter_by(config_key=config_key).first()
    return config.config_value if config else default_value


# --- 首页路由 ---
@main.route('/')
@login_required
def index():
    """首页 - 家族和家乡介绍"""
    # 获取统计数据
    all_members = FamilyMember.query.all()
    member_count = len(all_members)
    
    # 获取家族配置信息
    family_intro = get_config_value('family_intro', '暂无家族简介')
    hometown_residence = get_config_value('hometown_residence', '暂无祖居地介绍')
    hometown_customs = get_config_value('hometown_customs', '暂无风土人情介绍')
    hometown_culture = get_config_value('hometown_culture', '暂无家族文化介绍')
    
    # 计算代数和年份跨度
    if all_members:
        generations = set()
        years = []
        
        def get_generation(member_id, visited=None):
            if visited is None:
                visited = set()
            if member_id in visited:
                return 1
            visited.add(member_id)
            
            member = FamilyMember.query.get(member_id)
            if not member or not member.father_id:
                return 1
            
            parent_gen = get_generation(member.father_id, visited.copy())
            return parent_gen + 1
        
        for member in all_members:
            gen = get_generation(member.id)
            generations.add(gen)
            
            if member.birth_date:
                years.append(member.birth_date.year)
            if member.death_date:
                years.append(member.death_date.year)
        
        generation_count = max(generations) if generations else 0
        years_span = max(years) - min(years) if years else 0
    else:
        generation_count = 0
        years_span = 0
    
    return render_template('home.html', 
                         member_count=member_count,
                         generation_count=generation_count,
                         years_span=years_span,
                         family_intro=family_intro,
                         hometown_residence=hometown_residence,
                         hometown_customs=hometown_customs,
                         hometown_culture=hometown_culture)

# --- 成员列表路由 ---
@main.route('/members')
@login_required
def members():
    all_members = FamilyMember.query.all()
    search_query = request.args.get('q', '')
    return render_template('members.html', members=all_members, search_query=search_query, action='list')

# --- 成员管理路由 ---
def validate_parent_child_age(child_birth_date, father_id, mother_id):
    """验证父母与子女的年龄关系是否合理（包含祖父辈验证）
    
    返回：(is_valid, error_message)
    """
    if not child_birth_date:
        return (True, "")
    
    errors = []
    
    # 定义合理的生育年龄范围
    MIN_FATHER_AGE = 15
    MAX_FATHER_AGE = 70
    MIN_MOTHER_AGE = 15
    MAX_MOTHER_AGE = 55
    # 代际最小年龄差
    MIN_GENERATION_GAP = 16
    
    def validate_ancestor_age(member_id, ancestor_type, level=1):
        """递归验证祖先年龄"""
        if not member_id:
            return
        
        member = FamilyMember.query.get(member_id)
        if not member or not member.birth_date:
            return
        
        age_diff = (child_birth_date - member.birth_date).days // 365
        min_required_age = MIN_GENERATION_GAP * level
        
        if age_diff < min_required_age:
            errors.append(f"{ancestor_type}年龄过小（{age_diff}岁），最小应为{min_required_age}岁")
        elif age_diff < 0:
            errors.append(f"子女出生日期早于{ancestor_type}出生日期")
        
        # 继续验证上一代
        if member.father_id:
            validate_ancestor_age(member.father_id, f"曾祖父（{ancestor_type}之父）", level + 1)
        if member.mother_id:
            validate_ancestor_age(member.mother_id, f"曾祖母（{ancestor_type}之母）", level + 1)
    
    if father_id:
        father = FamilyMember.query.get(father_id)
        if father and father.birth_date:
            # 计算父亲生育时的年龄
            father_age = (child_birth_date - father.birth_date).days // 365
            
            if father_age < MIN_FATHER_AGE:
                errors.append(f"父亲生育年龄过小（{father_age}岁），最小应为{MIN_FATHER_AGE}岁")
            elif father_age > MAX_FATHER_AGE:
                errors.append(f"父亲生育年龄过大（{father_age}岁），最大应为{MAX_FATHER_AGE}岁")
            elif father_age < 0:
                errors.append("子女出生日期早于父亲出生日期")
            
            # 验证祖父辈
            validate_ancestor_age(father.father_id, "祖父（父亲之父）", 2)
            validate_ancestor_age(father.mother_id, "祖母（父亲之母）", 2)
    
    if mother_id:
        mother = FamilyMember.query.get(mother_id)
        if mother and mother.birth_date:
            # 计算母亲生育时的年龄
            mother_age = (child_birth_date - mother.birth_date).days // 365
            
            if mother_age < MIN_MOTHER_AGE:
                errors.append(f"母亲生育年龄过小（{mother_age}岁），最小应为{MIN_MOTHER_AGE}岁")
            elif mother_age > MAX_MOTHER_AGE:
                errors.append(f"母亲生育年龄过大（{mother_age}岁），最大应为{MAX_MOTHER_AGE}岁")
            elif mother_age < 0:
                errors.append("子女出生日期早于母亲出生日期")
            
            # 验证外祖父母辈
            validate_ancestor_age(mother.father_id, "外祖父（母亲之父）", 2)
            validate_ancestor_age(mother.mother_id, "外祖母（母亲之母）", 2)
    
    if errors:
        return (False, "; ".join(errors))
    return (True, "")


def sync_parent_child_relationships(member, father_id, mother_id):
    """
    联动补全父母子女关系
    当成员的父母或子女信息能匹配到其他成员时，自动补充完整
    """
    # --- 1. 如果设置了父亲，检查父亲是否缺少配偶信息 ---
    if father_id and not father_id.startswith('spouse:'):
        father = FamilyMember.query.get(int(father_id))
        if father and not member.mother_name and not member.mother_id:
            # 检查父亲是否有配偶，且只有一位配偶，则自动设置为母亲
            if father.spouses and len(father.spouses) == 1:
                member.mother_name = father.spouses[0].spouse_name
    
    # --- 2. 如果设置了母亲（家族成员），检查母亲是否缺少配偶信息 ---
    if mother_id and not mother_id.startswith('spouse:'):
        mother = FamilyMember.query.get(int(mother_id))
        if mother:
            # 如果母亲有配偶且只有一位，且未设置父亲，则自动补充父亲
            if not father_id or (father_id and not father_id.startswith('spouse:')):
                if mother.spouses and len(mother.spouses) == 1:
                    member.father_name = mother.spouses[0].spouse_name
    
    # --- 3. 检查是否有其他成员的父母信息指向当前成员（子女联动） ---
    # 查找父亲字段为 None 但母亲字段指向当前成员的潜在子女（招亲模式）
    if member.gender == 'female':
        potential_children = FamilyMember.query.filter(
            FamilyMember.mother_id == member.id,
            FamilyMember.father_id.is_(None),
            FamilyMember.father_name.is_(None)
        ).all()
        if member.spouses and len(member.spouses) == 1:
            for child in potential_children:
                child.father_name = member.spouses[0].spouse_name
                db.session.add(child)
    
    # 查找母亲字段为 None 但父亲字段指向当前成员的潜在子女（正常模式）
    if member.gender == 'male' and member.spouses:
        potential_children = FamilyMember.query.filter(
            FamilyMember.father_id == member.id,
            FamilyMember.mother_id.is_(None),
            FamilyMember.mother_name.is_(None)
        ).all()
        if len(member.spouses) == 1:
            for child in potential_children:
                child.mother_name = member.spouses[0].spouse_name
                db.session.add(child)
    
    # --- 4. 如果当前成员是女性且设置了母亲，检查是否需要补充母亲配偶 ---
    if member.gender == 'female' and member.mother_id:
        mother = FamilyMember.query.get(member.mother_id)
        if mother and member.father_id:
            father = FamilyMember.query.get(member.father_id)
            # 检查母亲是否有该配偶记录
            has_spouse = any(s.spouse_name == father.name for s in mother.spouses)
            if not has_spouse:
                # 添加配偶记录
                new_spouse = SpouseInfo(
                    member_id=mother.id,
                    spouse_name=father.name
                )
                db.session.add(new_spouse)


@main.route('/member/new', methods=['GET', 'POST'])
@role_required('admin')
def new_member():
    if request.method == 'POST':
        try:
            # --- 1. 创建新成员 ---
            def parse_date(date_str):
                return datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else None

            child_birth_date = parse_date(request.form.get('birth_date'))
            father_id = request.form.get('father_id')
            mother_id = request.form.get('mother_id')
            
            # --- 年龄验证 ---
            if father_id or mother_id:
                is_valid, error_msg = validate_parent_child_age(child_birth_date, father_id, mother_id)
                if not is_valid:
                    flash(f'验证失败: {error_msg}', 'error')
                    all_members = FamilyMember.query.all()
                    return render_template('members.html', members=all_members, action='new')

            member = FamilyMember(
                name=request.form['name'],
                style_name=request.form.get('style_name'),
                gender=request.form.get('gender', 'male'),  # 添加性别字段
                birth_date=child_birth_date,
                death_date=parse_date(request.form.get('death_date'))
            )
            db.session.add(member)
            # 【关键】flush() 获取数据库生成的ID，但不提交事务
            db.session.flush()

            # --- 1.5 处理头像上传 ---
            avatar_file = request.files.get('avatar')
            if avatar_file and avatar_file.filename:
                if allowed_file(avatar_file.filename):
                    ext = avatar_file.filename.rsplit('.', 1)[1].lower()
                    filename = f"{member.id}_{uuid.uuid4().hex[:8]}.{ext}"
                    filepath = os.path.join(AVATAR_FOLDER, filename)
                    avatar_file.save(filepath)
                    member.avatar = filepath
                else:
                    flash('头像格式不支持，已跳过头像上传', 'warning')

            # --- 2. 创建配偶信息 (支持多个配偶) ---
            spouse_names = request.form.getlist('spouse_name[]')
            spouse_birth_dates = request.form.getlist('spouse_birth_date[]')
            marriage_dates = request.form.getlist('marriage_date[]')
            spouse_death_dates = request.form.getlist('spouse_death_date[]')
            native_places = request.form.getlist('native_place[]')
            
            for i, spouse_name in enumerate(spouse_names):
                if spouse_name.strip():  # 只处理非空配偶名
                    spouse = SpouseInfo(
                        member_id=member.id,
                        spouse_name=spouse_name.strip(),
                        birth_date=parse_date(spouse_birth_dates[i] if i < len(spouse_birth_dates) else None),
                        marriage_date=parse_date(marriage_dates[i] if i < len(marriage_dates) else None),
                        death_date=parse_date(spouse_death_dates[i] if i < len(spouse_death_dates) else None),
                        native_place=native_places[i].strip() if i < len(native_places) else None
                    )
                    db.session.add(spouse)

            # --- 3. 设置父母关系 ---
            if father_id:
                # 检查父亲ID是否以'spouse:'开头（表示选择的是母亲的配偶，招亲模式）
                if father_id.startswith('spouse:'):
                    # 从SpouseInfo表中查询配偶信息
                    spouse_id = int(father_id.split(':')[1])
                    spouse = SpouseInfo.query.get(spouse_id)
                    if spouse:
                        # 招亲模式：父亲是母亲的配偶，非家族成员
                        member.father_name = spouse.spouse_name  # 存储父亲姓名
                else:
                    # 正常的家族成员ID
                    member.father_id = int(father_id)
            
            if mother_id:
                # 检查母亲ID是否以'spouse:'开头（表示选择的是父亲的配偶）
                if mother_id.startswith('spouse:'):
                    # 从SpouseInfo表中查询配偶信息
                    spouse_id = int(mother_id.split(':')[1])
                    spouse = SpouseInfo.query.get(spouse_id)
                    if spouse:
                        # 直接存储母亲姓名（配偶姓名）
                        member.mother_name = spouse.spouse_name
                else:
                    # 正常的家族成员ID
                    member.mother_id = int(mother_id)

            # --- 4. 联动补全父母子女关系 ---
            sync_parent_child_relationships(member, father_id, mother_id)

            # --- 5. 处理子女信息 ---
            child_names = request.form.getlist('child_name[]')
            child_genders = request.form.getlist('child_gender[]')
            child_birth_dates = request.form.getlist('child_birth_date[]')
            
            for i, child_name in enumerate(child_names):
                if child_name.strip():  # 只处理非空姓名
                    child_gender = child_genders[i] if i < len(child_genders) else 'male'
                    child_birth_date = parse_date(child_birth_dates[i] if i < len(child_birth_dates) else None)
                    
                    child = FamilyMember(
                        name=child_name.strip(),
                        gender=child_gender,
                        birth_date=child_birth_date
                    )
                    db.session.add(child)
                    db.session.flush()  # 获取子女ID
                    
                    # 设置子女的父母关系
                    # 如果当前成员是男性，设为父亲
                    if member.gender == 'male':
                        child.father_id = member.id
                        # 自动从父亲的配偶中获取母亲信息
                        if member.spouses and len(member.spouses) == 1:
                            child.mother_name = member.spouses[0].spouse_name
                    # 如果当前成员是女性，设为母亲
                    else:
                        child.mother_id = member.id
                        # 自动从母亲的配偶中获取父亲信息
                        if member.spouses and len(member.spouses) == 1:
                            pass  # 目前模型不支持 father_name

            # 【关键】只有所有操作都成功，才提交整个事务
            db.session.commit()
            flash('成员添加成功！', 'success')
            return redirect(url_for('main.members'))

        except Exception as e:
            # 【关键】任何错误都回滚整个事务，释放连接
            db.session.rollback()
            print(f"添加成员时发生错误: {e}")
            import traceback
            traceback.print_exc()
            flash(f'添加成员失败: {str(e)}', 'error')
            # 注意：这里不要 return，让代码继续执行到 GET 部分，以便重新渲染表单
        
        # 如果是 POST 但失败了，或者本来就是 GET 请求，都会执行到这里
        # 重新获取成员列表以供选择
        all_members = FamilyMember.query.all()
        return render_template('members.html', members=all_members, action='new')

    # GET 请求
    all_members = FamilyMember.query.all()
    return render_template('members.html', members=all_members, action='new')

@main.route('/member/<int:id>/edit', methods=['GET', 'POST'])
@role_required('admin')
def edit_member(id):
    member = FamilyMember.query.get_or_404(id)
    if request.method == 'POST':
        try:
            def parse_date(date_str):
                return datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else None

            # --- 年龄验证 ---
            child_birth_date = parse_date(request.form.get('birth_date'))
            father_id = request.form.get('father_id')
            mother_id = request.form.get('mother_id')
            
            if father_id or mother_id:
                is_valid, error_msg = validate_parent_child_age(child_birth_date, father_id, mother_id)
                if not is_valid:
                    flash(f'验证失败: {error_msg}', 'error')
                    all_members = FamilyMember.query.all()
                    return render_template('members.html', members=all_members, edit_member=member, action='edit')

            member.name = request.form['name']
            member.style_name = request.form.get('style_name')
            member.gender = request.form.get('gender', 'male')  # 添加性别字段
            member.birth_date = child_birth_date
            member.death_date = parse_date(request.form.get('death_date'))

            # 处理头像上传
            avatar_file = request.files.get('avatar')
            if avatar_file and avatar_file.filename:
                if allowed_file(avatar_file.filename):
                    # 删除旧头像
                    if member.avatar and os.path.exists(member.avatar):
                        os.remove(member.avatar)
                    ext = avatar_file.filename.rsplit('.', 1)[1].lower()
                    filename = f"{member.id}_{uuid.uuid4().hex[:8]}.{ext}"
                    filepath = os.path.join(AVATAR_FOLDER, filename)
                    avatar_file.save(filepath)
                    member.avatar = filepath
                else:
                    flash('头像格式不支持，已跳过头像上传', 'warning')

            # 更新配偶信息（支持多个配偶）
            spouse_names = request.form.getlist('spouse_name[]')
            spouse_birth_dates = request.form.getlist('spouse_birth_date[]')
            marriage_dates = request.form.getlist('marriage_date[]')
            spouse_death_dates = request.form.getlist('spouse_death_date[]')
            native_places = request.form.getlist('native_place[]')
            
            # 先删除该成员的所有现有配偶记录
            for existing_spouse in member.spouses:
                db.session.delete(existing_spouse)
            
            # 重新创建配偶记录
            for i, spouse_name in enumerate(spouse_names):
                if spouse_name.strip():  # 只处理非空配偶名
                    new_spouse = SpouseInfo(
                        member_id=member.id,
                        spouse_name=spouse_name.strip(),
                        birth_date=parse_date(spouse_birth_dates[i] if i < len(spouse_birth_dates) else None),
                        marriage_date=parse_date(marriage_dates[i] if i < len(marriage_dates) else None),
                        death_date=parse_date(spouse_death_dates[i] if i < len(spouse_death_dates) else None),
                        native_place=native_places[i].strip() if i < len(native_places) else None
                    )
                    db.session.add(new_spouse)

            # 更新父母
            print('【DEBUG 更新父母】传入的father_id:', father_id)
            print('【DEBUG 更新父母】传入的mother_id:', mother_id)
            
            # 更新父亲
            if father_id:
                # 检查父亲ID是否以'spouse:'开头（表示选择的是母亲的配偶，招亲模式）
                if father_id.startswith('spouse:'):
                    # 从SpouseInfo表中查询配偶信息
                    spouse_id = int(father_id.split(':')[1])
                    spouse = SpouseInfo.query.get(spouse_id)
                    if spouse:
                        member.father_id = None  # 清除父亲ID
                        member.father_name = spouse.spouse_name  # 存储父亲姓名
                else:
                    # 父亲是家族成员，正常模式
                    member.father_id = int(father_id)
                    member.father_name = None  # 清除父亲姓名
            else:
                member.father_id = None
                member.father_name = None
            
            # 更新母亲
            if mother_id:
                # 检查母亲ID是否以'spouse:'开头（表示选择的是父亲的配偶）
                if mother_id.startswith('spouse:'):
                    # 从SpouseInfo表中查询配偶信息
                    spouse_id = int(mother_id.split(':')[1])
                    spouse = SpouseInfo.query.get(spouse_id)
                    if spouse:
                        member.mother_name = spouse.spouse_name
                        member.mother_id = None  # 清除母亲ID，使用母亲姓名
                else:
                    member.mother_id = int(mother_id)
                    member.mother_name = None  # 清除母亲姓名，使用母亲ID
            else:
                member.mother_id = None
                member.mother_name = None

            # --- 处理子女信息 ---
            child_names = request.form.getlist('child_name[]')
            child_genders = request.form.getlist('child_gender[]')
            child_birth_dates = request.form.getlist('child_birth_date[]')
            
            for i, child_name in enumerate(child_names):
                if child_name.strip():  # 只处理非空姓名
                    child_gender = child_genders[i] if i < len(child_genders) else 'male'
                    child_birth_date = parse_date(child_birth_dates[i] if i < len(child_birth_dates) else None)
                    
                    child = FamilyMember(
                        name=child_name.strip(),
                        gender=child_gender,
                        birth_date=child_birth_date
                    )
                    db.session.add(child)
                    db.session.flush()  # 获取子女ID
                    
                    # 设置子女的父母关系
                    if member.gender == 'male':
                        child.father_id = member.id
                        if member.spouses and len(member.spouses) == 1:
                            child.mother_name = member.spouses[0].spouse_name
                    else:
                        child.mother_id = member.id
                        if member.spouses and len(member.spouses) == 1:
                            pass  # 目前模型不支持 father_name

            db.session.commit()
            flash('成员信息更新成功！', 'success')
            return redirect(url_for('main.members'))

        except Exception as e:
            db.session.rollback()
            print(f"编辑成员时发生错误: {e}")
            import traceback
            traceback.print_exc()
            flash(f'编辑成员失败: {str(e)}', 'error')
        
        # 失败后重新渲染编辑页面
        all_members = FamilyMember.query.all()
        return render_template('members.html', members=all_members, edit_member=member, action='edit')
    
    # GET 请求
    all_members = FamilyMember.query.all()
    return render_template('members.html', members=all_members, edit_member=member, action='edit')

# --- 信息展示模块 ---
@main.route('/tree')
@login_required
def family_tree():
    try:
        all_members = FamilyMember.query.all()
        print(f"【DEBUG】在 /tree 路由中查询到 {len(all_members)} 个成员")  # 👈 检查这里输出
        for m in all_members:
            print(f"ID: {m.id}, Name: {m.name}")
    except Exception as e:
        print(f"【ERROR】查询成员失败: {e}")
        all_members = []

    root_id = request.args.get('root_id', type=int)
    if not root_id and all_members:
        root_id = all_members[0].id

    return render_template('family_tree.html', root_id=root_id, members=all_members)

@main.route('/api/tree/<int:root_id>')
@login_required
def api_family_tree(root_id):
    """API: 获取指定根节点的族谱数据"""
    try:
        print("[API调用]/api/tree/%d" % root_id)
        print("[API调用]Session: %s" % session)
        print("[API调用]User ID: %s" % session.get('user_id'))
        
        # 直接加载全部成员，不区分性别
        tree_data = build_tree_data(root_id, include_female=True)
        if not tree_data:
            return jsonify({'error': '无法构建以 ID %d 为根的族谱树，请检查该成员是否存在或是否有合法后代。' % root_id}), 400
        
        print("[API成功]返回节点: %s" % tree_data.get('name'))
        return jsonify(tree_data)
    
    except Exception as e:
        import traceback
        error_msg = "生成族谱时发生内部错误: %s\n%s" % (str(e), traceback.format_exc())
        print("[API错误]%s" % error_msg)
        return jsonify({'error': '服务器内部错误，请查看日志'}), 500

@main.route('/search')
@login_required
def search():
    """搜索功能 - 支持多条件搜索"""
    # 获取所有搜索参数
    query = request.args.get('q', '').strip()
    gender = request.args.get('gender', '')
    birth_year_from = request.args.get('birth_year_from', '')
    birth_year_to = request.args.get('birth_year_to', '')
    
    # 构建基础查询
    base_query = FamilyMember.query
    
    # 姓名/字号搜索
    if query:
        base_query = base_query.filter(
            FamilyMember.name.contains(query) | 
            FamilyMember.style_name.contains(query)
        )
    
    # 性别筛选
    if gender in ['male', 'female']:
        base_query = base_query.filter(FamilyMember.gender == gender)
    
    # 出生年份区间筛选
    if birth_year_from and birth_year_from.isdigit():
        from_date = datetime(int(birth_year_from), 1, 1).date()
        base_query = base_query.filter(FamilyMember.birth_date >= from_date)
    
    if birth_year_to and birth_year_to.isdigit():
        to_date = datetime(int(birth_year_to), 12, 31).date()
        base_query = base_query.filter(FamilyMember.birth_date <= to_date)
    
    results = base_query.all()
    
    return render_template('members.html', 
                         members=results, 
                         search_query=query,
                         search_gender=gender,
                         search_birth_from=birth_year_from,
                         search_birth_to=birth_year_to)

@main.route('/api/spouses/<int:member_id>')
@login_required
def api_spouses(member_id):
    """API: 获取指定成员的所有配偶列表（用于母亲选择）"""
    try:
        member = FamilyMember.query.get_or_404(member_id)
        spouses_data = []
        
        for spouse in member.spouses:
            spouses_data.append({
                'id': spouse.id,  # 使用配偶记录ID作为母亲的候选值
                'name': spouse.spouse_name,
                'birth_year': str(spouse.birth_date.year) if spouse.birth_date else '?'
            })
        
        return jsonify(spouses_data)
    
    except Exception as e:
        import traceback
        error_msg = f"获取配偶列表失败: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        return jsonify({'error': '服务器内部错误'}), 500

@main.route('/api/all-members')
@login_required
def api_all_members():
    """API: 获取所有成员列表（用于母亲选择的备选方案）"""
    try:
        all_members = FamilyMember.query.all()
        members_data = []
        
        for member in all_members:
            members_data.append({
                'id': member.id,
                'name': member.name,
                'style_name': member.style_name or '',
                'gender': member.gender
            })
        
        return jsonify(members_data)
    
    except Exception as e:
        import traceback
        error_msg = f"获取成员列表失败: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        return jsonify({'error': '服务器内部错误'}), 500

@main.route('/api/male-members')
@login_required
def api_male_members():
    """API: 获取所有男性成员列表（用于父亲选择）"""
    try:
        male_members = FamilyMember.query.filter_by(gender='male').all()
        members_data = []
        
        for member in male_members:
            members_data.append({
                'id': member.id,
                'name': member.name,
                'style_name': member.style_name or '',
                'has_spouse': len(member.spouses) > 0
            })
        
        return jsonify(members_data)
    
    except Exception as e:
        import traceback
        error_msg = f"获取男性成员列表失败: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        return jsonify({'error': '服务器内部错误'}), 500

@main.route('/api/female-members')
@login_required
def api_female_members():
    """API: 获取所有女性成员列表（用于招亲场景母亲选择）"""
    try:
        female_members = FamilyMember.query.filter_by(gender='female').all()
        members_data = []
        
        for member in female_members:
            members_data.append({
                'id': member.id,
                'name': member.name,
                'style_name': member.style_name or '',
                'has_spouse': len(member.spouses) > 0
            })
        
        return jsonify(members_data)
    
    except Exception as e:
        import traceback
        error_msg = f"获取女性成员列表失败: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        return jsonify({'error': '服务器内部错误'}), 500

# --- 用户管理路由 ---
@main.route('/users')
@role_required('super_admin')
def user_list():
    """用户列表页面（仅超级管理员可访问）"""
    users = User.query.all()
    return render_template('users.html', users=users)

@main.route('/user/add', methods=['GET', 'POST'])
@role_required('super_admin')
def add_user():
    """添加新用户（仅超级管理员可访问）"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role', 'user')
        
        # 检查用户名是否已存在
        if User.query.filter_by(username=username).first():
            flash(f'用户名 "{username}" 已存在', 'error')
            return redirect(url_for('main.add_user'))
        
        # 创建新用户
        new_user = User(
            username=username,
            password_hash=generate_password_hash(password, method='pbkdf2:sha256'),
            role=role
        )
        db.session.add(new_user)
        db.session.commit()
        
        flash(f'用户 "{username}" 创建成功', 'success')
        return redirect(url_for('main.user_list'))
    
    return render_template('user_form.html', edit_user=None)

@main.route('/user/<int:id>/edit', methods=['GET', 'POST'])
@role_required('super_admin')
def edit_user(id):
    """编辑用户（仅超级管理员可访问）"""
    user = User.query.get_or_404(id)
    
    # 不允许编辑admin用户
    if user.username == 'admin':
        flash('不能编辑默认admin用户', 'error')
        return redirect(url_for('main.user_list'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # 检查用户名是否已被其他用户使用
        existing_user = User.query.filter_by(username=username).first()
        if existing_user and existing_user.id != id:
            flash(f'用户名 "{username}" 已被其他用户使用', 'error')
            return redirect(url_for('main.edit_user', id=id))
        
        # 更新用户信息
        user.username = username
        if password:  # 如果提供了新密码则更新
            user.password_hash = generate_password_hash(password, method='pbkdf2:sha256')
        
        db.session.commit()
        flash(f'用户 "{username}" 更新成功', 'success')
        return redirect(url_for('main.user_list'))
    
    return render_template('user_form.html', edit_user=user)

# --- 数据审计路由 ---
@main.route('/audit')
@role_required('super_admin')
def audit_family_data():
    """族谱数据完整性审计（仅超级管理员可访问）"""
    from collections import defaultdict
    
    all_members = FamilyMember.query.all()
    
    # 1. 检测同代重名
    member_generations = {}
    duplicates_by_generation = defaultdict(lambda: defaultdict(list))
    
    def get_generation(member_id, visited=None):
        if visited is None:
            visited = set()
        if member_id in visited:
            return 0  # 循环引用，返回0代
        visited.add(member_id)
        
        member = FamilyMember.query.get(member_id)
        if not member or not member.father_id:
            return 1  # 根节点为第1代
        
        parent_gen = get_generation(member.father_id, visited.copy())
        return parent_gen + 1
    
    for member in all_members:
        gen = get_generation(member.id)
        member_generations[member.id] = gen
        duplicates_by_generation[gen][member.name].append(member.id)
    
    duplicate_names_by_generation = []
    for gen, names in duplicates_by_generation.items():
        for name, ids in names.items():
            if len(ids) > 1:
                duplicate_names_by_generation.append({
                    'generation': gen,
                    'name': name,
                    'ids': ids,
                    'count': len(ids)
                })
    
    # 2. 检测孤儿节点（父母ID指向不存在的记录）
    orphaned_members = []
    all_ids = {m.id for m in all_members}
    
    for member in all_members:
        issues = []
        if member.father_id and member.father_id not in all_ids:
            issues.append(f"父亲ID {member.father_id} 不存在")
        if member.mother_id and member.mother_id not in all_ids:
            issues.append(f"母亲ID {member.mother_id} 不存在")
        
        if issues:
            orphaned_members.append({
                'id': member.id,
                'name': member.name,
                'issue': ', '.join(issues)
            })
    
    # 3. 检测循环引用
    circular_references = []
    
    def has_circular_reference(start_id, current_id, visited=None):
        if visited is None:
            visited = set()
        if current_id in visited:
            return current_id == start_id
        visited.add(current_id)
        
        member = FamilyMember.query.get(current_id)
        if not member or not member.father_id:
            return False
        
        return has_circular_reference(start_id, member.father_id, visited)
    
    for member in all_members:
        if has_circular_reference(member.id, member.id):
            circular_references.append({
                'root_id': member.id,
                'root_name': member.name
            })
    
    # 4. 构建完整成员列表（带代际信息）
    members_with_generation = []
    for member in all_members:
        members_with_generation.append({
            'id': member.id,
            'name': member.name,
            'father_id': member.father_id,
            'mother_id': member.mother_id,
            'birth_date': member.birth_date.strftime('%Y-%m-%d') if member.birth_date else None,
            'death_date': member.death_date.strftime('%Y-%m-%d') if member.death_date else None,
            'generation': member_generations.get(member.id, 1)
        })
    
    report = {
        'duplicate_names_by_generation': duplicate_names_by_generation,
        'orphaned_members': orphaned_members,
        'circular_references': circular_references,
        'all_members': members_with_generation
    }
    
    return render_template('audit_report.html', report=report)


# --- 日志管理路由 ---
@main.route('/logs/login')
@role_required('super_admin')
def login_logs():
    """查看登录日志（仅超级管理员可访问）"""
    page = request.args.get('page', 1, type=int)
    user_id = request.args.get('user_id', type=int)
    
    paginated = get_login_logs(page=page, per_page=20, user_id=user_id)
    
    return render_template('login_logs.html', 
                           logs=paginated.items, 
                           pagination=paginated,
                           user_id=user_id)


@main.route('/logs/operation')
@role_required('super_admin')
def operation_logs():
    """查看操作日志（仅超级管理员可访问）"""
    page = request.args.get('page', 1, type=int)
    user_id = request.args.get('user_id', type=int)
    module = request.args.get('module')
    
    paginated = get_operation_logs(page=page, per_page=20, user_id=user_id, module=module)
    
    return render_template('operation_logs.html', 
                           logs=paginated.items, 
                           pagination=paginated,
                           user_id=user_id,
                           module=module)


# --- 备份管理路由 ---
@main.route('/backup')
@role_required('super_admin')
def backup_list():
    """备份管理页面（仅超级管理员可访问）"""
    page = request.args.get('page', 1, type=int)
    paginated = get_backup_records(page=page, per_page=20)
    
    return render_template('backup.html', 
                           backups=paginated.items, 
                           pagination=paginated)


@main.route('/backup/create', methods=['POST'])
@role_required('super_admin')
def create_backup_action():
    """手动创建备份（仅超级管理员可访问）"""
    try:
        backup_path = create_backup('manual')
        
        # 记录操作日志
        log_operation(session['user_id'], 
                      User.query.get(session['user_id']).username,
                      'create_backup', 
                      'system',
                      operation_detail=f'手动创建备份: {backup_path}')
        
        if backup_path:
            flash(f'备份成功！文件: {backup_path}', 'success')
        else:
            flash('备份失败，请查看日志', 'error')
    except Exception as e:
        flash(f'备份失败: {str(e)}', 'error')
    
    return redirect(url_for('main.backup_list'))


@main.route('/backup/restore/<int:backup_id>', methods=['POST'])
@role_required('super_admin')
def restore_backup_action(backup_id):
    """从备份恢复（仅超级管理员可访问）"""
    from models import BackupRecord
    
    backup = BackupRecord.query.get_or_404(backup_id)
    
    try:
        success = restore_backup(backup.backup_path)
        
        # 记录操作日志
        log_operation(session['user_id'], 
                      User.query.get(session['user_id']).username,
                      'restore_backup', 
                      'system',
                      target_id=backup_id,
                      target_name=backup.backup_path,
                      operation_detail=f'从备份恢复: {backup.backup_path}')
        
        if success:
            flash(f'恢复成功！从备份: {backup.backup_path}', 'success')
        else:
            flash('恢复失败，请查看日志', 'error')
    except Exception as e:
        flash(f'恢复失败: {str(e)}', 'error')
    
    return redirect(url_for('main.backup_list'))


# --- 家族配置管理路由 ---
@main.route('/config')
@role_required('super_admin')
def config_list():
    """家族配置管理页面（仅超级管理员可访问）"""
    configs = FamilyConfig.query.all()
    return render_template('config.html', configs=configs)


@main.route('/config/edit/<string:config_key>', methods=['GET', 'POST'])
@role_required('super_admin')
def config_edit(config_key):
    """编辑家族配置（仅超级管理员可访问）"""
    config = FamilyConfig.query.filter_by(config_key=config_key).first_or_404()
    
    if request.method == 'POST':
        new_value = request.form.get('config_value', '').strip()
        
        # 保存配置
        config.config_value = new_value
        config.updated_at = datetime.now()
        db.session.commit()
        
        # 记录操作日志
        log_operation(session['user_id'], 
                      User.query.get(session['user_id']).username,
                      'edit_config', 
                      'system',
                      target_id=config.id,
                      target_name=config.description,
                      operation_detail=f'配置键: {config_key}')
        
        flash(f'「{config.description}」更新成功！', 'success')
        return redirect(url_for('main.config_list'))
    
    return render_template('config_edit.html', config=config)


@main.route('/config/update', methods=['POST'])
@role_required('super_admin')
def config_update():
    """批量更新家族配置（API）"""
    try:
        # 获取配置数据
        family_intro = request.form.get('family_intro', '').strip()
        hometown_residence = request.form.get('hometown_residence', '').strip()
        hometown_customs = request.form.get('hometown_customs', '').strip()
        hometown_culture = request.form.get('hometown_culture', '').strip()
        
        # 更新配置
        config_keys = {
            'family_intro': ('家族简介', family_intro),
            'hometown_residence': ('祖居地介绍', hometown_residence),
            'hometown_customs': ('风土人情介绍', hometown_customs),
            'hometown_culture': ('家族文化介绍', hometown_culture)
        }
        
        for key, (desc, value) in config_keys.items():
            config = FamilyConfig.query.filter_by(config_key=key).first()
            if config:
                config.config_value = value
                config.updated_at = datetime.now()
            else:
                # 如果配置不存在，创建新的
                new_config = FamilyConfig(
                    config_key=key,
                    config_value=value,
                    description=desc,
                    status='success'
                )
                db.session.add(new_config)
        
        db.session.commit()
        
        # 记录操作日志
        log_operation(session['user_id'], 
                      User.query.get(session['user_id']).username,
                      'update_config', 
                      'system',
                      operation_detail='批量更新家族配置')
        
        flash('家族配置更新成功！', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'更新失败: {str(e)}', 'error')
    
    return redirect(url_for('main.config_list'))
