from pathlib import Path
from streamlit.testing.v1 import AppTest

def test_dashboard_launch_and_controls():
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),default_timeout=30).run()
    assert not app.exception
    assert any("Ranking accountability" in str(t.value) for t in app.title)
    app.selectbox[0].select("stable").run()
    assert not app.exception
    assert any(m.value=="+0.00" for m in app.metric)
    app.slider[0].set_value(10).run()
    assert not app.exception

def test_dashboard_live_source_prompts_for_audit():
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),default_timeout=30).run()
    app.radio[0].set_value("Live local mock API").run()
    assert not app.exception
    assert any("Run a fresh audit" in str(message.value) for message in app.info)
    assert any(button.label=="Run fresh controlled audit" for button in app.button)
