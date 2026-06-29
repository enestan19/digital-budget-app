from sqlalchemy import Column, Integer, String, Float, create_engine, ForeignKey, Boolean, DateTime
import datetime
from sqlalchemy.orm import declarative_base, sessionmaker, relationship


# SQLite veritabanı dosyası proje dizininde oluşacak
DATABASE_URL = "sqlite:///./budget_agent.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    # Gerçek senaryoda buraya hashed_password eklenecek

class Subscription(Base):
    __tablename__ = "subscriptions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    cost = Column(Float)
    currency = Column(String)
    is_active = Column(Boolean, default=True) # Kullanıcı uygulamayı kullanıyor mu?
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
import datetime

# YENİ EKLENEN TABLO
class UsageLog(Base):
    __tablename__ = "usage_logs"
    id = Column(Integer, primary_key=True, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"))
    usage_minutes_weekly = Column(Integer) # Haftalık toplam kullanım süresi
    last_checked = Column(DateTime, default=datetime.datetime.utcnow)

# Bu satır her zaman en altta kalmalı
Base.metadata.create_all(bind=engine)