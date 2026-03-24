"""
Web Scraper for fetching and extracting content from websites.
Handles HTTP requests, retries, rate limiting, and content extraction.
"""
import requests
import time
from urllib.parse import urlparse
from typing import Optional, Dict
from dataclasses import dataclass
from datetime import datetime
import logging
from bs4 import BeautifulSoup
import re
import urllib3

# Disable SSL warnings for development
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger(__name__)


@dataclass
class ScrapingResult:
    """Result of a web scraping operation."""
    url: str
    content: str
    timestamp: datetime
    status_code: int
    error: Optional[str] = None


@dataclass
class ValidationResult:
    """Result of URL validation."""
    is_valid: bool
    error: Optional[str] = None


class WebScraper:
    """
    Fetches and extracts textual content from websites.
    
    Features:
    - HTTP client with timeout and retry logic
    - URL validation
    - HTML content extraction (removes scripts, styles, navigation)
    - Rate limiting
    - Redirect handling
    """
    
    def __init__(
        self,
        timeout: int = 30,
        max_retries: int = 3,
        backoff_factor: int = 2,
        rate_limit_delay: float = 1.0
    ):
        """
        Initialize Web Scraper.
        
        Args:
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            backoff_factor: Exponential backoff multiplier
            rate_limit_delay: Minimum delay between requests in seconds
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.rate_limit_delay = rate_limit_delay
        self._last_request_time: Dict[str, float] = {}
        
        # Configure session
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'IntelliNotify/1.0 (Website Monitoring Bot)',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
    
    def validate_url(self, url: str) -> ValidationResult:
        """
        Validate URL format and accessibility.
        
        Args:
            url: URL to validate
        
        Returns:
            ValidationResult with validation status
        """
        # Check if URL is not empty
        if not url or not url.strip():
            return ValidationResult(is_valid=False, error="URL cannot be empty")
        
        # Parse URL
        try:
            parsed = urlparse(url)
        except Exception as e:
            return ValidationResult(is_valid=False, error=f"Invalid URL format: {e}")
        
        # Check scheme
        if parsed.scheme not in ['http', 'https']:
            return ValidationResult(
                is_valid=False,
                error=f"Invalid URL scheme: {parsed.scheme}. Must be http or https"
            )
        
        # Check netloc (domain)
        if not parsed.netloc:
            return ValidationResult(is_valid=False, error="URL must have a valid domain")
        
        # Check for valid domain format
        domain_pattern = re.compile(
            r'^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$|^localhost$|^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$'
        )
        if not domain_pattern.match(parsed.netloc.split(':')[0]):
            return ValidationResult(is_valid=False, error="Invalid domain format")
        
        return ValidationResult(is_valid=True)
    
    def fetch_content(self, url: str) -> ScrapingResult:
        """
        Fetch and extract content from a URL.
        
        Args:
            url: URL to fetch
        
        Returns:
            ScrapingResult with extracted content or error
        """
        # Validate URL
        validation = self.validate_url(url)
        if not validation.is_valid:
            return ScrapingResult(
                url=url,
                content="",
                timestamp=datetime.utcnow(),
                status_code=0,
                error=validation.error
            )
        
        # Apply rate limiting
        self._apply_rate_limit(url)
        
        # Attempt to fetch with retries
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(
                    url,
                    timeout=self.timeout,
                    allow_redirects=True,
                    verify=False  # Disable SSL verification for development
                )
                
                # Check status code
                if response.status_code == 200:
                    # Extract content
                    content = self._extract_content(response.text)
                    
                    return ScrapingResult(
                        url=response.url,  # Use final URL after redirects
                        content=content,
                        timestamp=datetime.utcnow(),
                        status_code=response.status_code
                    )
                else:
                    last_error = f"HTTP {response.status_code}"
                    logger.warning(f"Attempt {attempt + 1}/{self.max_retries} failed for {url}: {last_error}")
                
            except requests.exceptions.Timeout:
                last_error = "Request timeout"
                logger.warning(f"Attempt {attempt + 1}/{self.max_retries} failed for {url}: {last_error}")
            
            except requests.exceptions.ConnectionError as e:
                last_error = f"Connection error: {str(e)}"
                logger.warning(f"Attempt {attempt + 1}/{self.max_retries} failed for {url}: {last_error}")
            
            except requests.exceptions.RequestException as e:
                last_error = f"Request error: {str(e)}"
                logger.warning(f"Attempt {attempt + 1}/{self.max_retries} failed for {url}: {last_error}")
            
            except Exception as e:
                last_error = f"Unexpected error: {str(e)}"
                logger.error(f"Attempt {attempt + 1}/{self.max_retries} failed for {url}: {last_error}")
            
            # Wait before retry (exponential backoff)
            if attempt < self.max_retries - 1:
                wait_time = self.backoff_factor ** attempt
                time.sleep(wait_time)
        
        # All retries failed
        logger.error(f"Failed to fetch {url} after {self.max_retries} attempts: {last_error}")
        return ScrapingResult(
            url=url,
            content="",
            timestamp=datetime.utcnow(),
            status_code=0,
            error=last_error
        )
    
    def _extract_content(self, html: str) -> str:
        """
        Extract textual content from HTML.
        
        Removes scripts, styles, navigation, and other non-content elements.
        Normalizes whitespace and encoding.
        
        Args:
            html: Raw HTML content
        
        Returns:
            Extracted and cleaned text content
        """
        # Parse HTML
        soup = BeautifulSoup(html, 'lxml')
        
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe', 'noscript']):
            element.decompose()
        
        # Remove comments
        for comment in soup.find_all(string=lambda text: isinstance(text, str) and text.strip().startswith('<!--')):
            comment.extract()
        
        # Get text content
        text = soup.get_text(separator=' ', strip=True)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        return text
    
    def _apply_rate_limit(self, url: str) -> None:
        """
        Apply rate limiting to respect website policies.
        
        Args:
            url: URL being requested
        """
        # Extract domain
        parsed = urlparse(url)
        domain = parsed.netloc
        
        # Check last request time for this domain
        if domain in self._last_request_time:
            elapsed = time.time() - self._last_request_time[domain]
            if elapsed < self.rate_limit_delay:
                wait_time = self.rate_limit_delay - elapsed
                logger.debug(f"Rate limiting: waiting {wait_time:.2f}s for {domain}")
                time.sleep(wait_time)
        
        # Update last request time
        self._last_request_time[domain] = time.time()
    
    def close(self) -> None:
        """Close the HTTP session."""
        self.session.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
