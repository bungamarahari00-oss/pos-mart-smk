import os
from datetime import UTC, timedelta, timezone

from flask import Flask, redirect, render_template, url_for
from flask_login import current_user

from app.cli import register_commands
from app.extensions import csrf, db, login_manager
from app.models.pengaturan import Pengaturan
from app.models.user import User
from config import config

WIB_TZ = timezone(timedelta(hours=7))


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "default")

    app = Flask(__name__)
    app.config.from_object(config[config_name])

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(
        app.config.get(
            "UPLOAD_FOLDER", os.path.join(app.static_folder, "uploads", "produk")
        ),
        exist_ok=True,
    )

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Silakan login terlebih dahulu."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.context_processor
    def inject_globals():
        try:
            pengaturan = Pengaturan.get_solo()
        except Exception:
            pengaturan = None
        return {"pengaturan": pengaturan}

    @app.template_filter("rupiah")
    def format_rupiah(value):
        try:
            return f"Rp {int(value):,}".replace(",", ".")
        except (TypeError, ValueError):
            return "Rp 0"

    @app.template_filter("waktu_wib")
    def format_wib_filter(dt, fmt="%d/%m/%Y %H:%M"):
        if not dt:
            return "-"
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(WIB_TZ).strftime(fmt)

    @app.route("/")
    def root():
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if current_user.peran == "admin":
            return redirect(url_for("dashboard.index"))
        return redirect(url_for("pos.index"))

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    from app.blueprints.auth import bp as auth_bp
    from app.blueprints.dashboard import bp as dashboard_bp
    from app.blueprints.laporan import bp as laporan_bp
    from app.blueprints.metode_bayar import bp as metode_bayar_bp
    from app.blueprints.order import bp as order_bp
    from app.blueprints.pelanggan import bp as pelanggan_bp
    from app.blueprints.pengaturan import bp as pengaturan_bp
    from app.blueprints.pengguna import bp as pengguna_bp
    from app.blueprints.pos import bp as pos_bp
    from app.blueprints.produk import bp as produk_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(laporan_bp)
    app.register_blueprint(metode_bayar_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(pelanggan_bp)
    app.register_blueprint(pengaturan_bp)
    app.register_blueprint(pengguna_bp)
    app.register_blueprint(pos_bp)
    app.register_blueprint(produk_bp)

    register_commands(app)
    return app
