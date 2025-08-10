
from sqlalchemy import Column, Integer, String, ForeignKey, Numeric
from sqlalchemy.orm import relationship
from db import Base

class Ball(Base):
    __tablename__ = "balls_table"
    id = Column(Integer, primary_key=True, autoincrement=True)
    brand = Column(String(80), index=True, nullable=True)
    name = Column(String(120), index=True, nullable=False)
    serial_number = Column(String(120), index=True, nullable=True)
    weight = Column(String(40), nullable=True)
    top_weight = Column(String(40), nullable=True)
    pin_distance = Column(String(40), nullable=True)
    inventory_count = Column(Integer, nullable=False, default=1)
    owner = Column(String(80), nullable=True)
    cost = Column(Numeric(10,2), nullable=True)
    price = Column(Numeric(10,2), nullable=True)
    position = Column(String(80), nullable=True)
    notes = Column(String(255), nullable=True)
    photos = relationship("Photo", back_populates="ball", cascade="all, delete-orphan")

class Photo(Base):
    __tablename__ = "photos_table"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ball_id = Column(Integer, ForeignKey("balls_table.id", ondelete="CASCADE"), nullable=False, index=True)
    path = Column(String(255), nullable=False)
    caption = Column(String(255), nullable=True)
    ball = relationship("Ball", back_populates="photos")

class Accessory(Base):
    __tablename__ = "accessories_table"
    id = Column(Integer, primary_key=True, autoincrement=True)
    brand = Column(String(80), index=True, nullable=True)
    name = Column(String(120), index=True, nullable=False)
    owner = Column(String(80), nullable=True, default="BG")
    quantity = Column(Integer, nullable=False, default=0)
    cost = Column(Numeric(10,2), nullable=True)
    position = Column(String(80), nullable=True)
