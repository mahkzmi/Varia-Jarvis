from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


class ProductParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.assets = []
        self.inputs = []
        self.labels = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag in {"script", "link"}:
            asset = attrs.get("src") if tag == "script" else attrs.get("href")
            if asset and not asset.startswith(("http://", "https://", "data:")):
                self.assets.append(asset)
        if tag == "label":
            self.labels.append(attrs.get("for"))
        if tag == "input":
            self.inputs.append(attrs)


def parse_document():
    parser = ProductParser()
    parser.feed((WEB / "index.html").read_text(encoding="utf-8"))
    return parser


def test_product_page_has_unique_ids_and_local_assets():
    parser = parse_document()
    assert len(parser.ids) == len(set(parser.ids))
    assert {"main", "calculatorForm", "netLiters", "emittersPerPalm", "flowLph",
            "efficiency", "palmCount", "resultPanel", "languageToggle"} <= set(parser.ids)
    for asset in parser.assets:
        assert (WEB / asset).is_file(), f"Missing web asset: {asset}"


def test_product_solves_one_explicit_customer_problem():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert "محاسبه‌گر زون آبیاری" in html
    assert "زمان کارکرد" in html
    assert "مقدار آب هدف" in html
    assert "تعیین اینکه چه زمانی و چه مقدار آب باید به نخل داده شود" in html
    assert "داده آزمایشی" not in html
    assert "Kc فرضی" not in html


def test_inputs_are_required_and_accessible():
    parser = parse_document()
    input_by_id = {item["id"]: item for item in parser.inputs}
    for field in ("netLiters", "emittersPerPalm", "flowLph", "efficiency", "palmCount"):
        assert input_by_id[field].get("required") is not None
        assert input_by_id[field].get("type") == "text"
    assert 'aria-live="polite"' in (WEB / "index.html").read_text(encoding="utf-8")
    assert 'class="skip-link"' in (WEB / "index.html").read_text(encoding="utf-8")


def test_no_external_fonts_or_runtime_services_are_required():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    css = (WEB / "styles.css").read_text(encoding="utf-8")
    script = (WEB / "app.js").read_text(encoding="utf-8")
    assert "fonts.googleapis.com" not in html + css
    assert "fetch(" not in script
    assert "SUPABASE" not in script
    assert "localStorage" not in script
    assert "normalizeNumericInput" in script
    assert "navigator.clipboard" in script
