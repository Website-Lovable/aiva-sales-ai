import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Settings:
    database_url: str = os.getenv('DATABASE_URL', 'sqlite:///data/aiva.db')
    mode: str = os.getenv('AI_MODE', 'mock')
    admin_user: str = os.getenv('ADMIN_USER', 'admin')
    password_hash: str = os.getenv('ADMIN_PASSWORD_HASH', '')
    secure_cookie: bool = os.getenv('COOKIE_SECURE', 'true').lower() == 'true'
    model: str = os.getenv('OPENAI_MODEL', 'gpt-4.1-mini')
    max_calls: int = 10
    max_delegations: int = 2
    max_output: int = 1200
    max_input_bytes: int = 30000
    # Conservative operator-configured rates; not a provider billing quote.
    input_rate: float = float(os.getenv('INPUT_USD_PER_MILLION', '10'))
    output_rate: float = float(os.getenv('OUTPUT_USD_PER_MILLION', '30'))
    timeout: int = 180
