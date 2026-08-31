import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.scraper import extract_profile

MOCK_DIR = Path(__file__).resolve().parent.parent / "mock_profiles"


def load(name):
    return (MOCK_DIR / f"{name}.html").read_text(encoding="utf-8")


def test_class_based_profile():
    data = extract_profile(load("john-doe"), source_url="mock:john-doe")
    assert data.name == "John Doe"
    assert "Backend Engineer" in data.headline
    assert data.location == "Bengaluru, Karnataka, India"
    assert len(data.experience) == 2
    assert data.experience[0].company == "Acme Cloud"
    assert len(data.education) == 1
    assert data.education[0].school == "Manipal University Jaipur"
    assert "Python" in data.skills
    assert len(data.certifications) == 1
    assert len(data.languages) == 2
    assert data.warnings == []


def test_second_class_based_profile():
    data = extract_profile(load("jane-smith"), source_url="mock:jane-smith")
    assert data.name == "Jane Smith"
    assert data.education[0].school == "Rhode Island School of Design"
    assert "Figma" in data.skills


def test_data_attribute_profile_uses_fallback_selectors():
    """This page uses data-field attributes instead of classes — exercises fallback logic."""
    data = extract_profile(load("alex-kumar"), source_url="mock:alex-kumar")
    assert data.name == "Alex Kumar"
    assert data.experience[0].company == "Tech Mahindra"
    assert data.education[0].school == "Example Institute of Technology"
    assert "LangGraph" in data.skills
    assert len(data.languages) == 2


def test_missing_fields_produce_warnings_not_crashes():
    html = "<html><body><div>nothing recognizable here</div></body></html>"
    data = extract_profile(html, source_url="mock:empty")
    assert data.name is None
    assert data.experience == []
    assert "Could not locate a name field" in data.warnings[0]
