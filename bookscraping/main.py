import concurrent.futures
import csv
import logging
import requests
import sys
from bs4 import BeautifulSoup
from datetime import datetime
from threading import local, Lock
from time import perf_counter
from urllib.parse import urljoin


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

URL = "https://books.toscrape.com/"
CSV_HEADERS = ["title", 
               "price", 
               "rating", 
               "availability", 
               "category", 
               "product_description", 
               "product_url"]

thread_state = local()

def get_session():
    if not hasattr(thread_state, "session"):
        thread_state.session = requests.Session()
    return thread_state.session

def get_book_title(article):
    try:
        title_anchor = article.find("h3").find("a")
        title = title_anchor.attrs.get("title")
    except AttributeError:
        title = ""
    
    return title

def get_book_price(article):
    price_para = article.find("p", class_="price_color")
    try:
        price_string = price_para.string[1:] if len(price_para.string) else price_para.string
    except (AttributeError, TypeError):
        price_string = ""
    
    return price_string

TO_INT_RATING = {
    "one": 1, 
    "two": 2, 
    "three": 3, 
    "four": 4, 
    "five": 5
}

def get_book_rating(article):
    rating_para = article.find("p", class_="star-rating")
    try:
        para_classes = rating_para.attrs.get("class")
        rating_string = para_classes[1].lower()
        rating = TO_INT_RATING[rating_string]
    except (AttributeError, IndexError, KeyError):
        rating = 0 # invalid value
    
    return rating

def get_book_availability(article):
    availability_para = article.find("p", class_="instock availability")
    try:
        availability = availability_para.get_text(strip=True)
    except AttributeError:
        availability = ""

    return availability

def get_book_url(current_url, article):
    anchor = article.select_one("div.image_container a")
    href = anchor.get("href") if anchor else None
    url = urljoin(current_url, href) if href else ""
    return url

def get_book_category(book_soup):
    try:
        active_li = book_soup.select("ul.breadcrumb > li.active")[0]
        category_li = active_li.find_previous_sibling("li")
        category_anchor = category_li.find("a")
        category = category_anchor.string
    except (IndexError, AttributeError):
        category = ""

    return category

def get_book_description(book_soup):
    try:
        subheader = book_soup.find("div", id="product_description")
        product_description = subheader.find_next_sibling("p")
        description = product_description.get_text(strip=True)
    except AttributeError:
        description = ""

    return description

def extract_book_details(article, book_url):
    return {
        "title": get_book_title(article), 
        "price": get_book_price(article), 
        "rating": get_book_rating(article), 
        "availability": get_book_availability(article), 
        "category": "", 
        "product_description": "", 
        "product_url": book_url
    }

def fetch_book_details(book_details):
    session = get_session()
    book_url = book_details.get("product_url")
    if not book_url:
        return book_details
    response = session.get(book_url, timeout=15)
    response.raise_for_status()
    book_soup = BeautifulSoup(response.content, "html.parser")
    book_details.update({
        "category": get_book_category(book_soup), 
        "product_description": get_book_description(book_soup), 
    })
    return book_details

def scrape_books(url, csv_writer) -> tuple[int, int]:
    successes, fails = 0, 0
    visited_urls = set()
    visited_books = set()
    current_url = url
    worker_sessions = []
    lock = Lock()

    def initialize_thread():
        session = requests.Session()
        thread_state.session = session
        with lock:
            worker_sessions.append(session)

    try:
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=8, 
            initializer=initialize_thread) as executor:
            with requests.Session() as session:
                while current_url and current_url not in visited_urls:
                    logging.info("Starting to scrape: %s", current_url)
                    
                    start = perf_counter()
                    try:
                        response = session.get(current_url, timeout=15)
                        response.raise_for_status()
                    except requests.RequestException as e:
                        logging.warning("Failed to fetch %s: %s", current_url, e)
                        raise

                    future_to_book = dict()

                    soup = BeautifulSoup(response.content, "html.parser")
                    articles = soup("article", class_="product_pod")
                    for article in articles:
                        book_url = get_book_url(current_url, article)
                        if not book_url or book_url in visited_books:
                            continue
                        
                        book_details = extract_book_details(article, book_url)
                        future = executor.submit(fetch_book_details, book_details)
                        future_to_book[future] = book_details

                        visited_books.add(book_url)

                    visited_urls.add(current_url)
                    next_page = soup.select_one("li.next a")
                    href = next_page.get("href") if next_page else None
                    current_url = urljoin(current_url, href) if href else None

                    for future in concurrent.futures.as_completed(future_to_book):
                        book_details = future_to_book[future]
                        try:
                            book_details = future.result()
                            successes += 1
                        except requests.RequestException:
                            logging.warning("Failed to retrieve book details. URL: %s", book_details.get("product_url", "<MISSING>"))
                            fails += 1
                        
                        csv_writer.writerow(book_details)

                    elapsed = perf_counter() - start
                    logging.info("Execution time: %.2f seconds", elapsed)
    finally:
        for session in worker_sessions:
            session.close()
    
    return successes, fails

def main():
    try:
        timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        start = perf_counter()
        with open(f"outputs/books_{timestamp}.csv", "w", newline="", encoding='utf-8') as csv_file:
            csv_writer = csv.DictWriter(csv_file, fieldnames=CSV_HEADERS)
            csv_writer.writeheader()
            successful, failed = scrape_books(URL, csv_writer)
        elapsed = perf_counter() - start
    except requests.RequestException:
        logging.exception("HTTP Request Error.")
        return 1
    except OSError:
        logging.exception("Output File Error.")
        return 1

    logging.info("Total books collected successfully: %d", successful)
    logging.info("Total books failed to collect: %d", failed)
    logging.info("Total execution time: %.2f seconds", elapsed)
    return 0

if __name__ == "__main__":
    sys.exit(main())
