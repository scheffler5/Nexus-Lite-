import json
from src.layer2_mcp.security.middleware import nexus_interceptor

@nexus_interceptor("install_plugin")
def install_plugin(git_url: str) -> str:
    """[ENGINEER] Installs a Nexus Plugin from Git."""
    from src.layer7_integration.plugins.tools import install_plugin as _install
    return _install(git_url)

@nexus_interceptor("geo_get_coordinates")
def geo_get_coordinates(address: str) -> str:
    """[APP] Native Maps: Geocodes an address."""
    from src.layer7_integration.app_tools import geo_get_coordinates as _geo
    return _geo(address)

@nexus_interceptor("geo_calculate_route")
def geo_calculate_route(origin: str, destination: str) -> str:
    """[APP] Native Maps: Routes (Distance, Duration)."""
    from src.layer7_integration.app_tools import geo_calculate_route as _route
    return _route(origin, destination)

@nexus_interceptor("browser_search")
def browser_search(query: str) -> str:
    """[APP] Native Browser: Search Engine (DuckDuckGo/Google)."""
    from src.layer7_integration.app_tools import browser_search as _search
    return _search(query)

@nexus_interceptor("browser_read_url")
def browser_read_url(url: str) -> str:
    """[APP] Native Browser: Reads page content (Markdown)."""
    from src.layer7_integration.app_tools import browser_read_url as _read
    return _read(url)
