"""
生猪育种表型性状测定智能管理系统 - 后端主程序
极简 FastAPI 实现，优先可用性
"""
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime, timedelta
from typing import Optional, List, Literal
import bcrypt
import jwt
import os
from pydantic import BaseModel

# ==================== 配置 ====================
import os

# 从环境变量读取数据库URL，Render提供PostgreSQL，格式为postgres://，需转换为postgresql://
DATABASE_URL = os.environ.get('DATABASE_URL', '').replace('postgres://', 'postgresql://')
if not DATABASE_URL:
    # 开发环境回退到SQLite
    DATABASE_URL = "sqlite:///./pig_breeding.db"
    print("⚠️ 使用SQLite数据库（开发模式）")

SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# ==================== 数据库初始化 ====================
engine = create_engine(DATABASE_URL, echo=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==================== 数据模型 ====================
class User(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(100), nullable=False)
    role = Column(String(20), default="普通用户")  # 管理员/操作员/普通用户/访客
    created_at = Column(DateTime, default=datetime.now)

class SamplePlan(Base):
    """采样计划表"""
    __tablename__ = "sample_plans"

    id = Column(Integer, primary_key=True, index=True)
    plan_name = Column(String(100), nullable=False)
    description = Column(Text)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    status = Column(String(20), default="pending")  # pending/running/completed
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.now)

    # 关系
    creator = relationship("User")

class SampleData(Base):
    """样本数据表"""
    __tablename__ = "sample_data"

    id = Column(Integer, primary_key=True, index=True)
    sample_id = Column(String(50), unique=True, index=True, nullable=False)  # 样本编号
    animal_id = Column(String(50))  # 动物编号
    breed = Column(String(50))  # 品种
    age = Column(Integer)  # 月龄
    weight = Column(Float)  # 体重
    location = Column(String(100))  # 采样地点
    sampling_date = Column(DateTime)
    operator_id = Column(Integer, ForeignKey("users.id"))
    plan_id = Column(Integer, ForeignKey("sample_plans.id"))
    created_at = Column(DateTime, default=datetime.now)

    # 关系
    operator = relationship("User")
    plan = relationship("SamplePlan")

class TraitResult(Base):
    """性状测定结果表"""
    __tablename__ = "trait_results"

    id = Column(Integer, primary_key=True, index=True)
    sample_id = Column(String(50), nullable=False)
    trait_type = Column(String(50), nullable=False)  # rib_number, intramuscular_fat, lean_meat_rate, backfat_thickness, eyes_muscle, sow_score
    value = Column(Float, nullable=False)  # 测定值
    unit = Column(String(20))  # 单位
    measured_at = Column(DateTime, default=datetime.now)
    operator_id = Column(Integer, ForeignKey("users.id"))
    notes = Column(Text)  # 备注
    created_at = Column(DateTime, default=datetime.now)

    # 关系
    operator = relationship("User")

# 创建所有表
Base.metadata.create_all(bind=engine)


# ==================== Pydantic模型 ====================
class UserCreate(BaseModel):
    username: str
    password: str
    role: Literal["管理员", "操作员", "普通用户", "访客"] = "普通用户"

class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    created_at: datetime

    class Config:
        orm_mode = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class SamplePlanCreate(BaseModel):
    plan_name: str
    description: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: str = "pending"

class SamplePlanResponse(BaseModel):
    id: int
    plan_name: str
    description: Optional[str]
    status: str
    created_by: Optional[int]
    created_at: datetime

    class Config:
        orm_mode = True

class TraitResultCreate(BaseModel):
    sample_id: str
    trait_type: str
    value: float
    unit: Optional[str] = None
    notes: Optional[str] = None

class TraitResultResponse(BaseModel):
    id: int
    sample_id: str
    trait_type: str
    value: float
    unit: Optional[str]
    measured_at: datetime
    operator_id: Optional[int]

    class Config:
        orm_mode = True

