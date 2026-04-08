from sanic import Sanic
from sanic.response import json

from app.config import config
from app.database import engine
from app.models import Base
from app.routes.admin import admin_bp
from app.routes.auth import auth_bp
from app.routes.payments import payment_bp
from app.routes.users import user_bp

app = Sanic("PaymentApp")

# Register blueprints
app.blueprint(auth_bp)
app.blueprint(user_bp)
app.blueprint(admin_bp)
app.blueprint(payment_bp)


@app.listener("before_server_start")
async def setup_db(application, loop):
    """Create all tables on startup (dev convenience; use Alembic in production)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.listener("after_server_stop")
async def teardown_db(application, loop):
    """Dispose the engine pool gracefully."""
    await engine.dispose()


@app.get("/health")
async def health_check(request):
    return json({"status": "ok"})


if __name__ == "__main__":
    app.run(
        host=config.APP_HOST,
        port=config.APP_PORT,
        debug=config.DEBUG,
        single_process=True,
    )
