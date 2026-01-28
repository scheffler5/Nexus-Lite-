import requests
from bs4 import BeautifulSoup
import markdownify

class WebScraperEngine:
    def __init__(self):
        self.headers = {
            "User-Agent": "Nexus/2.0 (AI Assistant; +http://nexus.project)"
        }

    def fetch_content(self, url: str) -> str:
        """
        Fetches URL, extracts main content, and converts to Markdown.
        """
        try:
            print(f"🌐 Fetching: {url}...")
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove junk
            for script in soup(["script", "style", "nav", "footer", "iframe", "noscript"]):
                script.decompose()
                
            # Convert to Markdown
            html_content = str(soup)
            md_content = markdownify.markdownify(html_content, heading_style="ATX", strip=['a', 'img'])
            
            # Cleanup excessive newlines
            clean_md = "\n".join([line for line in md_content.splitlines() if line.strip()])
            
            return clean_md[:10000] # Limit content size
            
        except requests.RequestException as e:
            return f"❌ HTTP Error: {str(e)}"
        except Exception as e:
            return f"❌ Parsing Error: {str(e)}"

web_scraper = WebScraperEngine()
