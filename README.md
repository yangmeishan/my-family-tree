# 横山沛郡族谱 (Family Tree System)

一个基于 Flask 的家族族谱管理系统，支持成员管理、族谱可视化、用户权限控制等功能。

## 安装依赖

```bash
pip install -r requirements.txt
```

## 环境配置

项目已包含 `.env` 文件，包含以下配置：
- `SECRET_KEY`: Flask 会话密钥
- `FLASK_APP`: 应用入口
- `FLASK_ENV`: 运行环境

**注意**: 生产环境中请修改 `SECRET_KEY` 为更安全的随机字符串。

## 运行应用

```bash
python app.py
```

应用将在 `http://127.0.0.1:5000` 启动。

## 默认管理员账户

- **用户名**: admin
- **密码**: admin123
- **角色**: super_admin

首次运行时会自动创建此账户。

## 主要功能

1. **用户管理**: 登录/登出、角色权限控制（user/admin/super_admin）
2. **成员管理**: 添加、编辑、删除家族成员
3. **族谱图**: D3.js 驱动的交互式可视化族谱树
4. **数据审计**: 管理员可审计数据完整性，检测重名、循环引用等问题

## 技术栈

- **后端**: Flask + SQLAlchemy
- **前端**: Jinja2 + D3.js + Bootstrap
- **数据库**: SQLite
- **可视化**: Graphviz (可选)

## 目录结构

```
family_tree_system/
├── app.py              # 应用入口
├── models.py           # 数据模型
├── views.py            # 路由和视图
├── auth.py             # 认证和权限
├── utils.py            # 工具函数
├── .env                # 环境变量
├── requirements.txt    # 依赖列表
└── templates/          # HTML 模板
    ├── base.html
    ├── login.html
    ├── members.html
    ├── family_tree.html
    ├── users.html
    └── audit_report.html
```

## 注意事项

1. **数据完整性**: 使用"数据审计"功能定期检查数据库中的重名、孤儿节点和循环引用问题
2. **同名处理**: 建议为同名人员添加区分标识（如序号、别名）避免混淆
3. **IDE 警告**: VSCode 可能会报告 Jinja2 模板语法错误，这是正常的 linter 误报，不影响运行

## 故障排除

### 端口被占用
如果 5000 端口被占用，修改 `app.py` 中的端口：
```python
app.run(debug=True, port=5001)
```

### 数据库问题
删除 `instance/family_tree.db` 文件后重启应用将重新创建数据库。

### IDE 误报
如果 VSCode 报告 JavaScript 错误，尝试：
1. 重启 TypeScript 服务器（Ctrl+Shift+P → "Restart TS Server"）
2. 或重载窗口（Ctrl+Shift+P → "Reload Window"）
