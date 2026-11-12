# SSWAD

SSWAD turns your apartment building or street into one bulk shopper. From the 1st to the 25th, residents fill a cart with rice, flour, oil, soap and other basics that keep. The owner buys everything in bulk from a wholesaler, and one van brings every order to your door on the 3rd. After each item pays its own share of fuel and labor, the bulk saving is split in half: one half comes off your price, the other half keeps SSWAD running.

## What SSWAD does

- Customers see the store price, the SSWAD price and the saving on every item. They fill a cart, place the order, and change or cancel it until ordering closes.
- The owner enters the warehouse address and the monthly fuel and pay costs. Every item's delivery cost, customer price and profit update the moment the owner saves.
- The wholesaler enters stock. The loading agent gets one van list, last stop first. The driver marks each door Delivered or Not delivered.
- A scheduler closes ordering on time and marks placed orders as paid.

## Built with (Planned*)

### Language 
- Server: Python 3.11
- Pages: HTML, CSS and JavaScript

### Framework
- Django/ Ember

### Database
- PostgreSQL

### Maps
- OpenStreetMap Nominatim (through geopy): address lookup

### Payments
- Stripe


## Installation

```bash
git clone https://github.com/hrudhay2812/App-For-SSWAD.git
cd App-For-SSWAD
Copy-Item .env.example .env
docker compose up --build
```

## Getting started

Open http://localhost:8000 and log in with a demo account. Every demo password is `root`.

| Username | Role |
|---|---|
| customer, customer2 | Customer |
| admin | Owner |
| wholesaler | Wholesaler |
| loader | Loading agent |
| driver | Delivery agent |

## License

The MIT License (MIT)

Copyright (c) 2026 hrudhay2812

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.