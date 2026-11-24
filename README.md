# SSWAD

SSWAD is a grocery app I'm building for CYBR8470 Secure Web App Development. People in the same building place one monthly order for their basics. The owner buys it all in bulk from a wholesaler, and everything gets delivered at the start of the month. Customers get discounts as theay are buying in bulk.

## Current status

What works so far:
- A sign-up page. Every new account gets the customer role.
- Login and logout, using Django's built-in auth views.
- A `Profile` model that stores each user's role.

The shop, cart, orders, owner pages and staff pages aren't built yet. After you log in, the app tries to send you to your role's page. That page doesn't exist yet, so for now you'll end up on an error page.

## Planned

Next up are the shop and cart, the monthly ordering window, the price formula, the owner dashboard, wholesaler stock, the load and delivery lists, a scheduler for the monthly jobs, address lookup, and Docker with PostgreSQL. The user and misuser stories are in [docs/README.md](docs/README.md).

## Built with

- Python 
- Django 
- Pico.css

## Installation

These commands are for Windows:

```bash
git clone https://github.com/hrudhay2812/App-For-SSWAD.git
cd App-For-SSWAD
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
```

## Getting started

Start the server:

```bash
python manage.py runserver
```

Then:
- Sign up at http://localhost:8000/signup/
- Log in at http://localhost:8000/login/
