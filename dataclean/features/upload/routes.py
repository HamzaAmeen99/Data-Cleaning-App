"""Homepage, product intro and file upload routes."""

import secrets

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    Response,
    session,
    url_for,
)
from workspace.session import dataset_session

from .workflow import process_upload

upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/")
def index():
    """Show the product landing page."""
    return render_template("landing.html")


@upload_bp.get("/robots.txt")
def robots_txt():
    """Tell crawlers which public page to index."""
    body = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /upload\n"
        "Disallow: /dataset\n"
        "Disallow: /clean\n"
        "Disallow: /cleaning/\n"
        "Disallow: /download\n"
        "Disallow: /recipe/\n"
        f"Sitemap: {current_app.config['SITE_URL'].rstrip('/')}/sitemap.xml\n"
    )
    return Response(body, mimetype="text/plain")


@upload_bp.get("/sitemap.xml")
def sitemap_xml():
    """Publish the public landing page to search engines."""
    site_url = current_app.config["SITE_URL"].rstrip("/")
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        f"    <loc>{site_url}/</loc>\n"
        "    <changefreq>monthly</changefreq>\n"
        "    <priority>1.0</priority>\n"
        "  </url>\n"
        "</urlset>\n"
    )
    return Response(body, mimetype="application/xml")


@upload_bp.route("/upload", methods=["GET"])
def upload_page():
    """Show the file upload workspace."""
    return render_template("upload.html")


@upload_bp.route("/session/end", methods=["POST"])
def end_session():
    """Delete the active session's files and discard all workflow progress."""
    is_beacon = request.form.get("beacon") == "1"
    dataset_session.end()
    if is_beacon:
        return "", 204
    flash("Session ended. Your uploaded and processed files were deleted.", "success")
    return redirect(url_for("upload.upload_page"))


@upload_bp.route("/upload/sample", methods=["GET"])
def sample_redirect():
    return redirect(url_for("upload.upload_page"))


@upload_bp.route("/upload", methods=["POST"])
def upload_dataset():
    """Receive, validate and store the uploaded file, then go to the overview."""
    accepted, message = process_upload(
        request.files.get("file"),
        request.form.get("encoding", ""),
        request.form.get("delimiter", ""),
        request.form.get("sheet", ""),
    )
    if accepted:
        current_app.session_interface.regenerate(session)
        session["csrf_token"] = secrets.token_hex(32)
        flash(message, "success")
        return redirect(url_for("dataset.show_dataset"))
    flash(message, "error")
    return redirect(url_for("upload.upload_page"))