# ==================== 工具函数 ====================
def get_db():
    """数据库会话依赖"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def hash_password(password: str) -> str:
    """密码加密"""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return bcrypt.checkpw(
        plain_password.encode('utf-8'),
        hashed_password.encode('utf-8')
    )

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """创建JWT Token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """获取当前用户"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的认证信息"
            )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token已过期"
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证失败"
        )

    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在"
        )
    return user

def get_current_admin(current_user: User = Depends(get_current_user)):
    """验证管理员权限"""
    if current_user.role != "管理员":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，需要管理员权限"
        )
    return current_user

def get_current_operator_or_above(current_user: User = Depends(get_current_user)):
    """验证操作员及以上权限（管理员、操作员）"""
    if current_user.role not in ["管理员", "操作员"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，需要操作员或管理员权限"
        )
    return current_user

def get_current_normal_user_or_above(current_user: User = Depends(get_current_user)):
    """验证普通用户及以上权限（管理员、操作员、普通用户）"""
    if current_user.role not in ["管理员", "操作员", "普通用户"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，需要普通用户以上权限"
        )
    return current_user

def get_current_guest_or_above(current_user: User = Depends(get_current_user)):
    """验证访客及以上权限（所有登录用户）"""
    if current_user.role not in ["管理员", "操作员", "普通用户", "访客"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，需要登录"
        )
    return current_user

# ==================== 初始化默认用户 ====================
def create_default_users():
    """创建四种角色的默认用户（如果不存在）"""
    db = SessionLocal()
    try:
        default_users = [
            {"username": "admin", "password": "123456", "role": "管理员"},
            {"username": "operator", "password": "123456", "role": "操作员"},
            {"username": "user", "password": "123456", "role": "普通用户"},
            {"username": "guest", "password": "123456", "role": "访客"}
        ]

        for user_data in default_users:
            existing_user = db.query(User).filter(User.username == user_data["username"]).first()
            if not existing_user:
                hashed_password = hash_password(user_data["password"])
                new_user = User(
                    username=user_data["username"],
                    hashed_password=hashed_password,
                    role=user_data["role"]
                )
                db.add(new_user)
                print(f"创建默认用户：{user_data['username']} ({user_data['role']})")

        db.commit()
    except Exception as e:
        db.rollback()
        print(f"创建默认用户时出错：{e}")
    finally:
        db.close()

# 执行初始化
create_default_users()

# ==================== FastAPI应用 ====================
app = FastAPI(
    title="生猪育种表型性状测定智能管理系统",
    description="极简版后端API",
    version="1.0.0"
)

# 配置CORS（允许前端访问）
# 从环境变量读取允许的源，默认为所有源（开发用）
allowed_origins = os.environ.get('ALLOWED_ORIGINS', '*')
if allowed_origins == '*':
    allow_origins_list = ["*"]
else:
    allow_origins_list = [origin.strip() for origin in allowed_origins.split(',')]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== API路由 ====================
@app.get("/")
def root():
    return {"message": "生猪育种表型性状测定智能管理系统后端API", "status": "running"}

@app.get("/api/health")
def health_check():
    return {"code": 200, "message": "服务正常", "data": {"status": "healthy"}}

# ==================== 认证路由 ====================
@app.post("/api/auth/register", response_model=UserResponse)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """用户注册"""
    # 检查用户是否存在
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )

    # 创建用户
    hashed_password = hash_password(user_data.password)
    db_user = User(
        username=user_data.username,
        hashed_password=hashed_password,
        role=user_data.role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return db_user

@app.post("/api/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """用户登录"""
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )

    # 创建token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

@app.get("/api/auth/me", response_model=UserResponse)
def get_current_user_info(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return current_user

# ==================== 管理员路由 ====================
@app.get("/api/admin/users", response_model=List[UserResponse])
def get_all_users(
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """获取所有用户列表（仅管理员）"""
    users = db.query(User).all()
    return users

# ==================== 采样计划路由 ====================
@app.post("/api/sampling/plans", response_model=SamplePlanResponse)
def create_sample_plan(
    plan_data: SamplePlanCreate,
    current_user: User = Depends(get_current_operator_or_above),
    db: Session = Depends(get_db)
):
    """创建采样计划"""
    db_plan = SamplePlan(
        plan_name=plan_data.plan_name,
        description=plan_data.description,
        start_date=plan_data.start_date,
        end_date=plan_data.end_date,
        status=plan_data.status,
        created_by=current_user.id
    )
    db.add(db_plan)
    db.commit()
    db.refresh(db_plan)
    return db_plan

@app.get("/api/sampling/plans", response_model=List[SamplePlanResponse])
def get_sample_plans(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取采样计划列表"""
    plans = db.query(SamplePlan).offset(skip).limit(limit).all()
    return plans

