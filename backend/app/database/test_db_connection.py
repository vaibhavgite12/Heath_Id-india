from sqlalchemy import create_engine, text
from app.core.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url(),
    pool_pre_ping=True
)

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT DATABASE()"))
        print("MySQL Connected Successfully!")
        print("Current Database:", result.scalar())

except Exception as error:
    print("Database Connection Failed!")
    print("Error:", error)

finally:
    engine.dispose()