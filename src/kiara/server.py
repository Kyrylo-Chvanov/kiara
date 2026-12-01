from os import environ
from pathlib import Path

from google.adk.cli.fast_api import get_fast_api_app

from kiara.operator_api import router

ALLOWED_ORIGINS = environ.get("KIARA_ALLOWED_ORIGINS", "http://localhost:5173").split(",")

app = get_fast_api_app(
    agents_dir=str(Path(__file__).parent.parent),
    web=False,
    allow_origins=ALLOWED_ORIGINS,
    auto_create_session=True,
)
app.include_router(router)