# ==================== 性状数据路由 ====================
@app.post("/api/traits/results", response_model=TraitResultResponse)
def create_trait_result(
    trait_data: TraitResultCreate,
    current_user: User = Depends(get_current_operator_or_above),
    db: Session = Depends(get_db)
):
    """提交性状测定结果"""
    db_result = TraitResult(
        sample_id=trait_data.sample_id,
        trait_type=trait_data.trait_type,
        value=trait_data.value,
        unit=trait_data.unit,
        notes=trait_data.notes,
        operator_id=current_user.id
    )
    db.add(db_result)
    db.commit()
    db.refresh(db_result)
    return db_result

@app.get("/api/traits/results", response_model=List[TraitResultResponse])
def get_trait_results(
    sample_id: Optional[str] = None,
    trait_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取性状测定结果"""
    query = db.query(TraitResult)

    if sample_id:
        query = query.filter(TraitResult.sample_id == sample_id)
    if trait_type:
        query = query.filter(TraitResult.trait_type == trait_type)

    results = query.offset(skip).limit(limit).all()
    return results

@app.get("/api/traits/stats")
def get_trait_stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """获取性状统计信息"""
    # 统计各项性状的数据数量
    stats = {}
    trait_types = ["rib_number", "intramuscular_fat", "lean_meat_rate",
                   "backfat_thickness", "eyes_muscle", "sow_score"]

    for trait in trait_types:
        count = db.query(TraitResult).filter(TraitResult.trait_type == trait).count()
        stats[trait] = count

    # 计算总数
    total = sum(stats.values())

    return {
        "code": 200,
        "message": "统计信息获取成功",
        "data": {
            "total_samples": total,
            "trait_counts": stats,
            "last_updated": datetime.now()
        }
    }

# ==================== 数据看板路由 ====================
@app.get("/api/dashboard/summary")
def get_dashboard_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """获取数据看板摘要信息"""
    # 用户数
    user_count = db.query(User).count()

    # 采样计划数
    plan_count = db.query(SamplePlan).count()

    # 样本数据数
    sample_count = db.query(SampleData).count()

    # 性状数据数
    trait_count = db.query(TraitResult).count()

    # 今日新增
    today = datetime.now().date()
    today_traits = db.query(TraitResult).filter(
        db.func.date(TraitResult.created_at) == today
    ).count()

    return {
        "code": 200,
        "message": "数据看板信息获取成功",
        "data": {
            "user_count": user_count,
            "plan_count": plan_count,
            "sample_count": sample_count,
            "trait_count": trait_count,
            "today_new_traits": today_traits,
            "update_time": datetime.now()
        }
    }

# ==================== 数据导出路由 ====================
@app.get("/api/export/excel")
def export_to_excel(
    trait_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: User = Depends(get_current_operator_or_above),
    db: Session = Depends(get_db)
):
    """导出性状数据为Excel文件"""
    import pandas as pd
    from io import BytesIO

    # 构建查询
    query = db.query(TraitResult)

    if trait_type:
        query = query.filter(TraitResult.trait_type == trait_type)

    if start_date:
        query = query.filter(TraitResult.created_at >= start_date)

    if end_date:
        query = query.filter(TraitResult.created_at <= end_date)

    # 获取数据
    results = query.all()

    if not results:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="没有找到符合条件的数据"
        )

    # 转换为DataFrame
    data = []
    for result in results:
        data.append({
            "样本编号": result.sample_id,
            "性状类型": result.trait_type,
            "测定值": result.value,
            "单位": result.unit or "",
            "测定时间": result.measured_at.strftime("%Y-%m-%d %H:%M:%S"),
            "操作员ID": result.operator_id,
            "备注": result.notes or ""
        })

    df = pd.DataFrame(data)

    # 创建Excel文件
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='性状测定数据', index=False)

    output.seek(0)

    # 生成文件名
    filename = f"性状数据_导出_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

    return {
        "code": 200,
        "message": "导出成功",
        "data": {
            "filename": filename,
            "download_url": f"/api/export/download/{filename}"
        }
    }

@app.get("/api/export/download/{filename}")
def download_excel_file(filename: str):
    """下载Excel文件（模拟，实际需存储文件）"""
    # 实际应该从文件系统读取，这里返回示例
    return {
        "code": 200,
        "message": "文件下载功能需结合具体文件存储实现",
        "data": {
            "filename": filename,
            "note": "实际部署时需要实现文件存储和下载逻辑"
        }
    }

# ==================== 启动应用 ====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)