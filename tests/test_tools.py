from agent import tools
from agent.tools.calculator import multiply
from agent.tools.html_utils import html_to_text
from agent.tools.search_cache import search_cache


def test_multiply():
    assert multiply(6, 7) == 42


def test_html_to_text_skips_script_and_style():
    html = "<html><style>a{}</style><script>x=1</script><p>Hello   World</p></html>"
    assert html_to_text(html) == "Hello World"


def test_execute_unknown_tool():
    assert "Unknown tool" in tools.execute("nope", {})


def test_execute_calculator():
    assert tools.execute("calculator", {"a": 3, "b": 4}) == "12"


def test_web_open_invalid_id():
    search_cache.reset([])
    assert "Invalid search result id" in tools.execute("web_open", {"id": 5})


def test_schemas_have_all_tools():
    names = {s["function"]["name"] for s in tools.get_schemas()}
    assert names == {"calculator", "web_search", "web_open"}
