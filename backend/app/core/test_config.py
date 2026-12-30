from app.core.config import get_settings

settings = get_settings()

print("Configuration Loaded Successfully!")

print("Database Host:", settings.db_host)
print("Database Port:", settings.db_port)
print("Database Name:", settings.db_name)