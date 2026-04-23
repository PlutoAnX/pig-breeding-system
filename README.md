# 生猪育种表型性状测定智能管理系统 - Render部署指南

## 项目结构

```
pig-breeding-system/
├── frontend/          # 前端静态文件（HTML/CSS/JS/图片）
├── backend/           # 后端Python FastAPI应用
│   ├── main.py        # 主程序（已适配Render环境）
│   ├── requirements.txt # Python依赖（包含PostgreSQL驱动）
│   ├── render.yaml    # Render部署配置
│   └── README.md      # 后端说明文档
└── README.md          # 本文件
```

## 🚀 快速部署到Render

### 1. 准备Git仓库
将本文件夹推送到GitHub仓库：
```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/你的用户名/你的仓库名.git
git push -u origin main
```

### 2. 部署后端API（Web Service）
1. 访问 [render.com](https://render.com) 并注册登录
2. 点击 **New +** → **Web Service**
3. 连接你的GitHub仓库
4. 配置服务：
   - **Name**: `pig-breeding-backend`（或其他名称）
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r backend/requirements.txt`
   - **Start Command**: `cd backend && uvicorn main:app --host 0.0.0.0 --port 10000`
5. 点击 **Advanced** → **Add Environment Variable**:
   - `SECRET_KEY`: 生成随机字符串（用于JWT加密）
   - `ALLOWED_ORIGINS`: `*`（允许所有来源，生产环境应指定前端域名）
6. 点击 **Create Web Service**
7. 等待部署完成，记下你的服务URL（如：`https://pig-breeding-backend.onrender.com`）

### 3. 部署前端（Static Site）
1. 在Render控制台点击 **New +** → **Static Site**
2. 连接同一个GitHub仓库
3. 配置静态站点：
   - **Name**: `pig-breeding-frontend`
   - **Build Command**: 留空
   - **Publish Directory**: `frontend`
4. 点击 **Create Static Site**
5. 等待部署完成，记下你的前端URL（如：`https://pig-breeding-frontend.onrender.com`）

### 4. 连接前后端
1. 修改前端API地址：
   - 打开 `frontend/index.html`
   - 找到 `<script>` 标签中的 `window.API_BASE_URL`
   - 将其值改为你的后端URL（如：`https://pig-breeding-backend.onrender.com`）
2. 重新部署前端（或直接在线编辑后提交）

### 5. 测试系统
1. 访问前端URL
2. 使用以下默认账号登录：
   - 管理员：`admin` / `123456`
   - 操作员：`operator` / `123456`
   - 普通用户：`user` / `123456`
   - 访客：`guest` / `123456`
3. 验证功能是否正常

## ⚙️ 配置说明

### 后端环境变量
| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `DATABASE_URL` | PostgreSQL连接字符串 | Render自动提供 |
| `SECRET_KEY` | JWT加密密钥 | 必须设置 |
| `ALLOWED_ORIGINS` | 允许的CORS源 | `*`（开发） |

### 数据库
- Render自动创建并管理PostgreSQL数据库
- 首次启动时会自动创建数据表和默认用户
- 如需重置数据库，在Render控制台重启服务即可

### 前端配置
- 默认使用模拟登录（开发模式）
- 设置 `window.API_BASE_URL` 后切换为真实API
- 支持离线演示和在线部署两种模式

## 🔧 故障排除

### 后端无法启动
1. 检查Render日志中的错误信息
2. 确认 `requirements.txt` 依赖正确
3. 验证环境变量是否设置

### 前端无法连接后端
1. 检查浏览器控制台Network标签
2. 确认CORS配置正确（后端 `ALLOWED_ORIGINS` 包含前端域名）
3. 验证后端URL是否正确

### 数据库连接失败
1. 确认Render PostgreSQL服务正常
2. 检查 `DATABASE_URL` 格式（自动提供）
3. 如需本地测试，可修改 `main.py` 使用SQLite

## 📁 文件说明

### 后端文件
- `backend/main.py` - 主程序，已适配Render环境
- `backend/requirements.txt` - Python依赖包
- `backend/render.yaml` - Render部署配置（可选）
- `backend/README.md` - 后端详细文档

### 前端文件
- `frontend/index.html` - 登录页面（已配置API切换）
- `frontend/main_page.html` - 系统主界面
- 其他HTML文件 - 各功能模块页面
- 图片文件 - 系统图标和背景

## 🎯 开发模式

### 本地运行后端
```bash
cd backend
pip install -r requirements.txt
python main.py
```
访问：http://localhost:8000/docs

### 本地运行前端
直接打开 `frontend/index.html` 文件即可

## 📞 支持

如遇问题：
1. 查看Render部署日志
2. 检查浏览器开发者工具控制台
3. 参考后端 `backend/README.md` 文档

---

**系统设计为毕业设计演示版本，生产环境需进一步完善安全性和功能。**

祝您部署顺利！