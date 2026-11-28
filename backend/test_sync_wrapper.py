import asyncio
from sqlalchemy import create_engine, select, Column, Integer, String
from sqlalchemy.orm import sessionmaker, DeclarativeBase

class Base(DeclarativeBase):
    pass

class Item(Base):
    __tablename__ = 'items'
    id = Column(Integer, primary_key=True)
    name = Column(String)

engine = create_engine('sqlite:///./test_sync.db')
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

class AsyncSessionWrapper:
    def __init__(self, s):
        self._s = s
    async def execute(self, stmt):
        return await asyncio.to_thread(self._s.execute, stmt)
    async def commit(self):
        return await asyncio.to_thread(self._s.commit)
    def add(self, obj):
        self._s.add(obj)

async def test():
    with Session() as s:
        db = AsyncSessionWrapper(s)
        db.add(Item(name='AI Scholarship'))
        await db.commit()
        res = await db.execute(select(Item))
        items = res.scalars().all()
        print('SUCCESS: Created and read item via pure-Python async wrapper! Found:', len(items), items[0].name)

if __name__ == '__main__':
    asyncio.run(test())
