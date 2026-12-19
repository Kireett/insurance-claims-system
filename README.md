# 保险理赔服务系统 · Insurance Claims Service System

一个基于 **Django + Vue 3 + MySQL/SQLite** 的前后端分离保险业务系统，个人本科毕业设计。项目覆盖保险产品展示、在线投保、模拟支付、保单管理、理赔申请与后台审核，并实现了带卷积核增强的图形验证码模块。

![登录界面：图形验证码](docs/screenshots/login.png)

> 截图来自本项目实际运行页面。仓库只包含源代码、迁移与演示数据脚本，不包含任何真实客户资料、上传的证件或原始论文。

## 功能与业务范围

- **用户与角色**：通过 `SysUser.is_admin` 区分普通用户与管理员，分别进入用户端和管理端界面。
- **保险产品**：维护重疾险、医疗险、意外险等产品信息，展示价格、保障期限、适用年龄、条款与理赔说明。
- **投保与支付**：登记投保人/被保险人/受益人信息，生成待支付保单；模拟支付后保单转为生效中；支持对满足条件的保单续保、退保及修改投保信息。
- **理赔服务**：用户选择有效保单、填写事故与索赔信息并上传材料；仅接收 JPG/PNG/PDF 且单文件不超过 5 MB；可查看个人理赔记录、取消尚未处理的申请。
- **后台管理**：管理员可检索用户、保单与理赔申请，对理赔进行通过或拒绝，并记录处理时间。
- **图形验证码**：生成 4 位字母数字验证码，Pillow 绘制随机颜色、干扰线与噪点，NumPy/SciPy 卷积核进行图像锐化增强，通过 HTTP 接口返回图片并校验。这里的“卷积”是图像卷积增强，**没有训练 CNN 或宣称识别准确率**。

## 技术栈

| 层次 | 技术 |
|---|---|
| 后端 | Python 3.11、Django 5.1.5、Django ORM、原生类视图、`JsonResponse` |
| 数据与序列化 | MySQL 8（生产/原始配置）或 SQLite（本地开箱运行）、Django REST Framework Serializer |
| 前端 | Vue 3、Vue Router 4、Vuex 4、Element Plus、Axios、JavaScript、HTML/CSS |
| 安全验证 | Pillow、NumPy、SciPy、Django Session |
| 工程实践 | 虚拟环境、环境变量配置、migrations、Django TestCase、Git |

## 系统架构

```mermaid
flowchart LR
    U[浏览器<br/>Vue 3 + Element Plus] -->|Axios HTTP / JSON| D[Django 类视图]
    D --> ORM[Django ORM]
    ORM --> DB[(SQLite / MySQL)]
    D --> V[验证码服务<br/>Pillow + NumPy/SciPy]
    D --> F[理赔材料文件系统]
```

核心数据模型共 5 个：`SysUser` 用户、`Insurance` 保险产品、`PolicyHolder` 投保信息、`Policy` 保单、`Claim` 理赔申请。保单号、理赔编号设唯一约束；保单与理赔之间通过外键关联。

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
| `demo` | `Demo@123456` | 普通用户 |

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
# 后端：模型与登录/保单查询回归测试（4 项）
cd backend
.\.venv\Scripts\python.exe manage.py test user -v 2

# 前端：生产构建
cd frontend
npm run build
```

本次发布前实际执行结果：Django 4 项测试全部通过，Vue 生产构建成功。前端启动时可能出现旧依赖的 Sass 弃用提示与一个图标导出警告，属于非阻断提示。仓库当前没有配置 GitHub Actions 自动构建。

## 设计取舍与已知不足

这是一个以学习全流程开发为目标的课程/毕业设计原型，不应直接作为生产金融系统部署：

- 用户表使用自定义 `SysUser`，登录为演示实现；密码仍是明文存储、GET 传参，生产化应改用 Django 认证、密码哈希、POST/JSON 与 HTTPS。
- 图形验证码校验使用类变量保存最近结果，只适合单人演示；应改为按 `request.session` 隔离并一次性失效。
- 权限校验与状态约束目前主要依赖视图逻辑，部分管理接口未做完整后端鉴权；保单创建等组合操作应使用数据库事务与幂等约束。
- 暂未接入真实支付、短信/邮件、风控、审计日志、Docker 部署与 CI/CD。

这些不足已在 README 中明确列出，后续优化方向是：服务端 RBAC、事务与幂等、DRF 规范化、MySQL 索引与查询优化、Docker Compose 一键启动及自动化测试扩充。
