# 保险理赔服务系统 · Insurance Claims Service System

一个基于 **Django + Vue 3 + MySQL/SQLite** 的前后端分离保险业务系统，个人本科毕业设计。项目覆盖保险产品展示、在线投保、模拟支付、保单管理、理赔申请与后台审核，并实现了带卷积核增强的图形验证码模块。

![登录界面：图形验证码](docs/screenshots/login.png)

> 截图来自本项目实际运行页面。仓库只包含源代码、迁移与演示数据脚本，不包含任何真实客户资料、上传的证件或原始论文。

## 功能与业务范围

- **用户与 RBAC**：`SysUser.role` 区分投保人/普通用户、理赔员、管理员；服务端视图统一校验登录 Session 与角色，普通用户只能查看和操作自己的数据。
- **保险产品**：维护重疾险、医疗险、意外险等产品信息，展示价格、保障期限、适用年龄、条款与理赔说明。
- **投保与支付**：登记投保人/被保险人/受益人信息，生成待支付保单；`transaction.atomic` 保证投保信息与保单同时成功/回滚；支付更新使用行锁，只允许本人支付待支付保单；支持续保、退保及修改待生效投保信息。
- **理赔服务**：用户选择有效保单、填写事故与索赔信息并上传材料；仅接收 JPG/PNG/PDF 且单文件不超过 5 MB；可查看个人理赔记录、取消尚未处理的申请。
- **理赔状态机与审核**：`submitted → under_review → approved/rejected → paid`，仅 submitted 可由申请人取消；审核角色只能处理 submitted/under_review，重复通过/拒绝或跳过审核会被拒绝，并记录处理时间与审核意见。
- **操作审计**：关键操作写入 `audit_log`：操作人/角色快照、动作、对象类型与编号、脱敏后的变更摘要、来源 IP、时间；管理员通过 `/user/audit-logs/` 查询。密码、银行卡号、CVV 不入日志。
- **图形验证码**：生成 4 位字母数字验证码，Pillow 绘制随机颜色、干扰线与噪点，NumPy/SciPy 卷积核进行图像锐化增强；按 Django Session 隔离、5 分钟有效、一次性校验。这里的“卷积”是图像增强，**没有训练 CNN 或宣称识别准确率**。
- **密码与会话**：密码使用 Django PBKDF2 哈希，登录改为 POST 表单并创建服务端 Session；接口响应不返回密码字段；Axios 携带 Session Cookie。

## 技术栈

| 层次 | 技术 |
|---|---|
| 后端 | Python 3.11、Django 5.1.5、Django ORM、原生类视图、`JsonResponse` |
| 数据与序列化 | MySQL 8（原始配置）或 SQLite（零配置运行）、Django REST Framework Serializer |
| 前端 | Vue 3、Vue Router 4、Vuex 4、Element Plus、Axios、JavaScript、HTML/CSS |
| 安全验证 | Pillow、NumPy、SciPy、Django Session |
| 工程实践 | 虚拟环境、环境变量配置、migrations、`transaction.atomic` / `select_for_update`、Django TestCase、RBAC、审计日志、Git |

## 系统架构

```mermaid
flowchart LR
    U[浏览器<br/>Vue 3 + Element Plus] -->|Axios HTTP / JSON| D[Django 类视图]
    D --> ORM[Django ORM]
    ORM --> DB[(SQLite / MySQL)]
    D --> V[验证码服务<br/>Pillow + NumPy/SciPy]
    D --> F[理赔材料文件系统]
```

核心业务模型 5 个：`SysUser` 用户、`Insurance` 保险产品、`PolicyHolder` 投保信息、`Policy` 保单、`Claim` 理赔申请，另有 `AuditLog` 操作日志。保单号、理赔编号设唯一约束；保单与理赔之间通过外键关联。角色权限矩阵：管理员可管理用户/保单并查看审计；理赔员可查询和审核理赔但不能管理用户；投保人只能操作本人保单与理赔。

## 目录结构

