from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):   # BaseSettings is the base class used to define application settings. It can automatically read configuration values from environment variables and .env files.
    APP_NAME: str = "ElectroShop API"
    DEBUG: bool = False    # This defines whether debugging mode is enabled.

    @field_validator("DEBUG", mode="before")
    @classmethod
    def parse_debug(cls, v):
        if isinstance(v, str):
            return v.lower() in ("true", "1", "t", "yes", "y")
        return bool(v)

    DATABASE_URL: str

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    
    BREVO_API_KEY: str
    BREVO_SENDER_EMAIL: str
    BREVO_SENDER_NAME: str = "Ganaraj"

    model_config = SettingsConfigDict(
        env_file=".env",  # याचा अर्थ: "Pydantic, configuration च्या व्हॅल्यूज वाचण्यासाठी .env ही फाइल वापर."
        extra="ignore",  # याचा अर्थ: "Settings class मध्ये नसलेली अतिरिक्त configuration आली, तर तिला दुर्लक्षित कर."
    )

settings = Settings()

# तुमची संपूर्ण config.py फाइल .env मधील configuration values लोड करण्यासाठी आणि त्यांचे validation करण्यासाठी वापरली जाते.

# BaseModel हा Pydantic चा base class आहे. त्याचा उपयोग सामान्य Python data validate करण्यासाठी होतो.

# BaseSettings हा BaseModel वर आधारित आहे, पण त्यामध्ये configuration loading ची अतिरिक्त functionality दिलेली आहे., it loads data from .env when it is configured, BaseSettings स्वतः configuration sources मधून values शोधतो.