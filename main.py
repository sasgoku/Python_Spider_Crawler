import argparse
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
import random
import sys

class SimpleCrawler:
    def __init__(self, start_url, max_pages=10, delay=2.0, verbose=False):
        self.start_url = start_url
        self.max_pages = max_pages
        self.base_delay = delay
        self.verbose = verbose
        
        self.visited = set()
        self.domain = urlparse(start_url).netloc
        
        #replicate browser
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
        }

    def log(self, message, is_verbose_only=False):
        if not is_verbose_only or self.verbose:
            print(message)

    def crawl(self):
        #The main crawling loop
        queue = [self.start_url]
        self.log(f"Starting crawl at: {self.start_url}")
        self.log(f"Targeting max {self.max_pages} pages.\n")
        
        while queue and len(self.visited) < self.max_pages:
            current_url = queue.pop(0)
            
            if current_url in self.visited:
                self.log(f"[-] Skipping already visited: {current_url}", is_verbose_only=True)
                continue
                
            self.log(f"[*] Crawling: {current_url}")
            html_content = self.fetch_page(current_url)
            
            if html_content:
                self.visited.add(current_url)
                new_links = self.extract_links(html_content, current_url)
                
                # Add discovered links to the queue
                added_count = 0
                for link in new_links:
                    if link not in self.visited and link not in queue:
                        queue.append(link)
                        added_count += 1
                        
                self.log(f"    -> Found {added_count} new local links.", is_verbose_only=True)
                
                # Be polite: Wait a random amount of time based on the delay setting
                sleep_time = random.uniform(self.base_delay * 0.5, self.base_delay * 1.5)
                self.log(f"    -> Sleeping for {sleep_time:.2f}s...", is_verbose_only=True)
                time.sleep(sleep_time)
                
        self.log(f"\nDone! Successfully crawled {len(self.visited)} pages.")

    def fetch_page(self, url):
        #Downloads the page HTML and handles basic network errors
        try:
            response = requests.get(url, headers=self.headers, timeout=5)
            response.raise_for_status()
            return response.text
            
        except requests.exceptions.RequestException as e:
            self.log(f"[!] Failed to fetch {url}. Reason: {e}")
            return None

    def extract_links(self, html, base_url):
        links = []
        soup = BeautifulSoup(html, 'html.parser')
        
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            full_url = urljoin(base_url, href)
            
            if self.is_same_domain(full_url):
                clean_url = full_url.split('#')[0]
                links.append(clean_url)
                
        return links

    def is_same_domain(self, url):
        return urlparse(url).netloc == self.domain


def main():
    # Set up the argument parser
    parser = argparse.ArgumentParser(
        description="A web crawler to map out links on a website.",
        epilog="Example: python crawler.py https://quotes.toscrape.com -m 5 -v"
    )
    
    # Required positional argument
    parser.add_argument(
        "url", 
        help="The starting URL to crawl (e.g., https://example.com)"
    )
    
    # Optional flags
    parser.add_argument(
        "-m", "--max-pages", 
        type=int, 
        default=10, 
        help="Maximum number of pages to crawl (default: 10)"
    )
    
    parser.add_argument(
        "-d", "--delay", 
        type=float, 
        default=2.0, 
        help="Average delay between requests in seconds (default: 2.0)"
    )
    
    parser.add_argument(
        "-v", "--verbose", 
        action="store_true", 
        help="Enable verbose output to see exactly what the crawler is doing"
    )
    
    # Parse the arguments provided by the user
    args = parser.parse_args()
    
    # Basic validation
    if not args.url.startswith(('http://', 'https://')):
        print("Error: URL must start with http:// or https://")
        sys.exit(1)
        
    # Initialize and run the crawler with the parsed arguments
    spider = SimpleCrawler(
        start_url=args.url, 
        max_pages=args.max_pages, 
        delay=args.delay,
        verbose=args.verbose
    )
    
    try:
        spider.crawl()
    except KeyboardInterrupt:
        print("\nCrawler stopped manually by user.")
        sys.exit(0)

if __name__ == '__main__':
    main()