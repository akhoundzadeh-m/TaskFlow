from dotenv import load_dotenv
import os
from pathlib import Path
import json
import logging

import telebot

# Logger
logger = telebot.logger
telebot.logger.setLevel(logging.INFO)

# Directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESPONSES_PATH = PROJECT_ROOT / "responses.json"
DATABASE_PATH = PROJECT_ROOT / "app/db/telegram-task-manager.db"

# API Token
load_dotenv(PROJECT_ROOT / ".env", override=False)
API_TOKEN = os.getenv("API_TOKEN")

if API_TOKEN is None or not API_TOKEN.strip():
    raise RuntimeError(
        "API_TOKEN is required. Set it in the environment or the project .env file."
    )

# Responses
with open(RESPONSES_PATH, encoding="utf-8") as f:
    responses = json.load(f)

VALID_PRIORITIES = ["low", "medium", "high"]
VALID_STATUS = ["pending", "completed"]
TASK_PER_PAGE = 5