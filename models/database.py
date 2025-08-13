# Modelos SQLAlchemy
from sqlalchemy import create_engine, Column, Integer, String, MetaData, Table

engine = create_engine('postgresql://user:password@localhost:5432/aide_db')
metadata = MetaData()

users = Table('users', metadata,
    Column('id', Integer, primary_key=True),
    Column('name', String),
)
