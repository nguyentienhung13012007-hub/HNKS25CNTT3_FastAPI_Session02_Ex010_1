# Thiếu lệnh xác thực lưu dữ liệu (db.commit()).	Dữ liệu chỉ mới nằm ở trạng thái chờ trong Session của Python chứ chưa được đồng bộ và ghi vĩnh viễn xuống ổ đĩa của MySQL. Khi request kết thúc, dữ liệu biến mất và bảng trống rỗng.	Gọi phương thức db.commit() sau khi db.add(new_product) để chính thức xác thực và lưu dữ liệu.
# Không giải phóng/đóng Session (db.close()).Kết nối tới MySQL bị bỏ lửng, gây rò rỉ kết nối (Connection Leak). Khi Client gửi request liên tục, Connection Pool sẽ bị cạn kiệt, khiến hệ thống bị treo hoặc sập (Crash).Sử dụng khối lệnh try...finally để luôn đảm bảo db.close() được gọi, hoặc tối ưu hơn là dùng Dependency Injection (Depends) với context manager của FastAPI.

from fastapi import FastAPI, status, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ProductModel(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)

class ProductCreate(BaseModel):
    sku: str
    name: str
    price: float

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/products", status_code=status.HTTP_201_CREATED)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    existing_product = db.query(ProductModel).filter(ProductModel.sku == product.sku).first()
    if existing_product:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="SKU already exists"
        )
    
    new_product = ProductModel(
        sku=product.sku,
        name=product.name,
        price=product.price
    )
    
    try:
        db.add(new_product) 
        db.commit()         
        db.refresh(new_product)
        return {
            "message": "Product created successfully", 
            "data": {
                "id": new_product.id,
                "sku": new_product.sku, 
                "name": new_product.name
            }
        }
    except Exception as e:
        db.rollback() 
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=f"Database error: {str(e)}"
        )