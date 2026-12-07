# SSWAD

SSWAD is a app I am building for CYBR8470 Secure Web App Development. People in the same building or community place one monthly combined bulk order for their monthly essentials. We(App) buy everything in bulk from a wholesaler, and everything gets delivered at the start of the month. Customers get discounts because they are buying in bulk.

## Functions

- **Customers** sign up, shop/Add to cart, Actual price Vs discounted price,check out with their saved address, and change or cancel their order until the period ends.
- **The owner** sets the warehouse address and the monthly fuel and pay costs, and has a dashboard through which theay sees each item's delivery cost, customer price, profit and how many to buy. Items are managed in `/admin`.
- **The wholesaler** enters stock. **The loading agent** gets the van list, last stop first, and ticks each line as loaded. **The driver** marks each stop Delivered or Not delivered.
- **A scheduler** closes ordering on the 25th (23rd in February) and marks orders paid at noon the next day.

## Security

| Misuser story | What protects against it |
|---|---|
| Changing the price | Forms only send an item id and a quantity. The price always comes from the server. |
| Opening a neighbor's order (IDOR) | Every order lookup is limited to the logged-in customer, so someone else's order returns 404. |
| Lowering prices in the Admin | Only staff can open `/admin`. Every item, cost, role and load change is written to an audit log (django-auditlog) that the admin can read but not edit or delete. |
| Guessing the owner's password | django-axes locks an account for 15 minutes after 5 wrong passwords. New passwords need at least 10 characters and can't be common. |
| Stealing the login cookie | The session cookie is HttpOnly. With `DEBUG=0`, the app forces HTTPS, sends HSTS for a year and marks the session and CSRF cookies Secure (`python manage.py check --deploy` passes). |
| Faking a payment | The Payment is maeked paid only if it comes from the server,dosent accept any input given in browser. |
| Ticking items without loading them | Every tick is logged with the loader's name, and depot stock goes down with each tick. |

Other checks: every page needs a login and the right role (wrong role gets 403), ZIP codes are checked with django-localflavor, quantities and stock must be whole numbers of 0 or more, MPG must be above 0, and every form uses Django's CSRF protection.

## Built with

- Python 3.11 and Django 5.2
- PostgreSQL 16 in Docker 
- Pico.css and SweetAlert2
- OpenStreetMap: Nominatim through geopy for addresses, OSRM for road miles
- APScheduler, django-axes, django-auditlog, django-localflavor

## Configuration

| File | Holds | Start from |
|---|---|---|
| `.env` | `SECRET_KEY`, and optionally `DEBUG` and `ALLOWED_HOSTS` | `.env.example` |
| `.env.docker` | The PostgreSQL name, user and password, used only by Docker | `.env.docker.example` |

Generate a secret key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

## Run with Docker

You need Docker Desktop running.

```bash
git clone https://github.com/hrudhay2812/App-For-SSWAD.git
cd App-For-SSWAD
Copy-Item .env.example .env
Copy-Item .env.docker.example .env.docker
docker compose up --build
```

Put your own key in `.env` and your own database password in `.env.docker` before the last line. Starting the app runs the migrations and loads the demo data. Open http://localhost:8000.

## Demo accounts

Every demo password is `root`.

| Username | Role |
|---|---|
| customer, customer2 | Customer |
| admin | Owner |
| wholesaler | Wholesaler |
| loader | Loading agent |
| driver | Delivery agent |

Ordering is only open from the 1st to the 25th. If the current month has closed, the shop says so; the next month opens on the 1st.

## Tests

```bash
python manage.py test
```

In Docker:

```bash
docker compose exec web python manage.py test
```
## Design documents

User stories, misuser stories, mockups and C4 diagrams are in [docs/README.md](docs/README.md).

## License

MIT. See [LICENSE](LICENSE).
