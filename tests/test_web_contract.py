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
        self.labels = []
        self.inputs = []
        self.text = []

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
        if tag == "label":
            self.labels.append(attrs.get("for"))
        if tag in {"input", "select", "textarea"}:
            self.inputs.append((tag, attrs))


def parse_document():
    parser = ContractParser()
    parser.feed((WEB / "index.html").read_text(encoding="utf-8"))
    return parser


def test_web_document_has_unique_ids_and_valid_page_targets():
    parser = parse_document()
    assert len(parser.ids) == len(set(parser.ids))
    assert set(parser.page_links) <= set(parser.views)
    assert {"overview", "farm", "irrigation", "observations", "assistant", "history", "weather"} <= set(parser.views)


def test_web_assets_exist_and_no_external_font_dependency():
    parser = parse_document()
    for asset in parser.assets:
        assert (WEB / asset).is_file(), f"Missing web asset: {asset}"
    css = (WEB / "styles.css").read_text(encoding="utf-8")
    assert "@import" not in css
    assert "fonts.googleapis.com" not in css


def test_web_has_accessible_application_landmarks_and_forms():
    parser = parse_document()
    required_ids = {
        "main", "sidebar", "menuToggle", "settingsModal", "farmForm",
        "planForm", "observationForm", "chatForm", "farmSelector", "disconnectApi",
        "signUpButton", "irrigationEventForm", "historyTimeline", "fetchWeatherAssessment",
        "weatherForm", "weatherDay", "weatherDataPanel", "loadDailyWeather",
    }
    assert required_ids <= set(parser.ids)
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert '<html lang="fa" dir="rtl">' in html
    assert 'name="viewport"' in html
    assert 'class="skip-link"' in html
    assert 'aria-live="polite"' in html


def test_demo_mode_discloses_synthetic_data_and_non_operational_status():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert "داده آزمایشی" in html
    assert "غیرعملیاتی" in html
    assert "فرمان آبیاری خودکار نیست" in html
    script = (WEB / "app.js").read_text(encoding="utf-8")
    assert "sessionStorage" in script
    assert "localStorage" not in script


def test_live_web_contract_uses_supabase_auth_and_farm_history_api():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    script = (WEB / "app.js").read_text(encoding="utf-8")
    assert 'name="email"' in html and 'name="password"' in html
    assert 'id="signUpButton"' in html
    assert 'id="irrigationEventForm"' in html
    assert 'id="fetchWeatherAssessment"' in html
    assert "/auth/v1/token?grant_type=password" in script
    assert "/auth/v1/token?grant_type=refresh_token" in script
    assert "/auth/v1/signup?redirect_to=" in script
    assert "/irrigation-events" in script
    assert "/soil-observations" in script
    assert "/history-summary" in script
    assert "/daily-assessment" in script
    assert "sessionStorage" in script

def test_sidebar_and_main_column_share_logical_rtl_alignment():
    css = (WEB / "styles.css").read_text(encoding="utf-8")
    # The sidebar belongs at inline-start: right in RTL and left in LTR.
    # A physical/logical override here previously put it on the left in RTL
    # while the main column kept its right-side offset, shrinking the content.
    assert ".sidebar{position:fixed;inset-block:0;inset-inline-start:0" in css
    assert "[dir=rtl] .sidebar{inset-inline-start:auto;inset-inline-end:0}" not in css
    assert ".main-column{margin-inline-start:var(--sidebar)" in css

def test_frontend_uses_array_helper_for_multiple_dom_matches():
    script = (WEB / "app.js").read_text(encoding="utf-8")
    assert '    $(".nav-item").forEach' not in script
    assert '    $("input", $("#farmForm")).forEach' not in script
    assert '    ' + '$$' + '(".nav-item").forEach' in script
    assert '    ' + '$$' + '("input", $("#farmForm")).forEach' in script

def test_historical_weather_screen_is_navigable_and_calls_weather_api():
    parser = parse_document()
    html = (WEB / "index.html").read_text(encoding="utf-8")
    script = (WEB / "app.js").read_text(encoding="utf-8")
    assert "weather" in parser.page_links
    assert "weather" in parser.views
    assert 'id="weatherForm"' in html
    assert "/weather-observations" in script
    assert "weatherNoKcNeeded" in script
