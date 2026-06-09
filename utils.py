# utils.py
# 【关键】从 extensions 导入 db，避免循环导入
from extensions import db
from models import FamilyMember

def build_tree_data(member_id, visited=None, is_root=True, include_female=True):
    if visited is None:
        visited = set()
    
    if member_id in visited:
        print(f"循环引用，跳过 ID: {member_id}")
        return None
    
    # 【关键】使用全局的 db.session
    member = FamilyMember.query.get(member_id)
    if not member:
        print(f"成员 ID {member_id} 不存在")
        return None

    # 如果不包含女性且当前成员是女性，跳过
    if not include_female and member.gender == 'female':
        print(f"不包含女性，跳过成员 ID: {member_id} ({member.name})")
        return None

    visited.add(member_id)

    # 【修复】同时查询父亲和母亲的子女，避免遗漏
    children_from_father = FamilyMember.query.filter(FamilyMember.father_id == member_id).all()
    children_from_mother = FamilyMember.query.filter(FamilyMember.mother_id == member_id).all()
    
    # 合并子女列表并去重（避免父母相同的情况）
    all_children = {child.id: child for child in children_from_father + children_from_mother}.values()
    
    # 如果不包含女性，过滤掉女性子女
    if not include_female:
        all_children = [child for child in all_children if child.gender != 'female']
        print(f"📊 过滤后剩余 {len(all_children)} 个男性子女")

    # 获取配偶信息
    spouses_data = []
    for spouse in member.spouses:
        spouses_data.append({
            'name': spouse.spouse_name,
            'birth_date': spouse.birth_date.strftime('%Y-%m-%d') if spouse.birth_date else None,
            'marriage_date': spouse.marriage_date.strftime('%Y-%m-%d') if spouse.marriage_date else None
        })

    children_data = []
    for child in all_children:
        child_tree = build_tree_data(child.id, visited.copy(), is_root=False, include_female=include_female)
        if child_tree:
            children_data.append(child_tree)

    node_data = {
        "id": member.id,
        "name": member.name or "未知",
        "style_name": member.style_name or "",
        "gender": member.gender or "male",  # 添加性别信息
        "birth_year": str(member.birth_date.year) if member.birth_date else "?",
        "death_year": str(member.death_date.year) if member.death_date else "?",
        "is_root": is_root,  # 标记是否为根节点
        "spouses": spouses_data,  # 配偶信息
        "children_count": len(children_data),  # 子女数量
        "avatar": '/' + member.avatar if member.avatar else None,
        # 父母信息
        "father_id": member.father_id,
        "mother_id": member.mother_id,
        # 优先使用直接存储的姓名，其次使用家族成员查询
        "father_name": member.father_name if member.father_name else (FamilyMember.query.get(member.father_id).name if member.father_id else None),
        "mother_name": member.mother_name if member.mother_name else (FamilyMember.query.get(member.mother_id).name if member.mother_id else None)
    }
    
    # 【关键】确保 children 字段始终存在，即使为空列表
    node_data["children"] = children_data if children_data else []

    print(f"构建节点: {member.name} (ID:{member.id}), 性别:{member.gender}, 子女数:{len(children_data)}")
    return node_data