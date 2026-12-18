import csv
import logging
import requests
import sys
from bs4 import BeautifulSoup
from datetime import datetime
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

def get_book_title(article):
    title_anchor = article.find("h3").find("a")
    return title_anchor.attrs.get("title")

def get_book_price(article):
    price_para = article.find("p", class_="price_color")
    price_string = price_para.string[1:] if len(price_para.string) else price_para.string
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
    para_classes = rating_para.attrs.get("class")
    rating_string = para_classes[1].lower()
    return TO_INT_RATING[rating_string]

def get_book_availability(article):
    availability_para = article.find("p", class_="instock availability")
    for string in availability_para.stripped_strings:
        if string:
            return string

def get_book_url(current_url, article):
    image_container = article.find("div", class_="image_container")
    rel_url = image_container.find("a").attrs.get("href")
    return urljoin(current_url, rel_url)

def get_book_category(book_soup):
    active_li = book_soup.select("ul.breadcrumb > li.active")[0]
    category_li = active_li.find_previous_sibling("li")
    category_anchor = category_li.find("a")
    return category_anchor.string

def get_book_description(book_soup):
    subheader = book_soup.find("div", id="product_description")

    if not subheader:
        return ""
    
    product_description = subheader.find_next_sibling("p")

    return product_description.get_text(strip=True) if product_description else ""

num_of_books = 0

def scrape_books(url, csv_writer):
    global num_of_books

    session = requests.Session()
    current_url = url

    while current_url:
        logging.info("Starting to scrape: %s", current_url)
        response = session.get(current_url, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "html.parser")
        articles = soup("article", class_="product_pod")
        for article in articles:
            book_url = get_book_url(current_url, article)
            book_details = {
                "title": get_book_title(article), 
                "price": get_book_price(article), 
                "rating": get_book_rating(article), 
                "availability": get_book_availability(article), 
                "category": "", 
                "product_description": "", 
                "product_url": book_url
            }
            try:
                response = session.get(book_url)
                response.raise_for_status()
                book_soup = BeautifulSoup(response.content, "html.parser")
                book_details.update({
                    "category": get_book_category(book_soup), 
                    "product_description": get_book_description(book_soup), 
                })
            except KeyboardInterrupt:
                return
            except:
                logging.error("Failed to get book page: %s", book_url)

            csv_writer.writerow(book_details)
            num_of_books += 1

        next_page = soup.find("li", class_="next")
        if next_page:
            next_page_url = next_page.find("a").attrs.get("href")
            current_url = urljoin(current_url, next_page_url)
        else:
            current_url = None

def main():
    global num_of_books

    try:
        timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        with open(f"outputs/books_{timestamp}.csv", "w", encoding='utf-8') as csv_file:
            csv_writer = csv.DictWriter(csv_file, fieldnames=CSV_HEADERS)
            csv_writer.writeheader()
            scrape_books(URL, csv_writer)
    except:
        logging.exception("Failed to scrape all books.")
        return 1

    logging.info("Total books collected: %s", num_of_books)
    return 0

if __name__ == "__main__":
    sys.exit(main())