```text
insurance-claims-system/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── myproject/             # Django 配置与根路由
│   └── user/                  # 模型、业务接口、验证码、迁移、回归测试
├── frontend/
│   ├── package.json / package-lock.json
│   ├── public/
│   ├── src/                   # 页面、布局、路由、请求封装与静态资源
│   └── vue.config.js
├── docs/screenshots/
└── README.md
```

## 本地运行

环境：Windows 10/11、Python 3.11、Node.js 18+（本项目在 Node 24.24.0 下构建通过）、npm。

### 1. 后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

`settings.py` 默认在本地使用 SQLite（`backend/db.sqlite3`），无需安装数据库服务即可运行。`seed_demo` 会写入明确标注“演示”的测试产品、用户、一份保单和一条待审核理赔，便于直接体验。

本地演示账号（仅用于演示库）：

| 账号 | 密码 | 角色 |
|---|---|---|
| `admin` | `Admin@123456` | 管理员 |
| `adjuster` | `Adjuster@123456` | 理赔员 |
| `demo` | `Demo@123456` | 投保人/普通用户 |

如需使用 MySQL，先在 MySQL 中创建空数据库，然后设置环境变量后执行迁移：

```powershell
$env:DJANGO_DB_ENGINE='mysql'
$env:MYSQL_HOST='127.0.0.1'; $env:MYSQL_PORT='3306'
$env:MYSQL_DATABASE='your_database'; $env:MYSQL_USER='your_user'; $env:MYSQL_PASSWORD='your_password'
.\.venv\Scripts\python.exe manage.py migrate
```

可用配置项见 `backend/.env.example`。请勿把真实 `.env`、密钥或生产数据库提交到仓库。

### 2. 前端

```powershell
cd frontend
npm install
npm run serve
```

打开 `http://127.0.0.1:8080/#/login`。前端默认请求 `http://127.0.0.1:8000` 的后端。首次编译可能需要数十秒；生产构建使用 `npm run build`。

## 测试与验证

```powershell
# 后端：17 项回归测试
cd backend
.\.venv\Scripts\python.exe manage.py test user -v 2

# 前端：生产构建
cd frontend
npm run build
```

本次发布前实际执行结果：Django **17 项测试全部通过**（在 SQLite 与 MySQL 8.0 两种配置下均通过），Vue 生产构建成功。测试覆盖密码哈希与不泄露、Session 登出、未登录 401、验证码按会话隔离/一次性/过期、管理员/理赔员/投保人越权 403、跨用户数据隔离、投保事务与审计、支付归属与状态、理赔状态机合法/非法流转、取消后不可审核、审计查询等。前端启动时可能出现旧依赖的 Sass 弃用提示与一个图标导出警告，属于非阻断提示。仓库当前没有配置 GitHub Actions 自动构建。

## 设计取舍与已知不足

这是一个以学习全流程开发为目标的课程/毕业设计原型，即使已补上基础 RBAC、事务、密码哈希和审计，也不应直接作为生产金融系统部署：

- 仍是自定义 `SysUser` + Session 认证，未接入企业 SSO、多因素认证、密码找回/锁定策略；本地 HTTP 仅用于开发演示，正式部署必须 HTTPS、关闭 DEBUG、限制 Host/CORS。
- 关键写入路径已使用事务/行锁和状态校验，但尚未做高并发压测、分布式锁、异步任务/消息队列与幂等请求号。
- 操作审计覆盖登录、投保、支付、续保/退保/修改、理赔提交/取消/审核/赔付、删除等主要动作；尚未做日志防篡改/归档、告警和可视化报表。
- 支付仍是本地状态模拟，未接真实支付渠道；验证码为规则图形增强而非深度学习模型；前端管理端菜单尚未按三角色做细粒度隐藏，后端接口已强制校验。
- 未接入 Docker、CI/CD、生产 WSGI/反向代理、监控与备份演练。

后续方向：DRF 规范化与 OpenAPI、MySQL 索引/慢查询压测、Redis 缓存与限流、Celery、Docker Compose、CI 以及更完整的端到端测试。
