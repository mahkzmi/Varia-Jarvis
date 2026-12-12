from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


class ContractParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.page_links = []
        self.views = []
        self.assets = []
        self.input_names = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if "data-page" in attrs:
            self.page_links.append(attrs["data-page"])
        if "data-view" in attrs:
            self.views.append(attrs["data-view"])
        if tag in {"script", "link"}:
            asset = attrs.get("src") if tag == "script" else attrs.get("href")
            if asset and not asset.startswith(("http://", "https://", "data:")):
                self.assets.append(asset)
        if tag in {"input", "select", "textarea"} and attrs.get("name"):
            self.input_names.append(attrs["name"])


def parse_document():
    parser = ContractParser()
    parser.feed((WEB / "index.html").read_text(encoding="utf-8"))
    return parser


def test_web_document_has_unique_ids_and_valid_page_targets():
    parser = parse_document()
    assert len(parser.ids) == len(set(parser.ids))
    assert set(parser.page_links) <= set(parser.views)
    assert {"dashboard", "assessment", "records", "method"} <= set(parser.views)


def test_web_assets_exist_and_have_no_external_font_dependency():
    parser = parse_document()
    for asset in parser.assets:
        assert (WEB / asset).is_file(), f"Missing web asset: {asset}"
    css = (WEB / "styles.css").read_text(encoding="utf-8")
    assert "@import" not in css
    assert "fonts.googleapis.com" not in css


def test_web_has_accessible_application_landmarks_and_forms():
    parser = parse_document()
    required_ids = {"main", "sidebar", "menuToggle", "assessmentForm", "recordsList", "toast"}
    assert required_ids <= set(parser.ids)
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert '<html lang="fa" dir="rtl">' in html
    assert 'name="viewport"' in html
    assert 'class="skip-link"' in html
    assert 'aria-live="polite"' in html
    assert {"farmName", "area", "production", "water", "electricity", "gasM3", "dieselL", "nitrogenKg", "salePrice"} <= set(parser.input_names)


def test_demo_mode_discloses_synthetic_data_and_non_validated_status():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert "سناریوی آموزشی با داده‌های فرضی" in html
    assert "داده اندازه‌گیری‌شده" in html
    assert "محدودیت‌های نسخه فعلی" in html
    script = (WEB / "app.js").read_text(encoding="utf-8")
    assert "window.VariaCloud.save" in script
    assert "window.VariaCloud.remove" in script
    assert "targetWater" in script
    assert "grossMargin" in script
    assert "isDemo" in script
    assert "sessionStorage" not in script


def test_cloud_workspace_requires_auth_and_uses_owner_scoped_storage():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    cloud = (WEB / "cloud.js").read_text(encoding="utf-8")
    assert 'src="cloud.js"' in html
    assert "supabase-js@2.120.0" in html
    assert "signInWithPassword" in cloud
    assert "signUp" in cloud
    assert "greenhouse_assessments" in cloud
    assert "sb_publishable_" in cloud
    assert "service_role" not in cloud
    migrations = ROOT / "supabase" / "migrations"
    schema = (migrations / "20261212094720_greenhouse_assessments_cloud_storage.sql").read_text(encoding="utf-8")
    lockdown = (migrations / "20261212094846_lock_down_greenhouse_assessment_table.sql").read_text(encoding="utf-8")
    assert "enable row level security" in schema.lower()
    assert "auth.uid()" in schema
    assert "revoke all" in lockdown.lower()


def test_product_scope_is_limited_to_kerman_greenhouse_cucumber():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    app = (WEB / "app.js").read_text(encoding="utf-8")
    crop_line = next(line for line in html.splitlines() if 'name="crop"' in line)
    assert 'value="خیار"' in crop_line
    assert "گوجه‌فرنگی" not in crop_line
    assert "فلفل دلمه‌ای" not in crop_line
    assert "نسخه فعلی" in app
    assert "قلعه.?گنج" in app
