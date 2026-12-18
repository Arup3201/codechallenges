from bs4 import BeautifulSoup

from main import get_book_title, get_book_price, get_book_rating, get_book_availability, get_book_category

on_band = """
<article class="product_pod">
<div class="image_container">
<a href="catalogue/our-band-could-be-your-life-scenes-from-the-american-indie-underground-1981-1991_985/index.html"><img alt="Our Band Could Be Your Life: Scenes from the American Indie Underground, 1981-1991" class="thumbnail" src="media/cache/54/60/54607fe8945897cdcced0044103b10b6.jpg"/></a>
</div>
<p class="star-rating Three">
<i class="icon-star"></i>
<i class="icon-star"></i>
<i class="icon-star"></i>
<i class="icon-star"></i>
<i class="icon-star"></i>
</p>
<h3><a href="catalogue/our-band-could-be-your-life-scenes-from-the-american-indie-underground-1981-1991_985/index.html" title="Our Band Could Be Your Life: Scenes from the American Indie Underground, 1981-1991">Our Band Could Be ...</a></h3>
<div class="product_price">
<p class="price_color">Â£57.25</p>
<p class="instock availability">
<i class="icon-ok"></i>
    
        In stock
    
</p>
<form>
<button class="btn btn-primary btn-block" data-loading-text="Adding..." type="submit">Add to basket</button>
</form>
</div>
</article>
"""

olio = """
<article class="product_pod">
<div class="image_container">
<a href="catalogue/olio_984/index.html"><img alt="Olio" class="thumbnail" src="media/cache/55/33/553310a7162dfbc2c6d19a84da0df9e1.jpg"/></a>
</div>
<p class="star-rating One">
<i class="icon-star"></i>
<i class="icon-star"></i>
<i class="icon-star"></i>
<i class="icon-star"></i>
<i class="icon-star"></i>
</p>
<h3><a href="catalogue/olio_984/index.html" title="Olio">Olio</a></h3>
<div class="product_price">
<p class="price_color">Â£23.88</p>
<p class="instock availability">
<i class="icon-ok"></i>
    
        In stock
    
</p>
<form>
<button class="btn btn-primary btn-block" data-loading-text="Adding..." type="submit">Add to basket</button>
</form>
</div>
</article>
"""

def test_get_book_title():
    soup = BeautifulSoup(on_band, "html.parser")
    title = get_book_title(soup)
    assert title == "Our Band Could Be Your Life: Scenes from the American Indie Underground, 1981-1991"

    soup = BeautifulSoup(olio, "html.parser")
    title = get_book_title(soup)
    assert title == "Olio"

def test_get_book_price():
    soup = BeautifulSoup(on_band, "html.parser")
    price = get_book_price(soup)
    assert price == "£57.25"

    soup = BeautifulSoup(olio, "html.parser")
    price = get_book_price(soup)
    assert price == "£23.88"

def test_get_book_rating():
    soup = BeautifulSoup(on_band, "html.parser")
    rating = get_book_rating(soup)
    assert rating == 3

    soup = BeautifulSoup(olio, "html.parser")
    rating = get_book_rating(soup)
    assert rating == 1

def test_get_book_availability():
    soup = BeautifulSoup(on_band, "html.parser")
    availability = get_book_availability(soup)
    assert availability == "In stock"

    soup = BeautifulSoup(olio, "html.parser")
    availability = get_book_availability(soup)
    assert availability == "In stock"

def test_get_book_category():
    with open("fixtures/book.html", "r") as html:
        soup = BeautifulSoup(html, "html.parser")

    category = get_book_category(soup)
    assert category == "Poetry"
