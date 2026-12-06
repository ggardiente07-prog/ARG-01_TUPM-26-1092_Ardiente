import json
from pathlib import Path
from flask import Flask, render_template, redirect, url_for, flash, request, send_from_directory, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from models import db, User
from forms import RegisterForm, LoginForm, RunPipelineForm
from analysis.pipeline import (
    PipelineValidationError,
    load_dataset,
    standardize_data,
    apply_unique_filter,
    clean_dataset,
    analyze_et0,
)
from analysis.visualizer import generate_all_visualizations

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def run_full_pipeline():
    """Executes all 8 pipeline stages and caches JSON/CSV/visual outputs."""
    raw_df = load_dataset("data/raw_agro_weather.csv")
    std_df, std_audit = standardize_data(raw_df)
    filt_df, filt_audit = apply_unique_filter(std_df)
    clean_df, clean_audit = clean_dataset(filt_df)
    stats = analyze_et0(clean_df)
    generate_all_visualizations(clean_df, stats, out_dir="outputs")

    Path("outputs/tables").mkdir(parents=True, exist_ok=True)
    clean_df.to_csv("data/cleaned_agr01.csv", index=False)
    audit_summary = {**std_audit, **filt_audit, **clean_audit}
    Path("outputs/tables/cleaning_report.json").write_text(json.dumps(audit_summary, indent=2))
    Path("outputs/tables/summary_stats.json").write_text(json.dumps(stats, indent=2))


@app.route("/")
def index():
    return render_template("index.html", topic_id="AGR-01")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        existing = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if existing:
            flash("An account with that email already exists. Please sign in.", "danger")
            return render_template("register.html", form=form)
        user = User(
            email=form.email.data.lower().strip(),
            password_hash=generate_password_hash(form.password.data),
        )
        db.session.add(user)
        db.session.commit()
        flash("Account created successfully! Please sign in to access the AGR-01 dashboard.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            flash("Welcome back to the AGR-01 Evapotranspiration Analytics Portal.", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password. Please verify your credentials.", "danger")
    return render_template("login.html", form=form)


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return render_template("logout.html")


@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    form = RunPipelineForm()
    if form.validate_on_submit():
        try:
            run_full_pipeline()
            flash("AGR-01 data pipeline executed successfully and outputs refreshed.", "success")
        except PipelineValidationError as err:
            flash(f"Pipeline validation error: {err}", "danger")

    stats_file = Path("outputs/tables/summary_stats.json")
    audit_file = Path("outputs/tables/cleaning_report.json")
    if not stats_file.exists() or not audit_file.exists():
        try:
            run_full_pipeline()
        except PipelineValidationError as err:
            flash(f"Initial pipeline error: {err}", "danger")
            return render_template("dashboard.html", form=form, stats=None, audit=None)

    stats = json.loads(stats_file.read_text())
    audit = json.loads(audit_file.read_text())
    return render_template("dashboard.html", form=form, stats=stats, audit=audit)


@app.route("/dataset")
@login_required
def dataset_view():
    clean_path = Path("data/cleaned_agr01.csv")
    audit_path = Path("outputs/tables/cleaning_report.json")
    rows = []
    columns = []
    if clean_path.exists():
        import pandas as pd
        preview_df = pd.read_csv(clean_path).head(25)
        columns = list(preview_df.columns)
        rows = preview_df.to_dict(orient="records")
    audit = json.loads(audit_path.read_text()) if audit_path.exists() else {}
    return render_template("dataset.html", columns=columns, rows=rows, audit=audit)


@app.route("/methodology")
@login_required
def methodology():
    return render_template("methodology.html")


@app.route("/protected-outputs/<subdir>/<filename>")
@login_required
def serve_protected_output(subdir, filename):
    """Serves generated static graphs and HTML animations strictly to logged-in users."""
    if subdir not in {"static", "animations", "tables"}:
        abort(404)
    return send_from_directory(Path("outputs") / subdir, filename)


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=False)