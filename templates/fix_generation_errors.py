# fix_generation_errors.py
from models import db, FamilyMember

def fix_generations():
    # 1. 找出所有“父亲是朱一”的成员（应为第3代）
    zhu_yi_children = FamilyMember.query.filter(
        FamilyMember.father_id == 
        FamilyMember.query.filter(FamilyMember.name == '朱一').first().id
    ).all()
    
    print("朱一的子女（应为第3代）：", [m.name for m in zhu_yi_children])

    # 2. 找出所有“父亲是朱一一”的成员（应为第3代）
    zhu_yi_yi = FamilyMember.query.filter(FamilyMember.name == '朱一一').first()
    if zhu_yi_yi:
        zhu_yi_yi_children = FamilyMember.query.filter(FamilyMember.father_id == zhu_yi_yi.id).all()
        print("朱一一的子女：", [m.name for m in zhu_yi_yi_children])
    
    # 3. 检查“朱一一”的父亲是否为朱元璋
    zhu_yuanzhang = FamilyMember.query.filter(FamilyMember.name == '朱元璋').first()
    if zhu_yi_yi and zhu_yi_yi.father_id != zhu_yuanzhang.id:
        print(f"⚠️ 修正：将朱一一的父亲设为朱元璋（原父ID: {zhu_yi_yi.father_id}）")
        zhu_yi_yi.father_id = zhu_yuanzhang.id
        db.session.commit()

    # 4. 确保无成员的 father_id 指向“自己”或无效ID（防环）
    all_members = FamilyMember.query.all()
    for m in all_members:
        if m.father_id == m.id or m.mother_id == m.id:
            print(f"❌ 自指错误：{m.name} 父/母ID指向自身！")
        if m.father_id and not FamilyMember.query.get(m.father_id):
            print(f"❌ 无效父ID：{m.name} 的 father_id={m.father_id} 不存在")
    
    print("✅ 数据校验完成")