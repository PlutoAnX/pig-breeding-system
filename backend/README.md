# 生猪育种表型性状测定智能管理系统 - 后端

基于 Python FastAPI 的极简后端实现，优先可用性。

## 🚀 快速开始

### 1. 环境要求
- Python 3.8+
- MySQL 5.7+（或使用SQLite简化）

### 2. 安装依赖
```bash
cd backend
pip install -r requirements.txt
```

### 3. 数据库配置
#### 选项A：使用MySQL（推荐）
1. 安装MySQL并启动服务
2. 创建数据库：
```sql
CREATE DATABASE pig_breeding CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
3. 修改 `main.py` 中的 `DATABASE_URL`：
```python
DATABASE_URL = "mysql+pymysql://root:你的密码@localhost:3306/pig_breeding"
```

#### 选项B：使用SQLite（最简）
1. 修改 `main.py` 中的 `DATABASE_URL`：
```python
DATABASE_URL = "sqlite:///./pig_breeding.db"
```
2. 无需安装MySQL，直接运行

### 4. 运行服务
```bash
# 开发模式（自动重载）
python main.py

# 或直接使用uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

服务启动后访问：http://localhost:8000/docs 查看API文档

### 5. 初始化数据
系统首次运行会自动创建数据表，并自动创建四种角色的默认用户：

- **管理员** (admin/123456) - 拥有所有权限，可看到系统设置菜单
- **操作员** (operator/123456) - 可创建采样计划、提交性状数据
- **普通用户** (user/123456) - 可查看数据，无创建权限
- **访客** (guest/123456) - 仅可浏览公开数据

如需手动注册用户，可使用以下API：

```bash
# 注册管理员
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"123456","role":"管理员"}'
```

## 📡 API 接口

### 管理员接口
- `GET /api/admin/users` - 获取所有用户列表（仅管理员）

### 认证接口
- `POST /api/auth/register` - 用户注册
- `POST /api/auth/login` - 用户登录
- `GET /api/auth/me` - 获取当前用户

### 采样管理
- `POST /api/sampling/plans` - 创建采样计划
- `GET /api/sampling/plans` - 获取采样计划列表

### 性状数据
- `POST /api/traits/results` - 提交性状测定结果
- `GET /api/traits/results` - 查询性状数据
- `GET /api/traits/stats` - 获取统计信息

### 数据看板
- `GET /api/dashboard/summary` - 系统概览

## 🔧 前端对接

修改前端页面的API调用地址为后端服务：

```javascript
// 原前端模拟登录代码修改为：
axios.post('http://localhost:8000/api/auth/login', {
  username: this.loginForm.username,
  password: this.loginForm.password
}).then(response => {
  // 处理响应
  localStorage.setItem('token', response.data.access_token);
  localStorage.setItem('userInfo', JSON.stringify(response.data.user));
});
```

## 📊 数据库设计

### 核心表结构
1. **users** - 用户表
2. **sample_plans** - 采样计划表
3. **sample_data** - 样本数据表（预留）
4. **trait_results** - 性状测定结果表

### 数据关系
- 一个用户可以创建多个采样计划
- 一个采样计划包含多个样本数据
- 一个样本可以有多个性状测定结果

## 🎯 开发进度

### ✅ 已完成
- 基础FastAPI框架
- 用户认证系统（JWT + BCrypt）
- 采样计划管理
- 性状数据管理
- 数据看板统计

### ⏳ 待完成（根据时间安排）
- 文件上传接口
- Excel报表导出
- 更多查询筛选功能
- 前端完整对接

## 📝 论文配合

### 系统架构
- 前后端分离架构
- RESTful API设计
- JWT令牌认证
- MySQL数据库

### 技术栈
- 前端：Vue.js + Element-UI + Tailwind CSS
- 后端：Python FastAPI + SQLAlchemy
- 数据库：MySQL / SQLite
- 部署：本地运行，可扩展至Docker

## 🆘 常见问题

### 1. 端口被占用
```bash
# 修改端口
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

### 2. MySQL连接失败
- 检查MySQL服务是否启动
- 确认用户名密码正确
- 尝试使用SQLite简化

### 3. 依赖安装失败
```bash
# 使用清华镜像源
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 📞 技术支持

如遇问题，请检查：
1. 控制台错误信息
2. 数据库连接状态
3. 前端控制台Network请求

系统设计为极简版本，满足基本演示需求，生产环境需进一步完善。