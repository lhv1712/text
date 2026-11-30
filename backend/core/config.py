from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: str = "development"
    log_level: str = "INFO"
    database_path: str = "data/canonical/game.db"
    ai_enabled: bool = True
    ai_model_path: str = "models/qwen2.5-3b-instruct.Q4_K_M.gguf"
    ai_server_path: str = "models/llama-server.exe"
    ai_server_port: int = 8080
    ai_context: int = 4096
    ai_gpu_layers: int = 99
    ai_cpu_threads: int = 4
    ai_max_output: int = 512
    ai_timeout: int = 30
    ai_fallback_to_mock: bool = True
    server_host: str = "127.0.0.1"
    server_port: int = 8000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
